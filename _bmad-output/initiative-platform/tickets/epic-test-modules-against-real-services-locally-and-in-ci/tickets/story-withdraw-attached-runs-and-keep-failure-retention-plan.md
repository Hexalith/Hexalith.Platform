---
ticket: 7
status: "done"
type: "feature"
v6_key: "2-7-withdraw-attached-runs-and-keep-failure-retention"
v6_source: "_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md"
baseline_revision: "f60f2c7596b1fa3010c91d1d546c71600da24715"
v6_record_status: "done"
title: '2.7 Withdraw attached runs and keep failure retention'
created: '2026-10-30'
baseline_commit: 'f60f2c7596b1fa3010c91d1d546c71600da24715'
builds_baseline_commit: '2980efdf51f305dc5c39bb854261c252d13465f5'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-2-context.md'
  - '{project-root}/docs/contracts/candidate-and-attachment-policy-v1.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** An attached run ends only through its own `attach --end`, and that end records no outcome. Expiry is only projected when holds are read; nothing is written. Owner cancellation and `down` tear the environment down without touching attachments. An attached run's failure never retains the environment.

**Approach:** Record each attached run's first terminal outcome (`passed|failed|cancelled|withdrawn`) on its attachment. Before any owner cleanup, withdraw active attachments under `attachments.lock` and report them. Treat a recorded local attached failure as failure retention, which only an explicit `down` releases.

## Boundaries & Constraints

**Always:**
- An attached run's first outcome is immutable. `attach --end` requires `--outcome passed|failed|cancelled`. At or after expiry it records `withdrawn` with reason `expired` at `ExpiresAtUtc`, whatever outcome was reported. Ending an already-ended attachment returns its first record.
- Withdrawal happens on expiry, on owner cancellation (`owner-cancelled`) and on `down` (`developer-stop`). Outcome `withdrawn` ⇔ `EndReason` ≠ `terminal-outcome`. A withdrawn run is never a pass, a failure or evidence. The expiry never moves; the actual end time is recorded.
- Owner cancellation (including during the success hold wait) and `down` withdraw every active attachment and report them before teardown starts. The report is `HXI011` with the attached run ids and the reason. Holds that have expired but were never written are recorded as `expired` in the same pass.
- Withdrawal is written under `attachments.lock`, after the owner's cancelled/`in-progress` state is recorded. A racing admission is therefore either withdrawn or refused.
- If withdrawal cannot be durably recorded, cleanup does not start. `down` refuses with `HXR037` (retryable), and owner cleanup stays pending with `HXT008`.
- A local attached `failed` outcome establishes failure retention. Owner success skips cleanup: the owner stops waiting as soon as such a failure is recorded, and records disposition `retained`. A later owner cancellation keeps retention. The environment stays attachable while ready. Only `down` releases it.
- In listings, `failed-runs` includes failed attached runs, and each attachment shows its outcome. Unended expired holds show as `withdrawn` without any write.
- Legacy 2.6 records that ended with `terminal-outcome` and no outcome read as outcome `unknown` and are still valid.
- Keep the 2.5/2.6 rules: owner first outcomes, `outcome.lock`, exact-owner bounded retryable cleanup, CI attach refusal (`HXR035`) and listing honesty.
- Decision (2026-10-30): an owner Ctrl+C during the success hold wait is owner cancellation. Active holds are withdrawn (`owner-cancelled`) and cleanup then runs within the stop budget. This replaces 2.6's pending-cleanup `HXT008` path for that case.

**Never:**
- Edit policy doc v1, the policy id, the meaning of the v1 schemas or the reader invariants.
- Terminate attached-run processes. Decision (2026-10-30): record only. The runner owns no attached work. Teardown on cancellation or `down` ends access. Stopping attached work at expiry is deferred to 2.9 through a deferred-work entry.
- Do CI withdrawal or job-bound cleanup (2.8), fixture migration or attached-run result documents (2.9), candidate acceptance, or pin/publication changes.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Attached end | `--end --outcome failed` before expiry | Outcome `failed`, reason `terminal-outcome` | Missing or other `--outcome`: `HXR032` |
| Expiry | Hold passes expiry | Listing shows `withdrawn` at once. The next owner, `down` or `--end` pass records it | A late `--outcome passed` stays `withdrawn` |
| Owner cancelled | Live holds | Withdrawn `owner-cancelled`, `HXI011`, then teardown | Unrecordable: no teardown, `HXT008` pending |
| `down` | Live holds, any owner state | Withdrawn `developer-stop`, `HXI011`, then teardown | Unrecordable: `HXR037`, nothing torn down |
| Attached fails, owner passes | Failure recorded during or before the hold wait | Owner exits without cleanup. Environment `failure-retained`, listed with the failed run, attachable | N/A |
| Retained, then cancelled | Attached failure, then owner cancellation | Other active holds withdrawn; resources and retention kept | Only `down` releases |

</frozen-after-approval>

## Code Map

All paths are under `references/Hexalith.Builds` (B), with R = `B/src/libraries/Hexalith.Builds.Tooling/Runtime`. Implement on Builds `main` in the checkout, as the user chose. The Platform side is this spec, evidence notes and the gitlink.

- `R/CompositionAttachment.cs` -- add `Outcome` (init) and extend `IsConsistent`: null while active; `terminal-outcome` ⇒ passed/failed/cancelled or legacy null; other reasons ⇒ `withdrawn`. `ToContract` stays as is: the end reason already encodes withdrawal and the v1 schema has no outcome field.
- `R/CompositionAttachmentStore.cs` -- add a `WithdrawAsync(directory, owner, reason, now)` that ends every unended hold under the lock (`expired` at expiry, otherwise the given reason) and returns the withdrawn records. Replace `WaitForNoLiveHoldsAsync` with a wait that also returns when a `failed` attachment is recorded, and records expiries as it observes them.
- `R/CompositionAttachAdmission.cs:145` `EndAsync` -- take the outcome and apply the expiry rule. In `FinishedOwnerReason` (:284), also treat an attached `failed` as failure-retained when the owner is not cleaning or cleaned.
- `R/ModuleCommandExecutionService.cs:1213–1450` -- on owner cancellation (`catch` :1213) and on cancelled hold waits (:1355), withdraw then clean up. Make `retentionEstablished` (:1334) include an attached failure, and in that case re-record disposition `retained` as at :1320–1332. Report `HXI011`.
- `R/CompositionEngine.cs:1311` `DownOwnedCoreAsync` -- withdraw with `developer-stop` after the `in-progress` record (:1343) and before the provisioning lock and teardown. On failure, return `HXR037` without tearing down.
- `R/CompositionRunListing.cs:81–101,124` -- add failed attached runs to `FailureRunIds`; `Retention` also derives from attached failures; project the outcome passively.
- `B/src/libraries/Hexalith.Builds.Tooling/Diagnostics/ToolDiagnosticFormatter.cs:88–120` -- add `outcome=` to attachment lines.
- `B/src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs:149–180` -- add `--outcome`, required with `--end` and refused without it.
- Docs: `B/README.md:511–533`, the 2.6 deferred-work entries (down while live, attach race) are closed by this story.
- Tests in `B/test/Hexalith.Builds.Module.Tests/`: extend `AttachAdmissionTests.cs` (reuse `OwnerRun`, `SeedHoldAsync`, `Finished`, `ReadyOwnerAsync`) and `CompositionRunListingTests.cs`. Rewrite `CancelledWaitLeavesCleanupDeferredAndResultIntactAsync` (`AttachAdmissionTests.cs:367`) to expect withdraw-then-cleanup. There is no fake clock, so use short real holds or an explicit `now`.

## Tasks & Acceptance

**Execution:**
- [x] `R/CompositionAttachment.cs`, `R/CompositionAttachmentStore.cs` -- outcome model, withdraw, failure-aware wait -- AC1, AC3
- [x] `R/CompositionAttachAdmission.cs`, `Module.Cli/ModuleCommandApplication.cs`, `ToolDiagnosticFormatter.cs` -- `--outcome`, expiry rule, retained admission -- AC1, AC4
- [x] `R/ModuleCommandExecutionService.cs`, `R/CompositionEngine.cs` -- withdraw before cleanup, attached-failure retention, `HXI011`/`HXR037` -- AC2–AC4
- [x] `R/CompositionRunListing.cs` -- failed attached runs, retention, passive withdrawn -- AC3
- [x] Tests for every matrix row; README; `../../../../implementation-artifacts/evidence/2-7/` notes; Platform gitlink bump; deferred-work entry for stopping attached work at expiry (2.9)

**Acceptance Criteria:**
- Given an attached run that reaches its hold limit, when the limit expires, then it is recorded as `withdrawn`: neither a pass nor a failure.
- Given owner cancellation or `down` with active attached runs, then they are recorded and reported as `withdrawn` before any cleanup starts.
- Given a local attached run that fails while the owner passes, when the owner finishes, then the environment is retained and listed with the failed run.
- Given an environment retained after a failure, when a later cancellation happens, then retention remains until `down`.

### Review Findings

Code review of 2026-10-30. Scope: Builds `184a79a..0b17f80` (raw evidence logs/XML excluded) plus the Platform deferred-work entry. Layers: blind, edge-case, verification-gap and acceptance. Line anchors refer to Builds `0b17f80`.

- [x] [Review][Patch] Require durable withdrawal only for owners that can hold attachments [`R/CompositionEngine.cs:1330,1345,1356`] — decision resolved 2026-10-30 (option 1, revised): gate on the admission locality rule. Attachable local owners keep the strict marker → `in-progress` → withdrawal path and HXR037 on any failure. CI, context-less and environment-only owners, which admission can never attach, skip the withdrawal pass and keep the 2.5 HXT008 continuation. HXR037 names cleanup state or withdrawal and keeps prior bookkeeping diagnostics. Expected to restore both `FailedBookkeepingStillStopsOwnedProcessAsync` cases without test edits; add the class to the story verification. Original finding: `DownOwnedCoreAsync` now returns `WithdrawalRefusal` (HXR037) when the `cleanup-request.json` marker or the selected-test `in-progress` record fails (`R/CompositionEngine.cs:1330,1345`), where 2.5 recorded HXT008 and kept tearing down. Verified consequences: `ModuleRunnerReviewRegressionTests.FailedBookkeepingStillStopsOwnedProcessAsync` ("lock", "diagnostics") passes on `184a79a` and fails on `0b17f80` because the owned process is never stopped; the HXR037 text blames attachment withdrawal when no withdrawal was attempted; `WithdrawalRefusal(state)` drops earlier bookkeeping diagnostics; and CI owners, which can hold no attachments (HXR035), now fail cleanup with HXR037 on the same failures, contrary to "CI MUST clean" and the 2.8 exclusion. The `DownCoreAsync` comment "Unavailable bookkeeping must not prevent exact-owner teardown" still states the 2.5 contract. The story verification command excluded this test class.
- [x] [Review][Patch] `ResourceDisposition == "retained"` in `retentionEstablished` silently skips cleanup of passed owners [`R/ModuleCommandExecutionService.cs:1344`] — pre-verified: `LocalRunSourceReviewTests.SessionRecoveryWaitsForCommittedPassAsync` passes on `184a79a` and fails on `0b17f80` (record `disposition=retained failureRetained=False cleanup=not-requested`, no HXT008). `attachedFailure` already covers attached-failure retention; remove the clause and add the class to the story verification.
- [x] [Review][Patch] Owner cancellation after an exhausted stop budget records no withdrawal and runs no cleanup [`R/ModuleCommandExecutionService.cs:1386`] — `stopping` is already cancelled when stop time ran out before the block, so `RecordOwnerCancellationAsync` throws at once: live holds stay unwithdrawn (AC2) and the 2.6 kill-without-waiting of the AppHost is lost. Record cancellation and withdrawal under a fresh finite metadata allowance (5 s, like the other owner metadata steps), and cover it with a test.
- [x] [Review][Patch] Session AppHost survives teardown exits after durable withdrawal [`R/CompositionEngine.cs:1385,1412`] — the AppHost stop moved behind withdrawal and the provisioning lock, so the provisioning-stall (HXR023), provisioning-lock cancellation, state re-read failure and post-withdrawal exceptions return without stopping or disposing it; 2.6 stopped it first on every path. After `WithdrawAsync` succeeds, every exit must stop the session AppHost (kill without waiting when the bound is exhausted) and dispose it; exits before withdrawal stay non-destructive as specified. Existing tests use unstarted processes and cannot see this.
- [x] [Review][Patch] `UnrecordableCancellationWithdrawalDefersCleanupAsync` does not prove the withdrawal-failure path or durable pending [`B/test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:780`] — pre-verified: deleting `cleanupPending = true;` from the cancellation catch leaves all 203 focused cases passing; the hold-wait poll can also hit the blocked lock before cancellation and satisfy the HXT008 assertion through the wait-verification path. Assert the committed `CleanupDisposition == "pending"` with the unchanged passed outcome and the withdrawal-specific message, with a setup the wait cannot trip first.
- [x] [Review][Patch] The new outcome consistency rule has no negative test [`R/CompositionAttachment.cs:154`] — pre-verified: making `HasConsistentOutcome` always true leaves all 203 focused cases passing, although `Outcome == "failed"` drives admission bypass, wait exit and retention. Add a theory (unended+failed, terminal-outcome+withdrawn, expired+passed, developer-stop+null) asserting `ReadAsync` throws and admission refuses `owner-unverifiable`.
- [x] [Review][Patch] HXI011 repeats the same attached run ids within one command result [`R/ModuleCommandExecutionService.cs:1332,1363,1389`] — each pass appends `WithdrawalDiagnostics` over the cumulative withdrawal list, and the owner's down result adds them again through `CombineTestResults`. Report each withdrawn run id once per command result.
- [x] [Review][Patch] The cleanup override asserts before counting, masking unexpected cleanup calls [`B/test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:1233`] — a failing `ShouldAllBe` throws before `run.Cleanups++`; production's catch-all turns it into HXR023, so tests asserting `Cleanups == 0` still pass. Increment first.
- [x] [Review][Patch] `WaitReturnsOnlyAfterEveryHoldEndsOrExpiresAsync` races 1–2 s holds against negative completion asserts [`B/test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:339`] — more than ~1.4 s of load overhead lets the 2 s hold expire before the second `IsCompleted.ShouldBeFalse()`. Lengthen the holds.
- [x] [Review][Patch] A failed pending-disposition write is swallowed without a diagnostic [`R/ModuleCommandExecutionService.cs:1410`] — output promises pending cleanup while the durable record stays `not-requested`. Add an HXT008 naming the unrecorded pending state.
- [x] [Review][Patch] `WithdrawAsync` guard reports the boolean expression instead of the parameter [`R/CompositionAttachmentStore.cs:89`] — throw `ArgumentOutOfRangeException(nameof(reason), ...)`.
- [x] [Review][Patch] Verification evidence omits commands and scope [`B/evidence/2-7/verification.json`] — `regressionTests`, `cleanupAdmissionRegressionAfter` and `reviewFocusedTests` have no command, the final XML path is `/tmp`, and the five-class scope missed the classes that pin the changed 2.5 behavior. Regenerate after the fixes with commands for every section and the regression classes included.

**Rejected:**

- low — Refused down leaves `cleanup-request.json`, `in-progress` and possibly HXC130 committed (blind, acceptance, edge-case): the `in-progress`-before-withdrawal order is mandated; it bites only when withdrawal fails right after that write, and rollback needs new branches.
- low — Unverifiable `attachments.json` blocks cleanup until repaired (blind): fail-closed is the specified rule for unrecordable withdrawal; corrupt runner metadata is rare.
- false — Legacy records with other end reasons and no outcome are rejected (edge-case): 2.6 `EndAsync` only ever wrote `expired` or `terminal-outcome`, and both are normalized.
- low — The success wait locks and rewrites `attachment-withdrawals.json` every poll (blind, edge-case): the writes are tiny, aborting needs more than 5 s of lock contention, and change-only writing would lose the legacy-expiry report without added state.
- low — Attached-failure admission skips the owner status and retained-disposition checks (blind, edge-case): admission requires `SelectedTest`, cancelled retained environments are attachable by policy, and the disposition gap appears only after a failed retention write.
- false — `attach --end` silently drops a late or repeated outcome (blind): withdrawal at or after expiry and first-record return are required by the frozen intent, and the returned record shows `withdrawn` or the first outcome.
- false — Listing counts attached failures on CI owners (blind, edge-case, acceptance): both admission checks refuse non-local owners with HXR035, so no CI owner can hold a failed attachment.
- low — Automatic cleanup labels withdrawals `developer-stop` (blind, edge-case): live holds cannot reach automatic cleanup because passed owners wait, cancellation withdraws first and local failures retain; it is reachable only with retention disabled.
- low — `attachment-withdrawals.json` has no schema and is the only pre-teardown report (blind, acceptance): it follows the anonymous `cleanup-request.json` pattern, and `attachments.json` durably records every withdrawal before teardown.
- low — `TestResultWriter` duplicates `ReadContractBinding` (blind): exceptions stay `IOException`/`InvalidDataException`, which every caller catches; the duplication is a refactor without a current divergence.
- false — `--outcome` lacks `AcceptOnlyFromAmong`, and human output shows `active` (blind): HXR032 for other values requires validation in `EndAsync`, and `active` is the human label for a null outcome.
- low — Attachment-metadata failure turns retention into pending cleanup (acceptance, edge-case): it needs a metadata failure on a retained owner, an unverifiable `attachments.json` already refuses admission as `owner-unverifiable`, and the fix is a new guard.
- low — Owner auto-cleanup after HXR037 records `incomplete` rather than pending HXT008 (acceptance): both states refuse admission and retry through `down`, and the case needs a withdrawal failure.
- low — Legacy normalization persists `unknown` (acceptance): no reader treats it differently from the legacy null, and `EndAsync` refuses it as input.
- low — Cancellation after concurrent state deletion reports a false pending (edge-case): it needs an explicit `down` to finish during the owner's own cancellation.
- low — `WithdrawalRefusal` may report verified-empty remaining resources (edge-case): no live owner state with verified-empty remaining resources was shown reachable.
- low — The lock-ordering test gate could approach the 5 s give-up (edge-case): about 3 s of margin remain after the 2 s polling bound.
- false — No test covers a `WithdrawAsync` failure in down (edge-case): the `blockReport` cases of `SessionCleanupKeepsLiveAppHostUntilWithdrawalAndReportSucceedAsync` fail inside `WithdrawAsync` after the `in-progress` record succeeds.
- false — The 4.5 s sleeps are timing-fragile (blind): they deliberately outlast the 4 s stop budget, and the asserted state cannot change earlier while the hold is live.

## Implementation Notes

Builds HEAD is `0b17f8022cdc23b8b242b000f5b2aa15580184ac`; implementation was recorded externally as `a13d7972395f989955cf00f1047f1ba50b1a6b73`, followed by local verification, cleanup-admission correction, and independent-review fixes. The Platform gitlink targets the final Builds HEAD. No remote operations were performed by this workflow.

The attachment model, CLI, listing, owner cancellation and every session/exact-down entry point implement the frozen matrix. The v1 contract hold projection and owner first-outcome semantics remain unchanged. Attached-work termination at expiry is recorded in the deferred-work ledger for Story 2.9.

Diff inspection caught an attached-failure exception bypassing pending/in-progress/incomplete cleanup refusal. The correction restores cleanup-state precedence. Five regression cases retain both the three expected failures before correction and all passes afterward in the [Builds evidence](../../../../../references/Hexalith.Builds/evidence/2-7/README.md).

The original baselines are preserved. Their full diffs also contain pre-existing protection work and external catalog/merge changes recorded while this workflow ran; acceptance inspection is scoped to Story 2.7 source, tests, documentation, tracking and the Builds gitlink.

## Spec Change Log

## Review Triage Log

Each reviewer finding is classified independently before grouping. B = blind review, E = edge-case review, V = verification-gap review.

| Finding | Verdict | Route | Verified evidence |
| --- | --- | --- | --- |
| B01: legacy expired attachment rejected | high | patch | The Builds baseline `EndAsync` wrote `expired` with no outcome. The new consistency switch rejects it before normalization, so valid existing owners cannot be listed or cleaned. |
| B02: owner result contradicts attached-failure retention | medium | patch | `RecordTestOutcomeAsync` updates resource disposition to retained, but `TestResultWriter` derives retention and failed ids only from the owner's immutable failure flag. The existing owner result therefore misreports the retained environment; its current retention fields can represent the attached ids without schema/reader changes. |
| B03: expiry during wait loses HXI011 | medium | patch | `ObserveAsync` records expiry during the wait, but the boolean return discards those transitions and `WithdrawAsync` later skips ended records. The cleanup report consequently omits these withdrawn run ids. |
| B04: report is unavailable before teardown | medium | patch | Both cleanup callers only accumulate diagnostics in memory; command output is written after cleanup. A durable diagnostic report must exist before resource stopping, including interrupted cleanup. |
| B05: expiry report can disagree with locked outcome | medium | patch | The owner builds an expired list from an unlocked read, then reports that list after a separate locked update. A pre-expiry end waiting on the lock can commit a terminal outcome between those operations. Reports must use the transitions committed under the lock. |
| B06: attachment inspection failure leaves not-requested cleanup | medium | patch | The initial attachment-read and wait-error catches disable cleanup and return HXT008 without persisting pending disposition, unlike the cancellation-withdrawal catch. The tracked result can contradict the returned pending-cleanup diagnostic. |
| B07: temporal validation accepts forged terminal records | medium | defer | The baseline consistency validator also allowed ended times inconsistent with expiry. Normal writers still enforce exclusive expiry in `EndTime`/`ObservedAt`; stricter validation of externally edited metadata is pre-existing hardening. |
| B08: admission/withdrawal lock order is untested | medium | patch | Current tests cover parallel admissions and static cleanup states, but neither ordering of admission against environment withdrawal. Add focused deterministic lock-order coverage. |
| B09: session AppHost refusal/stop ordering untested | medium | patch | New owner tests override cleanup, and the new down test only checks a workspace. Neither would detect moving a live session AppHost stop back ahead of durable withdrawal. |
| B10: attached-failure explicit release untested | medium | patch | The new retention tests stop before explicit down. They do not assert failed outcome preservation, peer withdrawal, resource release and removal of active tracking together. |
| E01: legacy expired attachment rejected | high | patch | The baseline expired/null record is valid and now rejected by the new consistency switch; same verified defect as B01. |
| E02: wait expiry has no HXI011 | medium | patch | The wait commits expiry and returns only a failure boolean; later withdrawal skips it. Same lost reporting transition as B03. |
| E03: report reaches output after resource stop | medium | patch | The diagnostic object is created before cleanup, but neither emitted nor durably retained there. Same reporting-order defect as B04. |
| E04: passive expiry listing does not persist after retained owner exits | false | reject | The frozen intent explicitly requires passive listing without writes and persistence on the next owner/down/end pass. An idle failure-retained environment has no background expiry writer in this story. |
| V01: live session AppHost survival on refusal untested | medium | patch | Accepted as a pre-verified regression gap: cited tests use workspace-only down, overridden cleanup or unstarted processes. Add a running fake AppHost and retry assertions. |
| V02: released attached-failure retention listing untested | medium | patch | Accepted as a pre-verified regression gap: current release coverage has owner failure only. Extend an attached-failure case through explicit down and listing. |
| V03: legacy expired attachment rejected | high | patch | Checked baseline EndAsync and current verification order; expired/null cannot reach normalization and blocks down. Same verified defect as B01. |

Grouped patch work: legacy expiry compatibility (B01/E01/V03); existing owner-result retention (B02); accurate, durable withdrawal reports (B03/B04/B05/E02/E03); pending cleanup metadata (B06); admission race coverage (B08); live session and retained-release coverage (B09/B10/V01/V02). All fixes stay within existing interfaces and the frozen behavior. B07 is deferred independently.

**Resolution:** All grouped patches are implemented and verified. Legacy expiry normalizes before validation. The existing owner result derives local attached failure retention/release from verified attachment records. Observation and withdrawal atomically retain cumulative `attachment-withdrawals.json` diagnostics under the attachment lock before cleanup; report failure prevents teardown and admission updates remain independent. Attachment inspection/report failures record pending cleanup. Named XML results cover both lock orderings, both live session cleanup entry points and explicit release. The final coordinator build has 0 warnings/errors and all 203 focused tests pass; source hashes match the committed Builds files.

## Verification

**Commands:**
- `dotnet build -nodeReuse:false` on `B/test/Hexalith.Builds.Module.Tests` -- expected: 0 warnings, 0 errors
- `dotnet exec` of the Module.Tests Debug DLL with `-class` filters for the attach, listing and lifecycle classes -- expected: all pass

**Results:** Debug build passed with 0 warnings and 0 errors. All 203 focused cases passed with 0 failed, skipped or not run. [verification.json](../../../../../references/Hexalith.Builds/evidence/2-7/verification.json) records the exact commands; [tests.xml](../../../../../references/Hexalith.Builds/evidence/2-7/tests.xml) records each named result. XML was parsed during the acceptance audit and all 203 results were `Pass`.

| Matrix row | Executed passing coverage (`Async` suffix retained) |
| --- | --- |
| Attached end | `AttachedFirstOutcomeIsImmutableAsync` (3 cases), `EndRequiresSupportedOutcomeAsync` (4 cases) |
| Expiry | `WaitReturnsOnlyAfterEveryHoldEndsOrExpiresAsync`, `ExpiredHoldEndsAtItsExpiryAsync`, `ListingShowsAttachedFailurePassiveWithdrawalAndUnknownLegacyOutcomeAsync`, `WithdrawalRecordsExpiryAndLiveHoldsInOnePassAsync` (2 cases) |
| Owner cancelled | `CancelledWaitWithdrawsBeforeCleanupAndPreservesFirstOutcomeAsync`, `UnrecordableCancellationWithdrawalDefersCleanupAsync` |
| down | `DownRequiresDurableWithdrawalAndReportsBeforeTeardownAsync`, `WithdrawalRecordsExpiryAndLiveHoldsInOnePassAsync` |
| Attached fails, owner passes | `AttachedFailureRetainsPassedOwnerWithoutWaitingForPeerAsync` (before/during wait) |
| Retained, then cancelled | `AttachedFailureThenOwnerCancellationKeepsRetentionAsync` |

`AttachedFailureCannotOverrideCleanupRefusalAsync` adds five passing cleanup-precedence cases. The focused run also includes existing admission, exact-owner cleanup, outcome persistence, retry and result-writer regressions. These deterministic tests do not claim live topology or candidate acceptance qualification.

Post-review coverage also passed: `LegacyExpiredAndTerminalAttachmentsUpgradeBeforeCleanupAsync`, `BlockedWithdrawalReportDoesNotChangeAdmissionSemanticsAsync`, `OwnerWaitExpiryIsDurablyReportedBeforeCleanupAsync`, `InitialAttachmentReadFailureRecordsPendingCleanupAsync`, `ExpiryObservationReportsOnlyCommittedWithdrawalsAsync`, `UnrecordableWaitExpiryReportDefersCleanupUntilDownAsync`, four cases of `AdmissionAndWithdrawalRespectBothLockOrderingsAsync`, four cases of `SessionCleanupKeepsLiveAppHostUntilWithdrawalAndReportSucceedAsync`, and two cases of `AttachedFailuresPopulateExistingRetentionAndReleaseAsync`. Existing attached-failure cases now proceed through explicit down, released retention projection/result, immutable failed outcome, withdrawn peer and removal of active listing/tracking.

Platform completion commit message passed the repository-pinned commitlint CLI 21.2.1; [validation evidence](../../../../implementation-artifacts/evidence/2-7/platform-commitlint-final.json) preserves the exact message, command and successful result.

### Resumed review verification (2026-10-30)

All twelve Review/Patch items above are implemented. The resumed seven-class run passed 291/291 cases, including the previously omitted cleanup/recovery regressions. Coordinator parsing confirmed every matrix coverage group ran and passed, and all twelve recorded source hashes match the current sources. The normal project build is blocked by three unrelated EventStoreHost routing API errors; the focused Debug build passed with zero warnings/errors using current Tooling/CLI outputs and existing AppHost references. See [current verification](../../../../../references/Hexalith.Builds/evidence/2-7/verification.json).

Original baseline identifiers are preserved. Full historical baseline diffs were captured in temporary files; they include substantial independently committed work from other stories. This resumed review examines the Story 2.7 patch from Builds 5e24c8b2d2fa766274a29219bfcfbd74a4c77a28 plus its verification evidence. Concurrent workspace activity committed the implementation as Builds c7b16ec02ddff114d5ccc7863d20d5d4dc29f7bf; this workflow did not perform that commit or any remote operation.

### Resumed review triage

The edge-case layer returned no findings. Each other finding is classified independently below before grouping. RB = resumed blind review; RV = resumed verification-gap review.

| Finding | Verdict | Route | Verified evidence |
| --- | --- | --- | --- |
| RB01: stop allowance expires after the one-time check | medium | patch | Cancellation withdrawal succeeds, but the later publication read and cleanup-lock acquisition consume the original token. DownCore returns IncompleteDown on cancelled lock acquisition before reaching the engine stop. Move the command-level stop after publication verification and make it independent of the token snapshot. |
| RB02: new stop precedes publication prerequisite | medium | patch | The command stop at the cancellation block precedes the matchingPublication guard. An internal committed outcome with a missing publication therefore loses the AppHost before cleanup is deferred. The same relocation restores the existing publication prerequisite. |
| RB03: environment-only in-progress metadata removed | medium | patch | The prior state write was deleted along with the unconditional withdrawal pass. A provisioning stall after session stop now leaves the environment-only state with its prior disposition. Restore the write as best-effort bookkeeping, without attachment withdrawal for nonattachable owners. |
| RB04: retained disposition still labels a passed owner failure-retained | medium | patch | Retention still unconditionally maps ResourceDisposition retained before checking FailureRetained false; FinishedOwnerReason consumes that label. Deleting that shortcut aligns listing/admission with the corrected owner cleanup and verified attached-failure causes. |
| RB05: HXT008 says cleanup continued beside HXR037 no cleanup | low | patch | Strict local marker/state failures append RecordingFailure with the continued message, then return WithdrawalRefusal. Make the shared bookkeeping wording neutral about whether cleanup ran. |
| RB06: exhausted-budget test cannot see AppHost survival | medium | patch | OwnerRun creates an unstarted Process and overrides down. The test cannot detect deletion of the command stop. Add a running inert AppHost and an independent observer. |
| RB07: locality test only obstructs marker write | medium | patch | The new theory obstructs cleanup-request.json only; the separately changed RecordTestOutcome failure branch is not pinned for local/CI/context-less owners. Add an obstruction mode for that write and assert strict refusal versus continued cleanup. |
| RB08: hashes omit unchanged executed test sources | false | reject | The manifest pins the full base commit, hashes the edited test source and executed assembly; all four named omitted class sources are unchanged from that base. Their source snapshot is recoverable from the recorded commit; no mismatch was demonstrated. |
| RB09: cancellation test still races native completion | medium | patch | The native-start marker precedes only a one-second sleep. A delayed coordinator can cancel after native success, changing the legitimate first outcome. Use a native barrier so this specific test cannot finish before cancellation. The intentional 4.5-second delay outlasting the four-second stop budget remains valid. |
| RV01: exhausted-budget cancellation lacks live-process verification | medium | patch | Accepted as pre-verified: its unstarted fixture process and down override cannot observe the stop call; the other live tests enter engine cleanup directly. Add live-process and publication-order coverage to the command path. |

Grouped corrections: command stopping placement and live coverage (RB01/RB02/RB06/RV01), environment-only bookkeeping (RB03), retention projection (RB04), neutral bookkeeping diagnostic (RB05), locality state-write coverage (RB07), deterministic native barrier (RB09). All are small internal corrections with no new public surface.

### Final resumed review resolution

All resumed patch findings are resolved and independently checked in the final diff. Command-level session stopping now follows successful withdrawal and verified terminal publication, and does not depend on a single budget-expiry check. Environment-only cleanup progress remains best-effort; listing and admission require a recorded owner or attached failure for failure retention. No new work was deferred by this resumed review.

Final coordinator verification passed all 299 cases across seven classes with no errors, failures, skips or unrun cases. XML parsing confirmed all 33 matrix/regression groups ran and passed. The focused Debug build passed with zero warnings/errors; the normal project build remains blocked by seven unrelated EventStoreHost API diagnostics preserved in [final build evidence](../../../../../references/Hexalith.Builds/evidence/2-7/final-build-blocked.log). Current story sources and executed artifacts stayed stable during verification; unrelated concurrent source edits are identified separately in the [verification manifest](../../../../../references/Hexalith.Builds/evidence/2-7/verification.json).

Builds final implementation/evidence commit: e10d259b9e563624f781f390fbdcb879173d871f. Conventional commit validation passed in both repositories; [Platform evidence](../../../../implementation-artifacts/evidence/2-7/final-review-commitlint.json) records the exact validated message. The spec is done and sprint tracking is review, as required by the build workflow. All commits from this workflow are local; no remote operation was performed.

### Review Findings — third pass (2026-10-30)

This pass reviewed the full Story 2.7 change after both earlier passes. Scope: the five Story 2.7 Builds source commits (`a13d797`, `4d93e4f`, `ba81bb1`, `c7b16ec`, `e10d259`) were replayed onto `184a79a` in a scratch worktree, which isolates them from the interleaved candidate-policy commits and merges. That gives 13 source/test/README files, +1,437/−107; evidence files are excluded. Layers: blind (B), edge-case (E), verification-gap (V) and acceptance (A). Line anchors refer to Builds `e10d259`; these files are unchanged at `b8d1952`. Findings that repeat items already rejected above keep the earlier disposition.

- [x] [Review][Patch] Session AppHost is no longer stopped on cleanup exits before withdrawal for owners that cannot hold attachments [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:1323`] — medium; B1+E1+E8+V1+A1. `DownAsync(session)` (:498) and `DownWithinBudgetAsync` (:554) no longer stop the AppHost first. Its only stop now comes after withdrawal (:1427–1430). Three exits return before that stop: a cancelled or contended `cleanup.lock` (:1323–1330, `IncompleteDown`), an unverifiable owner-state read (:1351, caught at :1341), and HXR024 (:1352–1356). On each one the AppHost is neither stopped, killed nor disposed. Concrete case: a CI owner whose stop budget is spent gets a pre-cancelled `stopping` token (`ModuleCommandExecutionService.cs:1304–1311`). `!ci` skips the cancellation pass (:1431), so the command-level stop (:1528) never runs, and `OpenOutcomeLockAsync` throws at :913. 2.6 killed that AppHost without waiting. The environment-only, profile and Run/Debug `DownAsync(session)` callers (`ModuleCommandExecutionService.cs:666,682,785,847`) hit the same exits, so a persisted Run/Debug AppHost can outlive the command. Fix: when admission can never attach the session's owner (no selected test, or a non-local execution context), stop it before the cleanup lock exactly as 2.6 did, killing without waiting on an exhausted bound. Attachable local owners keep the stop after durable withdrawal. Correct the `DownAsync(session)` doc comment (:490, "stopping its AppHost gracefully first"). Add live-AppHost tests: a CI owner through `DownWithinBudgetAsync` with a pre-cancelled token, and `DownAsync(session)` with `cleanup.lock` held, both asserting the process exits. `ExpiredSharedStoppingTokenReturnsKnownIncompleteCleanupAsync` uses an unstarted process and cannot see this.
- [x] [Review][Patch] `TestResultWriter` locality check calls `kind.GetString()` without a string guard [`src/libraries/Hexalith.Builds.Tooling/TestEnvironment/TestResultWriter.cs:104`] — low; B10+E6. The sibling checks (`CompositionAttachAdmission.IsLocal`, `CompositionEngine.cs:1359–1362`) guard `ValueKind == String`. A non-string `kind` throws `InvalidOperationException`, which the selected-run recording catch filters in `ModuleCommandExecutionService` do not catch. Add the same guard.
- [x] [Review][Patch] Incomplete-down merges repeat HXT008 in explicit `down` output [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:1443,1466`] — low; E4. `IncompleteDown(recordingFailed: true)` adds its own `RecordingFailure()`, and the merge then prepends `bookkeeping`, which already holds one. Before this change only the `IncompleteDown` diagnostics were returned. The owner path dedupes them (`ModuleCommandExecutionService.cs:1547`); explicit `down` does not. Dedupe at both merge sites.
- [x] [Review][Patch] No test checks that informational HXI011 is left out of failure classification on incomplete-down paths [`test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:1346`] — low; V2, pre-verified. Two reverts would each go unnoticed: changing `Any(Category != None)` at `CompositionEngine.cs:1442,1465` back to `Count > 0`, or the `FirstOrDefault` at :1567 back to the plain form. The first adds a false HXT008 and an `EvidenceSchemaOrPolicy` exit after a successful withdrawal; `PostWithdrawalProvisioningFailureStopsSessionAppHostAsync` still passes. Assert the `TopologyOrLifecycle` exit and the absence of HXT008 in its hold cases.
- [x] [Review][Patch] `attach --end` human output never verifies the recorded outcome [`src/libraries/Hexalith.Builds.Tooling/Diagnostics/ToolDiagnosticFormatter.cs:123`] — low; V3, pre-verified. Deleting this line fails no test. The rejection above of "silently drops a late or repeated outcome" relies on the returned record showing `withdrawn` or the first outcome. Extend `HumanOutputShowsAttachedRunAndHoldDeadlineAsync` (`AttachAdmissionTests.cs:275`) with human-mode ends: `outcome=failed` for a normal end and `outcome=withdrawn` for a late one.
- [x] [Review][Patch] README sends attached-work termination to Platform story 2.9 [`README.md:554`] — low; A2. The 2026-10-30 split in the Platform deferred-work ledger moved that obligation to the follow-up `attached-test-execution-and-expiry-enforcement`. Name the follow-up instead.

**Rejected (third pass):**

- low — B2: on owner cancellation, the command stops the AppHost before `DownWithinBudgetAsync` records cleanup state. HXR037 "no cleanup started" is then inaccurate, but only if that record also fails after a successful withdrawal, and correcting the wording needs new branches. The second stop of the disposed `Process` is harmless: `InvalidOperationException` is caught and `Dispose` is idempotent.
- low — B3: the `developer-stop` label on automatic cleanup was already rejected above. `cleanup`/`ci-job-*` are reserved v1 end reasons. A legacy null outcome under `terminal-outcome` is accepted by spec.
- low — B4: a corrupt `attachments.json` blocking cleanup until repaired was already rejected above; failing closed is the specified rule.
- false — B5: a late or repeated `--end` outcome being dropped is required by the frozen intent, and the returned record shows `withdrawn` or the first outcome. A late `failed` takes the same code path as the tested late `passed`.
- low — B6: an attachment-metadata failure turning retention into pending cleanup was already rejected above.
- low — B7: attached-failure retention is derived from attachments, not stored. Admission returns early for attached failures. The listing shows `not-retained` only when `attachments.json` is unreadable, and it already flags that owner unverifiable. The fix adds a branch for corrupt metadata.
- low — B8: the schema-less `attachment-withdrawals.json` was already rejected above.
- low — B9: the success wait locking and rewriting the report on every poll was already rejected above.
- false — B11: the result contract has no outcome field and `ToContract` must stay unchanged (Code Map). `failureRunIds` already tells an attached failure apart from an owner failure under the `local-failure` reason.
- false — B12: the required `--outcome` is mandated by the frozen intent and documented in the README's attach section.
- low — B13: the 4.5 s sleeps were already rejected above. The listing test asserts each outcome structurally before its looser output `ShouldContain` checks.
- low — E2: same as B6; the persisted Run/Debug variant still needs an attachment-metadata failure.
- low — E3: a refused down leaving HXC130/`in-progress` committed was already rejected above.
- false — E5: an attached failure recorded after down's `in-progress` write but before withdrawal is a real failure that ended before withdrawal. Explicit `down` is the specified release, so `released` with that failure id is accurate.
- low — E7: with a corrupt `attachments.json`, the pending write commits `selected-test.json` while `TestResultWriter` throws. The HXT008 then says pending was not recorded, and the active state stays `not-requested`. This needs corrupt metadata, which already refuses admission and down. It is the open 2.6 deferred item about `TestResultWriter` throwing on corrupt attachments, and the fix is not a direct correction.
- low — E9: same claim as B6.
- low — A3: `WithdrawAsync` returning cumulative withdrawals is the deliberate design from the B03/B05 resolution and is documented in its XML comment; it does not just return this pass's records. Changing it would rework the durable report.

### Third-pass resolution (2026-10-30)

All six third-pass patches are implemented. Sessions record whether their owner has a local execution context (`CompositionRunSession.LocalExecution`, set by the engine from the same rule `ExecutionContext()` records). `DownAsync(session)` and `DownWithinBudgetAsync` stop the AppHost before the cleanup lock when admission can never attach the owner (no selected test, or a non-local context). That stop kills without waiting on an exhausted budget and disposes the process. Attachable local owners keep the stop after durable withdrawal. `StopWithdrawnSessionAsync` is renamed `StopSessionAsync`. Both incomplete-down merge sites now drop repeated diagnostics. The locality checks in `TestResultWriter` and `CompositionRunListing` guard non-string `kind` values; the listing had the same unguarded call. The README names the follow-up `attached-test-execution-and-expiry-enforcement`.

New coverage: `CiSessionStopsAppHostOnEarlyCleanupExitsAsync` (exhausted budget, unverifiable state) and `SessionDownStopsUnattachableAppHostWhileCleanupLockIsHeldAsync` use live AppHosts. `PostWithdrawalProvisioningFailureStopsSessionAppHostAsync` now asserts exit classification and HXT008 count, and gains a blocked-marker case. `IncompleteTeardownAfterWithdrawalKeepsCleanupClassificationAsync` pins the final classification. `HumanOutputShowsAttachedRunAndHoldDeadlineAsync` checks human ends (`outcome=failed`, late `outcome=withdrawn`). The non-string `kind` tests are `NonStringExecutionKindIsListedAsNotLocalAsync` and `NonStringExecutionKindRefusesWithoutEscapingAsync`. Reverting each fix in a scratch worktree made its targeted tests fail.

Verification ran in a scratch worktree, because concurrent Story 3.1 edits in the shared checkout did not compile. The focused Debug build passed with 0 warnings and 0 errors. The full build is still blocked by the pre-existing EventStoreHost API errors. The 18-class run passed 552 of 555 cases. The seven Story 2.7 classes now hold 306 cases. Two failures came from load (load average above 40) and passed in three isolated reruns each. The third, `VsTestFixtureSdkPinMatchesRepository`, is a pre-existing SDK pin mismatch (10.0.403 against 10.0.402). See [third-pass verification](../../../../../references/Hexalith.Builds/evidence/2-7/third-pass-verification.json). A concurrent session committed the source and README changes as Builds `d409ba1`, together with unrelated AppHost files. That commit lacks the follow-up documentation-comment fix for analyzer RCS1181 on `CanHoldAttachments`. That fix and the test changes remain uncommitted in the Builds checkout.

### Fourth-pass review triage (2026-10-30)

Scope: the third-pass patch only, which is Builds `d409ba1` without the unrelated AppHost files, plus the uncommitted `CanHoldAttachments` documentation comment and the three test files. All are diffed against `25dae30`; evidence is excluded. Layers: blind (FB), edge-case (FE) and verification-gap (FV). Each finding is classified independently before grouping.

| Finding | Verdict | Route | Verified evidence |
| --- | --- | --- | --- |
| FB01a: session `LocalExecution` can disagree with the recorded owner context; ignores `ContinuousIntegrationOverride`; defaults to `true` | false | reject | Both values come from the same `GITHUB_ACTIONS`/`CI` rule read in the same process: `ExecutionContext()` is recorded at `CompositionEngine.cs:793,2433` and `IsLocalExecution()` is read at :1779. `ContinuousIntegrationOverride` feeds neither. The only production constructor sets the flag explicitly, so the default reaches only test-built sessions. |
| FB01b: `LocalExecution` doc says the owner "recorded" a local context | low | patch | `CompositionRunSession.cs:59-63`: the value is read from the process environment when the session becomes ready, not from the recorded `ExecutionContext`. Direct wording correction. |
| FB02: no test pairs the production flag with recorded context; the locality theory's CI cases use the default flag; the HXR024 and CI held-lock exits are untested | false | reject | `DownWithdrawalRequirementFollowsAdmissionLocalityAsync` pins the state-based gate in `DownOwnedCoreAsync`, which runs the same way on both session paths. `StopSessionAsync` runs unconditionally before `DownCoreAsync` for unattachable sessions, so every early exit shares one stop, and the `CanHoldAttachments`-true mutation already fails three tests. The production-assignment gap is FV01. |
| FB03: HXT008 repeats at the stalled HXR023, `WithdrawalRefusal` and final exits | low | patch | `bookkeeping` gains one `RecordingFailure()` per failed write. 2.7 now returns it at the stalled exit (2.6 returned only `[stalled]`) and through `WithdrawalRefusal`, neither deduplicated. A `cleanup.lock` open failure followed by a marker failure on a local owner yields two HXT008 entries beside HXR037. |
| FB04a: the stalled-provisioning exit classifies `TopologyOrLifecycle` while sibling exits classify HXT008 as `EvidenceSchemaOrPolicy` | low | defer | Pre-existing: in Builds `184a79a`, the stalled exit already returned `TopologyOrLifecycle` while the cancelled `IncompleteDown` sibling classified recorded bookkeeping failure as `EvidenceSchemaOrPolicy`. 2.7 only made HXT008 visible there. |
| FB04b: the `blockMarker` theory lacks the `(false,*,true)` and `(true,false,true)` cases | false | reject | The attachable blocked-marker refusal is pinned by `DownWithdrawalRequirementFollowsAdmissionLocalityAsync` (local strict HXR037). AppHost survival until withdrawal is pinned by `SessionCleanupKeepsLiveAppHostUntilWithdrawalAndReportSucceedAsync`. `(false,*,true)` concerns the FB04a classification. |
| FB05: Run/Debug catch and `finally` callers (`ModuleCommandExecutionService.cs:785,847`) discard results and can leave a local selected-test AppHost running | false | reject | That method never sets `SelectedTest`; only the selected-test path (:1111–1218) does. `CanHoldAttachments` is therefore false, and `StopSessionAsync` runs before every cleanup exit. |
| FB06: Run/Debug AppHosts are now killed without waiting | false | reject | A kill happens only after graceful stopping fails or the bound is spent. The 2.6 tag sweep removed the same owned process tree anyway, and the early kill is what closes the third-pass leak on exits that never reach the sweep. |
| FB07: `NonStringExecutionKindRefusesWithoutEscapingAsync` does not prove non-locality | false | reject | Locality is unobservable there: contract validation refuses any non-string `kind` whatever the locality decision. The observable defect, an escaping `InvalidOperationException`, is pinned and was mutation-checked. |
| FB08: the locality predicate is copied in four places | low | reject | No divergence remains after the guards. Consolidating it is a cross-file refactor rather than a direct correction, and the duplication causes no current user-visible error. |
| FB09: the human-output test does not repeat `--end`; the `[..32]` id parse is brittle | false | reject | Immutability across repeated ends is pinned by `AttachedFirstOutcomeIsImmutableAsync` (3 cases), and the formatter line by the new human assertions. Issued ids are fixed 32-character run ids. |
| FB10: the incomplete result for a kept attachable AppHost omits its process id and leaves the handle undisposed | low | reject | Reachable only on pre-withdrawal refusal exits (lock contention, unverifiable state, withdrawal failure). State keeps `AppHostProcessId`, so a retried `down` stops it, and the handle is released when the runner exits. Reporting it needs guards for exited or disposed handles. |
| FB11: README inaccuracies | false | reject | New sessions always record a context, so the session list cannot include context-less owners. The attachable counterpart is stated (HXR037, and stopping only after durable withdrawal). The follow-up id is what third-pass A2 required. An OS-refused kill is not a runner cleanup exit. |
| FE01: session locality disagrees with recorded state | false | reject | Same claim as FB01a and the same refutation. |
| FE02: an attachable session returns HXR024 before any stop | low | reject | This needs tampered state for the session's own run id. Staying fail-closed before withdrawal is the specified rule, the same class as the earlier corrupt-metadata rejection, and the fix adds a branch. |
| FE03a: HXT008 is reported twice at the stalled or final exit | low | patch | Same defect as FB03. |
| FE03b: stalled-exit classification differs from its siblings | low | defer | Same pre-existing inconsistency as FB04a. |
| FE04: stopping first, then an early `IncompleteDown`, leaves stale ready state | low | reject | Identical to 2.6, whose `DownAsync(session)` stopped first and then returned `IncompleteDown` on `cleanup.lock` failure. The result reports incomplete cleanup and retry, and the fix needs a new write under a fresh allowance. |
| FE05: the listing counts failed attachments for non-local owners | false | reject | Admission refuses non-local owners with HXR035, and `Text(context, "kind")` admits only the string `local`, so no non-local owner can hold a failed attachment. Same refutation as the earlier listing rejection. |
| FE06: `evidence/2-7/README.md` still defers attached-work termination to story 2.9 | low | patch | The deferred-work ledger names the follow-up `attached-test-execution-and-expiry-enforcement`. Direct wording correction. The spec task-line part is rejected because its fix would edit this build's spec. |
| FV01: the production `LocalExecution` assignment (`CompositionEngine.cs:1779`) is never verified | medium | patch | Pre-verified gap. Every test session is hand-built, so removing the initializer or inverting it re-opens the CI AppHost leak, or stops local AppHosts before withdrawal, without any test failing. |
| FV02: deduplication at the state re-read exit is untested | low | reject | Reaching that exit needs state corruption between two locked reads. The FB03 patch's shared merge places this site under the existing `blockMarker` coverage. |
| FV03: the `LocalExecution` doc comment is inaccurate | low | patch | Same defect as FB01b. |

Grouped patch work: (P1) FV01, a real `StartAsync` test of the session locality flag; (P2) FB01b/FV03, the doc comment; (P3) FB03/FE03a, one deduplicating bookkeeping merge for every exit; (P4) FE06, the evidence README pointer. FB04a/FE03b are deferred to the ledger.

Coordinator review fixes: `ReadySessionLocalityMatchesRecordedExecutionContextAsync` runs the real `StartAsync` locally and under complete GitHub Actions metadata. It asserts that `LocalExecution` agrees with the recorded owner `ExecutionContext.kind`. `DownOwnedCoreAsync` now records the bookkeeping failure idempotently, so a result reports HXT008 at most once (`RepeatedBookkeepingFailuresReportOneRecordingFailureAsync`). The `LocalExecution` documentation now describes process locality. The evidence README names the follow-up instead of story 2.9. The 25 targeted cases pass. These changes are uncommitted in the Builds checkout.

### Fourth-pass coordinator verification (2026-10-30)

Verification ran in a scratch worktree at Builds `d409ba1` with only the Story 2.7 uncommitted changes applied; the concurrent Story 3.1 hunks were left out. Every focused build had 0 warnings and 0 errors; the full build is still blocked by the EventStoreHost errors already recorded. The first seven-class run exposed a fixture timing defect: `AttachedFailureRetainsPassedOwnerWithoutWaitingForPeerAsync(beforeOwner: True)` sleeps 1 s against the fixture's 2 s native execution limit. `OwnerRun` now raises that limit to 60 s for delayed native runs, as it already did for blocked runs. In the rerun, 308 of 309 cases passed, including every matrix-row test and both new fourth-pass tests.

The remaining failure is `CancellationPublicationRefusalPreservesLiveAppHostAsync`. It failed at the same position in both seven-class runs. It passed in three isolated reruns, with its class alone (121/121) and in three bisect combinations. Its live AppHost carries the shared fixed test run id, and run-process discovery scans the whole machine, so another teardown for that id stops it. This test-isolation hazard predates this pass and is recorded in the deferred-work ledger. See [verification](../../../../../references/Hexalith.Builds/evidence/2-7/third-pass-verification.json) (`coordinatorVerification`) and the `fourth-pass-*.xml` results.

### Review Findings — fifth pass (2026-10-30)

Scope: the whole Story 2.7 change at its final state. The seven Builds story commits (`a13d797`, `4d93e4f`, `ba81bb1`, `c7b16ec`, `e10d259`, `d409ba1` without its unrelated `RunTopology.cs`/`WorkspaceAppHostTests.cs` hunks, and `84ac6d3`) were replayed onto `184a79a` in a scratch worktree. That gives 16 source/test/README files, +1,772/−118; evidence and `.gitattributes` are excluded. Every remaining difference from Builds `84ac6d3` belongs to the interleaved candidate-policy commits. Layers: blind (BH), edge-case (EC), verification-gap (VG) and acceptance (AA). Line anchors refer to Builds `84ac6d3`. Findings that repeat earlier dispositions keep them.

- [x] [Review][Patch] Attached-failure retention is silent on the owner command [`src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:1441`] — low; BH-4. Decision resolved 2026-10-30: option 1, add an informational `HXI012`. When an attached `failed` retains a passed owner, the owner exits 0, skips cleanup and reports nothing about it: no diagnostic names the failed attached run, says the environment stays up, or points to `down`. An owner's own failure at least surfaces `HXT007` ("inspect retained diagnostics"). Before 2.7, a passed owner never exited while leaving resources running, so this is new silent leftover state in the "attached fails, owner passes" matrix row. The listing is the only signal. The spec requires listing, not command output, and an informational diagnostic would be a new rule id (public surface). Options: (1) add an informational `HXI012` (cleanup phase, category None) naming the failed attached run ids and "run down to release", plus the README and one assertion in `AttachedFailureRetainsPassedOwnerWithoutWaitingForPeerAsync`; (2) defer to the follow-up `attached-test-execution-and-expiry-enforcement`; (3) accept listing-only visibility.
- [x] [Review][Patch] `attach --end` after a complete cleanup refuses `HXR033 owner-unknown` instead of returning the first record [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionAttachAdmission.cs:164`] — medium; AA-1+BH-1. `EndAsync` checks for a verified owner state before it looks up the attachment. A complete `down`, or a complete owner cleanup, deletes that state, while `attachments.json` stays in diagnostics (`AttachedFailureRetainsPassedOwnerWithoutWaitingForPeerAsync` reads it after `down`). So every `developer-stop`, `owner-cancelled` or `expired` record followed by complete teardown is refused, against the Always rule "Ending an already-ended attachment returns its first record". Fix: when the owner state is absent, read `attachments.json` read-only and return an already-ended target as `ended`. Unended or unknown targets keep `HXR033`, and nothing is written. Cover `--end` after `down` for a `developer-stop` peer.
- [x] [Review][Patch] No test pins the post-withdrawal failure re-check when Ctrl+C lands after the last hold-wait poll [`src/libraries/Hexalith.Builds.Tooling/Runtime/ModuleCommandExecutionService.cs:1441`] — medium; VG-1, pre-verified. After a cancelled hold wait, `cleanup` stays true. `cleanup = cleanup && !attachedFailure` is then the only guard for a failure recorded after the last poll, and deleting that line fails no test. Add an `OwnerRun` case with a long `HoldPollInterval`: wait for the result, end the seeded hold `failed`, cancel. Assert `Cleanups == 0`, the workspace kept, disposition `retained` and listing `failure-retained`.
- [x] [Review][Patch] A recorded expiry relabels a lineage retry as `attachment-ended` [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionAttachAdmission.cs:274`] — low; EC-4. `Retry` maps any `EndedAtUtc` to `attachment-ended`. Now that `ObserveAsync` records expiries on every owner poll, retrying an expired lineage gets `attachment-ended` ("a fresh request needs admission") or `attachment-expired` ("its expiry is immutable"), depending on observation timing; 2.6 returned `attachment-expired`. Exclude `EndReason == "expired"` from the ended label and extend the retry test with a recorded expiry.
- [x] [Review][Patch] The withdrawal clamp for holds accepted after the withdrawal clock reading is untested [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionAttachmentStore.cs:114`] — low; VG-2, pre-verified. No test passes `now < AcceptedAtUtc`. Replacing the clamp with plain `now` would write `EndedAtUtc < AcceptedAtUtc`, fail `IsConsistent` on every later read, and leave admission `owner-unverifiable` and `down` stuck on `HXR037`. Add a `WithdrawAsync(..., hold.AcceptedAtUtc.AddSeconds(-1))` case asserting `EndedAtUtc == AcceptedAtUtc` and a successful `ReadAsync`.
- [x] [Review][Patch] No test asserts the `HXR037` refusal's outcome rule and exit code [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:952`] — low; VG-3, pre-verified. All four `HXR037` assertions only check that the diagnostic is present. A refusal that is built as passed, or classified by a preceding `HXT008`, would go unnoticed. Assert `Outcome.RuleId == "HXR037"` and `ExitCode == TopologyOrLifecycle` in `DownRequiresDurableWithdrawalAndReportsBeforeTeardownAsync` and in the local case of `DownWithdrawalRequirementFollowsAdmissionLocalityAsync`.
- [x] [Review][Patch] No test shows an attached `cancelled` (or `passed`) outcome is not a failure [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionAttachmentStore.cs:139`] — low; BH-11. `cancelled` is only checked for persistence in `AttachedFirstOutcomeIsImmutableAsync`. Widening the seven `Outcome == "failed"` checks to include `cancelled` would pass every test, yet would retain environments on attached cancellation, against "Attached cancellation affects only itself". Add a cancelled attachment to the listing test and assert it is absent from `FailureRunIds` and does not establish `failure-retained`.
- [x] [Review][Patch] Two ordering tests rely on the 1 s `delayNative` sleep instead of the native barrier [`test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:701,750`] — low; BH-8. `WaitForOwnerAsync` does not wait for native start. Under load, the native run can finish before `EndAsync` or `cancel`. Then `beforeOwner: true` silently exercises the during-wait path, and `AttachedFailureThenOwnerCancellationKeepsRetentionAsync` fails its `owner-cancelled` peer assertion. Use `blockNative` and write `native-release` after the ordering point, as RB09 did.
- [x] [Review][Patch] `UnrecordableWaitExpiryReportDefersCleanupUntilDownAsync` creates its blocking report directory only after a 2 s hold may already have expired [`test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:943`] — low; BH-9c. The directory is created after `WaitForResultAsync`, which adds at least 350 ms of polling and settling after result publication. If the first observed expiry lands before that, the report is written and cleanup runs, or `CreateDirectory` hits an existing file. Create the directory before releasing native completion.
- [x] [Review][Patch] `PostWithdrawalProvisioningFailureStopsSessionAppHostAsync(cancelBound: true)` gives pre-withdrawal bookkeeping and the session stop only 1 s [`test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs:1400`] — low; BH-9b. The marker, `in-progress` record, result writer and withdrawal (or, for environment-only owners, the graceful stop) must all finish inside that bound. Otherwise the case yields `HXR037` or misses `in-progress` instead of the asserted `HXR023`. Raise the bound to a few seconds; the provisioning lock still forces the expiry path.
- [x] [Review][Patch] `TestResultWriter` reads the clock once per hold [`src/libraries/Hexalith.Builds.Tooling/TestEnvironment/TestResultWriter.cs:52`] — low; BH-10. The replaced `ReadContractBinding` judged every hold against one `now`. Holds in one snapshot can now be projected at different instants. Read the clock once before the loop.
- [x] [Review][Patch] CLI help and README omit that `--outcome` is required with `--end` and refused with `HXR032` [`src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs:198`] — low; BH-13. The `--outcome` description lists the values without saying it is required. The README says `--end` requires `--outcome` but names `HXR032` only for hold refusals. Add "Required with --end" to the option description, and the missing/invalid-outcome `HXR032` to the README attach paragraph (`README.md:532`).

**Rejected (fifth pass):**

- false — EC-1: attachable-session early exits (busy `cleanup.lock`, unverifiable state, exhausted budget) keeping the AppHost are the specified non-destructive pre-withdrawal behavior (first-pass patch, third-pass resolution). State keeps `AppHostProcessId`, so a retried `down` stops it.
- low — EC-2: a retained owner turning pending on an attachment-metadata or withdrawal failure was already rejected in the first and third passes.
- low — EC-3+BH-3: the extra `ReadAsync` after a committed `WithdrawAsync` (and after the success wait) can only fail on an I/O fault or a 5 s allowance expiring in the gap. The result is a truthful pending cleanup that `down` retries, and the fix needs a new branch or a changed `WithdrawAsync` result.
- low — EC-5: the stalled-exit classification was already deferred in the fourth pass (FB04a/FE03b); no new ledger entry.
- low — EC-6: the fresh stop timer starting before the cancellation metadata matches the success-path ordering. Each metadata step has its own 5 s cap and normally takes milliseconds, and an exhausted budget yields a truthful retryable incomplete cleanup.
- low — VG-4+EC-7: rewriting `attachment-withdrawals.json` on every poll was already rejected in the first and third passes.
- low — EC-8: listing `not-retained` when `attachments.json` is unreadable was already rejected (third-pass B7); the owner is flagged unverifiable.
- low — EC-9: automatic cleanup recording `incomplete` with `HXR037` rather than pending `HXT008` was already rejected in the first pass; the README states the specified rule.
- false — EC-10: session locality and the recorded context come from the same process-environment rule; same refutation as fourth-pass FB01a, now pinned by `ReadySessionLocalityMatchesRecordedExecutionContextAsync`.
- false — AA-2+BH-2: the matrix's "`--end` pass records it" is met for the ended hold. Every attachable teardown runs `WithdrawAsync`, which rewrites the cumulative report, including `--end`-recorded expiries, before cleanup. Other holds' expiries are recorded by the next owner or `down` pass and projected in listings.
- low — BH-5: `HXI011` carries the run ids and reason as the spec requires, and `attachment-withdrawals.json` holds them structurally. Structured diagnostic data would be new public surface.
- false — BH-6: listing a projected expiry as ended/`withdrawn` is what the frozen intent requires ("Unended expired holds show as `withdrawn` without any write"). Under the policy, the runner clock decides expiry.
- false — BH-7: the repeated outcome literals all agree (no misspelling in Runtime or TestEnvironment), and no divergent consumer was named.
- false/low — BH-9a: in `ExhaustedStopBudgetStillRecordsCancellationAndWithdrawsAsync`, the 5 s cancellation allowance starts only after the 4 s stop phase, so the 4.5 s gate leaves ample slack. `CancellationPublicationRefusalPreservesLiveAppHostAsync` does have about 0.5 s of slack, but its recorded fourth-pass failure was `observer.HasExited` (the shared run-id hazard), and widening the margin needs shared fixture timing changes.
- false — BH-12: no test uses an undefined knob combination; fixture size and duplication cause no failure.

### Fifth-pass implementation review triage (2026-10-30)

Scope: the twelve fifth-pass corrections since Builds `bdd369c9544af78b1b975c0230f75a753fa4433b`, including their evidence. The original full baseline diffs were captured separately; they contain substantial unrelated concurrent work. B = blind, E = edge-case, V = verification-gap. Each report is classified separately before grouping.

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| B1: a durable expiry retries successfully after clock rollback | medium | patch | `Retry` ignores an expired end and tests only the new clock. The reviewer reproduced `attach-retried` for an expired/withdrawn record at expiry minus one second. The recorded reason must take precedence. |
| B2: README promises HXR032 for outcome without end | low | patch | `CreateAttachCommand` routes mixed admission options through `WriteParseFailureAsync` (HXC001). Correct the new documentation and pin the existing mixed-option test; missing/invalid end outcomes remain HXR032. |
| B3: HXI012 is absent from persisted lifecycle diagnostics | false | reject | HXI012 is the approved owner-command notice. Durable `test-result.json` already records `failure-retained`, `failureRunIds` and its reason; the reported missing explanation is present independently of the informational rule. No requirement says every post-publication informational diagnostic must be republished. |
| B4: File.Exists treats invalid owner storage as absence | low | patch | A directory at the owner-state path makes TryReadAsync return null and File.Exists false, enabling archive recovery. Reuse the existing strict ReadIfExistsAsync helper so only confirmed absence admits read-only recovery. |
| B5: last-poll regression has no explicit poll barrier | low | reject | WaitForResultAsync observes publication plus settling, rather than a deterministic poll event. A heavily delayed finalizer could exercise the earlier detection path. An explicit observation seam or new fixture protocol adds complexity for this rare test schedule; the new normal-path regression and existing cancellation cases pass. |
| B6: failed native-barrier tests can leave the child waiting | low | defer | OwnerRun.DisposeAsync already ended the hold without releasing blockNative before this pass; older blocked-native tests use the same fixture. The added uses expose an existing failure-path fixture cleanup weakness, not a runtime withdrawal defect. |
| B7: passed/cancelled listing tests omit independent lifecycle checks | low | reject | The new test pins the changed listing surface, while the runtime checks continue to use exact Outcome == failed predicates. No incorrect cleanup/admission outcome was demonstrated. Additional complete lifecycle scenarios add fixture complexity beyond a direct correction. |
| B8: later cleanup timestamp contradicts attachment snapshot | false | reject | cleanup.observedAt and retention.recordedAt describe their own later metadata observations; neither is the attachment observation time. Every hold now uses one timestamp, as required. No contract equates those separate instants. |
| B9: referenced fifth-pass logs are ignored | low | patch | The files exist locally but *.log prevents inclusion in the reviewable change. Retain verbatim .txt copies and point the manifest/README at those tracked-compatible paths. |
| B10: reused EventStoreHost reference lacks hash/provenance | low | patch | Focused builds explicitly reuse an existing artifact because the broad build fails. Record its available binary identity and state unknown source provenance honestly; these tests use inert topology doubles and do not execute that host. |
| E1: durable expiry can retry after backward clock movement | medium | patch | Same verified defect as B1, with the same minimal reason-first correction. |
| E2: concurrent completed down can receive a stale HXI012 notice | low | patch | RecordTestOutcomeAsync preserves prior CleanupDisposition complete and returns that completed record, but the new notice checks only TerminalOutcome.Success. Require the returned retained/not-requested disposition too. |
| V1: shared attachment clock sampling lacks a distinguishing test | low | reject | Pre-verified gap accepted: existing fixtures would pass with per-item sampling restored. The implementation is a single local clock capture with no branch; a controllable-clock seam solely to distinguish microsecond-boundary behavior adds more complexity than this direct correction, for a rare snapshot edge. |
| V-other1: durable expiry retries after clock rollback | medium | patch | Independently reproduced against the built Tooling DLL; same defect as B1/E1. |

Grouped patches: reason-first expired retry (B1/E1/V-other1); truthful mixed-option documentation (B2); strict absence detection (B4); durable verification logs/reference identity (B9/B10); returned-disposition guard for HXI012 (E2). B6 is independently deferred.

### Fifth-pass completion (2026-10-30)

All twelve fifth-pass corrections and all five grouped implementation-review patches are complete. The final coordinator run passed all 318 cases across seven classes, with zero errors, failures, skips or not-run cases. Named XML parsing verified every frozen matrix row and the new clock-rollback, strict-absence, mixed-option and concurrent-down regressions. All 17 story code/test hashes and all five current artifact hashes remained unchanged during verification. [Coordinator evidence](../../../../../references/Hexalith.Builds/evidence/2-7/fifth-pass-coordinator-verification.json) preserves commands, results and limits.

Focused Debug Tooling/CLI and Module.Tests builds passed with zero warnings/errors. The full project-reference build remains blocked by seven pre-existing EventStoreHost API errors; its retained [build output](../../../../../references/Hexalith.Builds/evidence/2-7/fifth-pass-build.txt) remains a separate limitation. Existing EventStoreHost reference artifacts have recorded hashes and explicitly unknown source provenance; no live qualification is claimed.

The independent review findings were classified individually above. Every accepted patch is resolved, including permanent recorded expiry despite clock rollback and suppressing HXI012 after a concurrently completed down. One pre-existing OwnerRun native-barrier disposal weakness is deferred; no product behavior is deferred from the frozen intent. The original baseline identifiers and frozen content are preserved. Completion commits are local; no remote operation was performed.

Local Builds completion commit: `cc0db51b800be1d0d5badc3780395cfb5953d0f5`. Platform completion stages this exact gitlink plus only the Story 2.7 spec, status, evidence and new deferred fixture entry.

### Review Findings — sixth pass (2026-10-30)

Scope: the whole Story 2.7 change at its final state. The eight Builds story commits (`a13d797`, `4d93e4f`, `ba81bb1`, `c7b16ec`, `e10d259`, `d409ba1` without its unrelated `RunTopology.cs`/`WorkspaceAppHostTests.cs` hunks, `84ac6d3` and `cc0db51`) were replayed onto `184a79a` in a scratch worktree. That gives 16 source/test/README files, +2,002/−122; evidence is excluded. Every remaining difference from Builds `cc0db51` in those files belongs to the interleaved candidate-policy commits. Layers: blind (BH), edge-case (EC), verification-gap (VG) and acceptance (AA). Line anchors refer to Builds `cc0db51` unless marked Platform. Findings that repeat earlier dispositions keep them.

- [x] [Review][Patch] README listing paragraph still says a passed owner with live holds shows cleanup as pending [`README.md:511-513`] — low; AA-1+BH-2. When an attached failure retains a passed owner, the listing reports `cleanup=not-requested` and `retention=failure-retained` even while a peer hold is live (`CompositionRunListing.cs:86`, asserted in `AttachedFailureRetainsPassedOwnerWithoutWaitingForPeerAsync`). Add "unless an attached failure retained the environment".
- [x] [Review][Patch] Platform contract still says withdrawal ordering and `withdrawn` outcomes are later work [Platform `docs/contracts/test-environment-v1.md:340-343`] — low; BH-1. Story 2.6 wrote this descriptive runner-status text and 2.7 left it stale. It also says a passed owner always waits for every live hold, which an attached failure now ends. Update both sentences: withdrawal on expiry, owner cancellation and `down`, attached-failure retention, and only CI job bounds left for 2.8. Do not touch schema meaning or reader invariants.
- [x] [Review][Patch] README "Its first outcome is immutable" follows the HXC001 sentence, so "Its" names mixed options [`README.md:535`] — low; BH-5. Replace "Its" with "An attachment's". The proposed restructuring of the paragraph is rejected: it names no reader harm beyond style.
- [x] [Review][Patch] No test pins the completed-cleanup guard in `RecordOwnerCancellationAsync` [`src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionEngine.cs:617`] — low; VG-1, pre-verified. After a complete exact `down`, `ReadOwnedStateAsync` rebuilds the state from `owner.json`, so the `CleanupDisposition != "complete"` guard is the only thing that stops owner cancellation from writing the deleted state file again. Removing it fails no test, and the owner would then reappear in `list`. Add an `AttachAdmissionTests` case: `ReadyOwnerAsync`, a successful `DownAsync`, then `RecordOwnerCancellationAsync`. Assert that the state file is absent and the listing has no entry for the owner.

**Rejected (sixth pass):**

- low — VG-2+EC-4: the success wait rewriting `attachment-withdrawals.json` on every poll was already rejected in the first, third and fifth passes.
- low — EC-1: a fresh attach right after an attached failure on a passed owner can hit `HXR034 isolation-unverifiable`. The first committed record carries the unverified placeholder until the retained survivors are recorded. That window is one poll in normal operation, and it becomes permanent only after a retention write that already reports HXT008. Owner-failure retention has had the same window since 2.5, and the fix needs a new admission branch.
- low — EC-2: an attachment-metadata or withdrawal failure turning a retained owner into pending cleanup was already rejected in the first, third and fifth passes.
- low — EC-3: losing attached-failure retention when the `ObserveAsync` report write fails is the same metadata-failure class as EC-2. It needs an I/O fault, the pending result is truthful, and `down` releases it.
- low — EC-5: automatic cleanup recording `incomplete` with HXR037 rather than pending HXT008 was already rejected in the first and fifth passes.
- low — EC-6: a refused down leaving `cleanup-request.json` committed was already rejected in the first and third passes.
- low — EC-7: an attached `failed` ending after the owner's cleanup is pending lists as `failure-retained` with `cleanup=pending`. That is truthful, since only `down` releases either state. The in-progress window is third-pass E5 (rejected false).
- low — EC-8: an owner recording retention from a stale record while a concurrent `down` is in progress keeps `in-progress` (`RecordTestOutcomeAsync` preserves it). Down's final write then replaces the disposition. The same race exists for owner-failure retention since 2.5, and the lock-contention window is milliseconds.
- false — EC-9: `LocalExecution` and the recorded context both come from `IsLocalExecution()` in the same process; same refutation as fourth-pass FB01a.
- low — BH-3: a corrupt `attachments.json` blocking `down` with HXR037 until repaired was already rejected in the first pass. Failing closed is the specified rule, and the metadata corruption is rare.
- low — BH-4: the schema-less, undocumented `attachment-withdrawals.json` was already rejected in the first and third passes.
- false — BH-6: no writer produces an inconsistent record. Admission builds consistent holds, `EndTime` and `WithdrawAsync` clamp (the clamp is pinned since the fifth pass), and `ObservedAt` sets `expired`/`withdrawn`. `IsConsistent` is only called on normalized records, so a null terminal outcome never reaches it.
- low — BH-7: the three attachment-snapshot blocks and the cleanup flags agree today. Consolidating them is a refactor, not a direct correction; same reasoning as fourth-pass FB08.
- low — BH-8: on owner cancellation, the second withdrawal and stop inside `DownWithinBudgetAsync` are idempotent no-ops. The HXR037 wording after an already stopped AppHost was already rejected as third-pass B2.
- low — BH-9: `test-result.json` keeps the `failureRunIds` known when it was written. A later attached failure appears in the listing and in the result republished by `down`. The contract defines results as point-in-time snapshots, and republishing on every `--end` is new behavior.
- false — BH-10: `ContinuousIntegrationOverride` is an internal test seam that no production code sets. In production, all three CI checks read the same `CI`/`GITHUB_ACTIONS` variables.
- false — BH-11: the frozen intent limits `--outcome` to `passed|failed|cancelled` and makes a local attached `failed` establish retention. Attached-run result documents and causes are out of scope (2.9 and the follow-up).
- false — BH-12: `state` (ended or recorded) and `outcome` (first outcome or `active`) are separate fields. Human output is read by key, not position; `active` was already accepted in the first pass.
- low — BH-13: a `TimeProvider` seam was already rejected in the fifth pass (V1), and the Code Map specifies real short holds or an explicit `now`.
- false — BH-14: the only call that omits `attachments` (`FinishedOwnerReason`) returns before reaching it whenever a local attached failure exists, so no current result differs.

### Sixth-pass resolution (2026-10-30)

All four sixth-pass patches are applied. The Builds README listing paragraph now excepts an attached-failure retention from the pending-cleanup projection, and "Its first outcome" now reads "An attachment's first outcome". The Platform contract `docs/contracts/test-environment-v1.md` now describes attached-failure retention, first attachment outcomes and withdrawal on expiry, owner cancellation and `down`; only CI job bounds remain later work. Schema meaning and reader invariants are unchanged. `OwnerCancellationAfterCompletedDownKeepsTrackingRemovedAsync` pins the completed-cleanup guard in `RecordOwnerCancellationAsync`.

Verification ran in the Builds checkout with the focused recipe. The CLI build and the Module.Tests build (`-p:BuildProjectReferences=false`) both passed with 0 warnings and 0 errors. The new test passes. In a scratch worktree with the guard removed, it fails on `File.Exists(store.PathFor(owner.RunId))` being true; the unmutated Tooling passes there as a control. The seven-class story run (`AttachAdmissionTests`, `CompositionRunListingTests`, `LocalRunLifecycleTests`, `LocalRunLifecycleReviewTests`, `TestResultWriterTests`, `ModuleRunnerReviewRegressionTests`, `LocalRunSourceReviewTests`) passed 319 of 319 at load average 50. These changes are uncommitted in the Builds and Platform checkouts; no remote operation was performed.

## v6 story contract

As a developer,
I want attached runs ended cleanly and honestly when their environment goes away,
So that no withdrawn run is ever mistaken for a pass or a failure.

**Repo:** Hexalith.Builds · **Covers:** FR-4 (withdrawn outcome, retention), AR-13, SM-C4

**Acceptance Criteria:**

**Given** an attached run that reaches its hold limit
**When** the limit expires
**Then** the run ends and is recorded as withdrawn: neither a pass nor a failure, and never valid integration evidence

**Given** owner cancellation or an explicit developer stop
**When** attached runs are still active
**Then** they are ended and reported as withdrawn before any cleanup starts

**Given** a local attached run that fails while the owner passes
**When** the owner finishes
**Then** the environment is retained under the failure rule and listed with the failed run

**Given** an environment retained after a failure
**When** a later cancellation happens
**Then** the retention remains until an explicit developer cleanup
