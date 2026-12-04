---
ticket: 10
status: "in-progress"
type: "feature"
v6_key: "2-10-qualify-the-runner-lifecycle-on-the-reference-composition"
v6_source: "_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md"
baseline_revision: "a2d746475d77202ddd31d09980857eba9bf6b157"
v6_record_status: "in-progress"
title: '2.10 Qualify the runner lifecycle on the reference composition'
created: '2026-11-18'
route: 'dispatch'
baseline_commit: 'a2d746475d77202ddd31d09980857eba9bf6b157'
review_loop_iteration: 0
story_key: '2-10-qualify-the-runner-lifecycle-on-the-reference-composition'
course_correction: '../planning-artifacts/sprint-change-proposal-2026-11-18.md'
context: []
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** The [2026-11-18 rescope](../planning-artifacts/sprint-change-proposal-2026-11-18.md) calls for a local run of the nine lifecycle scenarios on Parties and one compact summary per scenario. On 2026-12-01, after Builds CLI `6.9.1` failed rows 7–9 with `HXT006` (fixed in Builds `028d8863`, first shipped in `v6.9.2`), Platform `v2.16.0` (`EventStore 5.8.0`) hit route-catalog disagreement against the published `Parties 4.0.3` image (`EventStore 5.6.0`), and CLI `6.12.4` (`g4-host` `EventStore 5.8.0`) hit `HXP020` against Platform `v2.11.1` (`EventStore 5.6.0`), the owner waived the latest-only CLI rule for **`6.10.0`** (the latest published `EventStore 5.6.0` CLI carrying the `028d8863` `HXT006` fix) and authorized running on local `../parties` branch `qual/2-10-cli-6-10-0` (`ed7cebc8`, based on `v4.0.3` `11f8a6cb`, no push) with Platform `v2.11.1` (`5b2102ec`) and Builds `v6.10.0` (`aebabdad`).

**Approach:** Maintain the stdlib Python driver (`eng/lifecycle-qualification/scenarios.py`), reading the `lifecycle-package` and `attached-lifecycle-package` suite entry paths from `module/hexalith.module-manifest.v2.json`. It runs the released `hexalith-module` (`6.10.0`) pinned by local Parties `ed7cebc8` against Parties' existing `lifecycle-package` and `attached-lifecycle-package` fixtures through their `control.json`. Confirm Docker on this host is quiescent before starting, run all nine scenarios live once with isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`, verify zero residue and `foreign.unchanged=true` across all rows, and commit a compact summary. The CI part and the tool acceptance and pins stay open for Story 2.14 and CiCd story 21.

## Boundaries & Constraints

**Always:**
- **Inputs:**
  - Use Parties `ed7cebc86fa6d316ec8484819e6930032129b4ba` (local branch `qual/2-10-cli-6-10-0` in sibling `../parties` based on `v4.0.3` `11f8a6cba608ef79a5c8fe96c789c3fe6ab66b05`, no push, bumping `.config/dotnet-tools.json` to `6.10.0`, aligning nested `references/Hexalith.Platform` to `v2.11.1` `5b2102ec4cb11b008ab904cb26c8deb550f5c62c` and `references/Hexalith.Builds` to `v6.10.0` `aebabdadadffa108801992253c7910f37437b115`, and guarding `Directory.Packages.props:23-26` with `and '$(HexalithSourceMappingMode)' != 'package'`; Platform's `references/Hexalith.Parties` gitlink remains unchanged) in a scratch git worktree.
  - Initialize only that worktree's nested `references/Hexalith.Builds`, at its committed catalog gitlink `aebabdadadffa108801992253c7910f37437b115` (`v6.10.0`), from local objects with no fetch. Record the catalog revision separately from the CLI release.
  - Restore the published Builds CLI (`6.10.0`, latest-only rule waived by owner because `6.10.1+` moved `g4-host` to EventStore `5.7.0`/`5.8.0` ahead of a published Parties `4.0.4+` image) from the worktree's `.config/dotnet-tools.json`. NuGet, registry, and verified Dapr toolchain pulls (using isolated `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2` home verified against `Props/dapr-toolchain-sha256.json` without modifying shell profiles) are allowed.
- **Package mode:** use package mode, as both profiles declare.
- **Environment:** leave `CI` and `GITHUB_ACTIONS` unset and fabricate no GitHub metadata. Confirm Docker on this host is quiescent (no other test suites mutating containers) before starting.
- **Isolation:**
  - Snapshot non-owned containers and `list` entries before and after the run.
  - Act only on run ids the driver issued.
  - Every exit path runs `down` for every issued run.
  - Verify zero residue and `foreign.unchanged=true` across all nine rows.
- **Evidence:** one `summary.json` and a short README table in `_bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-20261201/`, with no logs, archives, credentials or home paths.
- **Flaky failures:** one re-run is allowed for a failure that does not reproduce. Record the flaky test as a bug.

**Never:**
- Hosted workflows, dispatches, pushes or accepted-tool pin changes.
- Edits to Builds, Platform Composition, or Parties product/test source (the owner-authorized local `../parties` branch commit `ed7cebc8` is the only allowed Parties change). On a product refusal or defect (e.g. HXP020), stop and report it. Never patch allowlists; 2.14 owns them.
- A startup-timeout override. Pause the owned AppHost instead and keep the default 600 s deadline.

**Decisions (2026-11-18):**
- Replace the 4.47.0 controller. Delete `local.py`, `test_local.py`, `prepare.py` and `test_prepare.py`, so the new driver is the only one; the history stays in git.
- Keep the full spec despite its size.

**Decisions (2026-11-27):**
- Relax the 2026-11-21 latest-only CLI rule to run live on current Parties `ca637a01829c57d9163fb686a56bc82b094a10d9` with its signed pinned Builds CLI `6.5.1` and nested Builds catalog `055d7df5b49669d5b705ce163b0b2e187ecb9a50`.
- Read suite project paths from `module/hexalith.module-manifest.v2.json` in `eng/lifecycle-qualification/scenarios.py` instead of hardcoding `SUITES`.
- Provision an isolated Dapr `cli-1.19.1-runtime-1.19.2` home verified against `Props/dapr-toolchain-sha256.json` if absent, leaving shell profiles unchanged.

**Decisions (2026-11-27, renegotiation 2):**
- Pull `references/Hexalith.Parties` to `869bd04362f914a05a010c039227f668c8ad903f` (including the updated Platform submodule gitlink in this change) and run with its nested `references/Hexalith.Builds` `91cb7cba990ffdf82930f9bf8cb68aef41baba76` (`v6.9.1`) and Builds CLI `6.9.1`.
- Restore the latest-released CLI rule (`6.9.1` confirmed latest on NuGet) and write live evidence to `_bmad-output/implementation-artifacts/evidence/2-10/local-6-9-1-20261127/`.
- Confirm Docker quiescence before starting, execute all 9 scenarios live with isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`, verify zero residue and `foreign.unchanged=true` across all rows, and proceed through Step 4 review.

**Decisions (2026-12-01, renegotiation 3):**
- Waive the latest-only CLI rule for published `hexalith.builds.module.cli` **`6.10.0`** (the latest published `EventStore 5.6.0` CLI, carrying the `028d8863` `HXT006` fix and matching Platform `v2.11.1`'s `5.6.0` owner lock, because `6.10.1+` moved `g4-host` to `EventStore 5.7.0`/`5.8.0` ahead of a published `Parties 4.0.4+` image).
- Create local branch `qual/2-10-cli-6-10-0` in sibling `../parties` (commit `ed7cebc86fa6d316ec8484819e6930032129b4ba`, based on `v4.0.3` `11f8a6cba608ef79a5c8fe96c789c3fe6ab66b05`, no push) pinning CLI `6.10.0`, nested `references/Hexalith.Platform` `v2.11.1` (`5b2102ec4cb11b008ab904cb26c8deb550f5c62c`, coherent `EventStore 5.6.0` + `Tenants 8.1.1` + `Memories 4.1.4` + `Parties 4.0.2` cohort), nested `references/Hexalith.Builds` `v6.10.0` (`aebabdadadffa108801992253c7910f37437b115`, exact Builds pin of `v2.11.1`), and the `Directory.Packages.props:23-26` package-mode guard (`and '$(HexalithSourceMappingMode)' != 'package'`), leaving Platform's `references/Hexalith.Parties` gitlink unchanged.
- Write live evidence to `_bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-20261201/`, execute all 9 scenarios live from a scratch worktree of `../parties` at `ed7cebc8` with isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`, verify zero residue and `foreign.unchanged=true` across all rows, and proceed through Step 4 review.

## I/O & Edge-Case Matrix

| Scenario | Drive | Expected |
|---|---|---|
| success | owner `pass` | `passed`; resources removed; no leftovers |
| failure | owner `fail` | `failed`, exit 4; `failure-retained` until `down`, then clean |
| startup timeout + partial | SIGSTOP the owned AppHost while `Starting` | HXR021 `startup-timeout` at effective 600 s, override `not-overridden`; actual duration and unready resources recorded; partial resources retained until `down` |
| cancellation | SIGINT to the owner process group during `wait` | `cancelled`, exit 130; clean, no leftovers |
| collision | second owner reuses the first owner's `--eventstore-port` | second refused with HXR031, which names the first run; first unaffected and passes |
| owner finish before attachment end | `attach --hold-seconds`, then owner `pass` | `passed` recorded at once; cleanup waits for `attach --end`; a new attach is refused with `owner-passed` |
| owner cancel before attachment end | attached suite (`--attach-to`) in `wait`, then SIGINT the owner | attached run `withdrawn` (`owner-cancelled`) before owner teardown; owner `cancelled` |
| attached failure + hold expiry | attached suite `fail`; a second attach with a short hold expires | attached `failed`, environment retained, owner untouched; expiry `withdrawn`/`hold-expired` with `expiresAt` unchanged; retry refused with HXR036 |
| failure then cancellation | attached `fail`, then SIGINT the owner | attached failure and retention unchanged; a second `--end` returns the first outcome |

A row whose expectation fails is recorded as `failed`, with its diagnostic ids. The run then continues with the remaining rows.

</frozen-after-approval>

## Code Map

- `eng/lifecycle-qualification/local.py` is the old controller, to be deleted. Before deleting it, reuse its ideas: run-id discovery from `g4-runs/*.json` (`discover`, line 466), the control-file write (line 503) and the `diagnostics/<runId>/selected-test.json` read (line 563).
- Parties `module/hexalith.module-manifest.v2.json` declares `lifecycle-package` and `attached-lifecycle-package`. Both use package mode with 300 s execution and 90 s stop limits. The empty `lifecycle.startup` object leaves the default 600 s in effect.
- Parties `tests/Hexalith.Parties.Platform.LifecycleTests/LifecycleQualificationTests.cs:18-50`:
  - Reads `HEXALITH_G4_RUN_ID` and `HEXALITH_TEST_ENVIRONMENT_PATH`.
  - Requires `~/.local/share/hexalith-builds/ci-qualification/<runId>/control.json`, with `{"runId","action":"wait|pass|fail"}`, to exist when the test starts.
  - Writes `execution-ready.json` and polls the control file. The suite bound is 240 s.
- Parties `tests/Hexalith.Parties.Platform.AttachedLifecycleTests/AttachedLifecycleQualificationTests.cs:15-50`: its control file adds `ownerRunId`, `environmentId` and `originalAttachmentRequestId`.
- 6.3.0 scrubs `XDG_DATA_HOME` from children, so do not relocate state.
- Package preparation: `hexalith-module prepare-build --manifest module/hexalith.module-manifest.v2.json --mode package --workspace <W> --output json`. Then run `dotnet build <suite csproj> -c Release -p:UseHexalithProjectReferences=false -p:UseNuGetDeps=true` with the prepared imports.
- Builds CLI 6.4.4 `ModuleCommandApplication.cs` defines the commands:
  - `test --attach-to/--hold-seconds/--attachment-request-id/--eventstore-port`
  - `attach --owner-run-id --composition-identity <sha256 of manifest bytes> --hold-seconds` and `attach --end --attached-run-id --outcome`
  - `down --run-id` and `list --output json`
  - Exit codes: 3 topology, 4 test, 130 cancelled.
  - Only SIGINT is cooperative (`ToolCommandHost.cs:20-53`).
- `~/.local/share/hexalith-builds/g4-runs/diagnostics/<runId>/test-result.json` holds:
  - `terminal.{outcome,cause,recordedAt,diagnosticIds}`
  - `bindings.deadlines.startup.{effectiveSeconds,actualDurationSeconds,override.state}`
  - `bindings.attachments.holds[]`, `retention`, `cleanup.{disposition,leftoverResourceIds}` and `bindings.tool.{version,contentIdentity}`
  - It does not record the source revision; the driver captures it.
- Story 2.8 supplies hosted lifecycle evidence under the original Parties revision `926c1c3f` and Builds 4.44.13. Its lifecycle, startup-cancellation and execution-cancellation runs, respectively, are [42521615234](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42521615234), [42526256372](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42526256372) and [42528046681](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42528046681).
- Earlier 2.10 history lives in this file's git history (`ed8e1048ddf83012a70e6fc7254e7dfe9c981025`) and in `../../../../implementation-artifacts/evidence/2-10/`, which stays as committed.

## Tasks & Acceptance

**Execution:**
- [x] `eng/lifecycle-qualification/scenarios.py`: add a stdlib driver (about 300 lines) that runs all scenarios or a named subset and writes the summary. It must be repeatable for Epic 3's reruns.
- [x] `eng/lifecycle-qualification/test_scenarios.py`: unit-test the pure summary extraction and the row verdicts against sample `test-result.json` documents.
- [x] `eng/lifecycle-qualification/{local,test_local,prepare,test_prepare}.py`: delete them.
- [x] `eng/lifecycle-qualification/README.md`: rewrite it to cover the prerequisites and the run command.
- [x] `eng/lifecycle-qualification/scenarios.py` and `eng/lifecycle-qualification/test_scenarios.py`: resolve `lifecycle-package` and `attached-lifecycle-package` suite project paths from `module/hexalith.module-manifest.v2.json` (handling Parties `ca637a01`'s renamed `Hexalith.Parties.Platform.AttachedLifecycleQualification.Tests.csproj`) and cover manifest-driven suite resolution in unit tests.
- [x] `_bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-20261201/`: confirm Docker quiescence on this host, run all nine rows live on local sibling Parties branch `qual/2-10-cli-6-10-0` (`ed7cebc86fa6d316ec8484819e6930032129b4ba`, from `v4.0.3` `11f8a6cb`) with published Builds CLI `6.10.0` (latest-only rule waived by owner), nested Platform `v2.11.1` (`5b2102ec4cb11b008ab904cb26c8deb550f5c62c`), and nested Builds catalog `aebabdadadffa108801992253c7910f37437b115` (`v6.10.0`) using isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`, verify zero residue and `foreign.unchanged=true` across all rows, clean up the scratch worktree/work dir, and write `summary.json` and `README.md`.

**Acceptance Criteria:**
- **Given** the summary, **when** inspected, **then** each row holds:
  - the source revision, run and environment ids, tool version and content identity;
  - the first outcome and cause, the effective deadline, the actual startup duration and the override state;
  - the diagnostic ids, retention and cleanup disposition, and leftovers;
  - an unchanged foreign-resource check.
- **Given** any driver exit, **when** it finishes, **then** `list` shows no issued run and no new container remains.
- **Given** the summary README, **when** read, **then** it links the 2.8 runs and states that the CI part and the accepted-tool record wait for 2.14 and CiCd story 21.

**Remaining CI and tool qualification**

- [ ] After Story 2.14 and CiCd story 21, record one success and one failure in normal Parties CI through the shared CiCd workflow. In each run, verify that the always-run cleanup step stops the job's owned runs and reports leftovers. Remaining owned resources mean cleanup is incomplete.
- [ ] Once the local reference scenarios and the required CI evidence pass, record Platform tool acceptance and pin the released version in Platform and Parties under Story 2.14's version compatibility rule.

The original Story 2.8 runs supply both hosted cancellation cases. Each new candidate merge or release decision requires a fresh qualifying run under the [candidate evidence and attachment policy v1](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

### Review Findings

- [x] [Review][Patch] Record `listedAtExit` (bool), `cleanupAtExit`, and `leftoversAtExit` in `summarize()` and verify them on non-retained scenarios with backward-compatible key-absence handling (`blind-hunter`) [`eng/lifecycle-qualification/scenarios.py:195-201, 224-281, 1001-1016`]
- [x] [Review][Patch] Isolate `Driver.tool()` in its own session (`start_new_session=True`) and unblock only `_SIGNALS` so terminal `SIGINT`/`SIGHUP` cannot kill `down` mid-cleanup (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:37-39, 457-461`]
- [x] [Review][Patch] Guard `isinstance(state, dict)` in `Driver.bind_reported_owner()` so non-dict state JSON cannot raise `AttributeError` inside `_release()` before the `down` loop (`blind-hunter+edge-case-hunter+verification-gap`) [`eng/lifecycle-qualification/scenarios.py:522-527`]
- [x] [Review][Patch] Guard `Driver.sigint()` against already-exited processes (`poll() is not None`) and `ProcessLookupError` to prevent signaling a reaped/recycled PID (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:694-695`]
- [x] [Review][Patch] Update `eng/lifecycle-qualification/README.md` to reflect the frozen 2026-12-01 Story 2.10 waiver (`6.10.0` on local `../parties` branch `qual/2-10-cli-6-10-0`) instead of requiring latest-released CLI and Platform gitlink (`acceptance-auditor`) [`eng/lifecycle-qualification/README.md:8-10, 32-42`]
- [x] [Review][Patch] Enforce AC 1 fields in `verdict()`: `sourceRevision`, `startup.effectiveSeconds == 600` and numeric `actualDurationSeconds >= 0` across all issued runs, shared `environmentId` on `attached`/`expiring` runs, and `firstOutcomeStable` on all issued runs (`acceptance-auditor+blind-hunter`) [`eng/lifecycle-qualification/scenarios.py:204-208, 316-338`]
- [x] [Review][Patch] Handle `KeyboardInterrupt` in `main()` so interrupted campaigns write `summary.json`/`README.md`, report residue/errors, return 130, and keep `_SIGNALS` masked through `residue()` and `CONTROLS` cleanup (`blind-hunter`) [`eng/lifecycle-qualification/scenarios.py:1040-1088`]
- [x] [Review][Patch] Register hold-only, refusal-bypass, and pre-admission attached run IDs in `self.ids` so leaked holds are detected by `residue()` and cleaned from `CONTROLS` (`blind-hunter`) [`eng/lifecycle-qualification/scenarios.py:595-605, 763-795, 856-881, 915-918`]
- [x] [Review][Patch] Include `firstAttempt['runs']` in `main()`'s `issued_runs` identity validation and emit `flaky` in the progress stdout line (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:1052-1075`]
- [x] [Review][Patch] Surface non-zero cleanup residue in `render()`, render `None` leftovers for `not-run` rows, and format non-single `contentIdentity` cleanly (`blind-hunter`) [`eng/lifecycle-qualification/scenarios.py:341-364, 1078`]
- [x] [Review][Patch] Compare `toolVersion` case-insensitively in `verdict()` and `main()` to match `Driver.preflight()`'s prerelease normalization (`edge-case-hunter+verification-gap`) [`eng/lifecycle-qualification/scenarios.py:324-325, 403, 422, 1074`]
- [x] [Review][Patch] Fix 2-column tab parsing in `Driver.foreign()` so `State` is not swapped into `run_label` (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:644-647`]
- [x] [Review][Patch] Guard `isinstance(..., dict)` on `state.get('executionContext')` in `Driver.discover()` so malformed state files cannot crash `_release()` (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:538-541`]
- [x] [Review][Patch] Guard `isinstance(state, dict)` in `Driver.pause()` polling to avoid `AttributeError` on non-dict state JSON (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:699-702`]
- [x] [Review][Patch] Validate `attachments.json` list/dict structure and non-empty `environmentId`/`originalAttachmentRequestId` in `Driver.attachments()` / `Driver.attached()` (`blind-hunter+edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:589-605`]
- [x] [Review][Patch] Validate `attachedRunIds` and `failureRunIds` are `None` or `list` in `Driver.listing()` so malformed inventory raises `InventoryFailure` instead of uncaught `TypeError` (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:629-633, 649-653, 994`]
- [x] [Review][Patch] Guard `rule_ids()` and `reasons()` against non-dict `outcome`, non-list `diagnostics`, and non-string/unhashable `ruleId`/`field` values (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:115-122`]
- [x] [Review][Patch] Fix broken pre-`SIGKILL` discovery-and-bind test in `test_scenarios.py` so `fake_discover` returns a state dict before `SIGKILL` with empty stdout (`blind-hunter+verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:633-690`]
- [x] [Review][Patch] Fix broken `failure_then_cancellation` test to exercise nonzero `second_code` with a valid matching attachment and assert `attachmentUnchanged` (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:1064-1077`]
- [x] [Review][Patch] Assert `Driver.owner_finish_hold()` emits `refusalExitCode` and fails `_refused_owner_passed()` on exit-0 bypass (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:1079-1094`]
- [x] [Review][Patch] Add valid ISO-8601 before/equal/after timestamp tests for `utc()` and `Driver.owner_cancel_attached()` `withdrawnBeforeTeardown` (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:1029-1041`]
- [x] [Review][Patch] Add unmocked unit tests for `Driver.release()` signal masking and `Driver.tool()` `subprocess.run` invocation (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:633-729`]
- [x] [Review][Patch] Add `Driver.discover()` unit tests for `appHostProcessId` process-group fallback and multi-match ambiguity refusal (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:458-476`]
- [x] [Review][Patch] Add unit tests for `Driver.attached()` post-admission binding (`owner=False`), `Driver.collision()`, and `Driver.listing(run_id=...)` (`verification-gap`) [`eng/lifecycle-qualification/test_scenarios.py:426-438, 832-843`]
- [x] [Review][Patch] Guard `round(actual, 1)` in `render()` against non-numeric or boolean `actualDurationSeconds` (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:351-355`]
- [x] [Review][Patch] Reject Python `bool` (`False == 0`) in `_is()`, `_clean()`, and `_startup()` numeric checks (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:187-208`]
- [x] [Review][Patch] Avoid trailing `os.pathsep` in `Driver.__init__` when `PATH` is unset or empty (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:374`]
- [x] [Review][Patch] Handle a pre-existing file or symlink at `work / 'prepared'` in `main()` instead of calling `shutil.rmtree` unconditionally (`edge-case-hunter`) [`eng/lifecycle-qualification/scenarios.py:1037-1038`]

**Rejected:**
- `blind-hunter` (`eng/lifecycle-qualification/scenarios.py:218-221, 902-927`) — `low`: waiting on `ready(expiring)` inside a 45 s hold adds timing fragility beyond the spec matrix (already rejected as `BH-7`), and `facts['hold'] is None` is unreachable because `attached_failure_expiry()` always stores a dict.
- `blind-hunter` (`eng/lifecycle-qualification/scenarios.py:960-965, 980-988`) — `low`: `observe()` calling `close()` after `release()` is redundant only on already-failed error rows (`verdict()` short-circuits on `error` and `down` is idempotent; already rejected as `BH-10`/`BH2-3`).
- `blind-hunter` (`eng/lifecycle-qualification/scenarios.py:767-788`) — `low`: calling `os.killpg` on already-reaped leader PIDs risks signaling a recycled PGID, and sequential `proc.wait(180)` only matters when multiple processes hang simultaneously during teardown.
- `blind-hunter` (`eng/lifecycle-qualification/scenarios.py:383-455, 1027-1085`) — `low`: `--skip-prepare` is a local debugging flag (`BH2-12`), Dapr/Aspire probing belongs to the CLI, and extra preflight/evidence-overwrite guards add complexity beyond spec.
- `blind-hunter` (`eng/lifecycle-qualification/scenarios.py:195-215`, `test_scenarios.py:505-514`) — `low`: key-absence carve-outs for `downExitCode`/`refusalExitCode` intentionally preserve compatibility with committed `local-6-10-0-20261201/summary.json`; regression risk is covered by the `owner_finish_hold` `refusalExitCode` test patch.

## Implementation Notes

**Group A driver review fixes:** Added signal-safe cleanup and interruption evidence, tracked issued attachments, hardened inventory and verdict checks, and documented the approved Builds 6.10.0 waiver. The 63 resource-free tests passed, including revalidation of all nine committed live rows against the stricter verdicts and real process-signal checks. A disposable command probe verified that the documented worktree stays available until the driver finishes signal handling. The live evidence is unchanged and was not rerun. Normal Parties CI qualification and tool acceptance remain open.

**2026-12-01 (renegotiation 3): all 9/9 lifecycle scenarios passed live on Parties `ed7cebc8` / Platform `v2.11.1` / Builds CLI `6.10.0` with zero retries, zero residue, and `foreign.unchanged=true`.**

- **Evidence:** `_bmad-output/implementation-artifacts/evidence/2-10/local-6-10-0-20261201/summary.json` and `README.md`.
- **Verified inputs & package prep:** Local sibling `../parties` branch `qual/2-10-cli-6-10-0` (`ed7cebc86fa6d316ec8484819e6930032129b4ba`, based on `v4.0.3` `11f8a6cb`, no push), nested Platform `v2.11.1` (`5b2102ec4cb11b008ab904cb26c8deb550f5c62c`), nested Builds catalog `v6.10.0` (`aebabdadadffa108801992253c7910f37437b115`), restored CLI `6.10.0+aebabdadadffa108801992253c7910f37437b115` (`toolContentIdentity: sha256:635bbd66d84505dbe673ca532d771c79446fd72751963a77002a442da3f1fd4d`, latest-only rule waived by owner because `6.10.1+` moved `g4-host` to EventStore `5.7.0`/`5.8.0` ahead of a published `Parties 4.0.4+` image), isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`, `CI` and `GITHUB_ACTIONS` unset, `mappingHash: b7e8f0fc673b69dfc6e54f6e4dd37dafb11f7d7788590d4135940fcc208a6cfc`. Platform's `references/Hexalith.Parties` gitlink remained unchanged.
- **Live 9/9 results (all first-attempt passes, `flaky: []`, `foreign.unchanged: true`, `containers: 14`, `listEntries: 37`, 0 leftovers):**
  - `success` (`7e282ae1...`): `passed` (`tests-completed`), 64.9 s startup, `not-retained -> complete`.
  - `failure` (`4d3508ba...`): exit 4, `failed` (`test-failure`), 62.1 s startup, `failure-retained -> complete`.
  - `startup-timeout` (`be737fbf...`): `HXR021`, `failed` (`startup-timeout`), effective 600 s, actual 600.5 s, `not-overridden`, `failure-retained -> complete`.
  - `cancellation` (`1896e545...`): exit 130, `cancelled` (`run-cancelled`), 60.7 s startup, `not-retained -> complete`.
  - `collision` (`f15c07fc...`): peer refused with `HXR031` naming first run, first unaffected and `passed`, 62.7 s startup, `not-retained -> complete`.
  - `owner-finish-hold` (`c72af132...`): `passed` (`tests-completed`) while held, cleanup waited for `attach --end`, new attach refused (`HXR035`/`owner-passed`), 63.4 s startup, `not-retained -> complete`.
  - `owner-cancel-attached` (`db26da68...`): attached suite `withdrawn` (`owner-cancelled`) before owner teardown, owner `cancelled` (`run-cancelled`), 61.0 s startup, `not-retained -> complete`.
  - `attached-failure-expiry` (`ce94536d...`, attached `cd8f378e...`, expiring `c3f74592...`): attached `failed` (`test-failure`), environment retained, owner untouched and `passed`, second hold expired (`withdrawn`/`hold-expired`) with `expiresAt` unchanged, retry refused (`HXR036`), 65.4 s startup, `failure-retained -> complete`.
  - `failure-then-cancellation` (`6401b147...`, attached `770a794f...`): attached `failed` (`test-failure`), retention unchanged, second `--end` returned first outcome, owner `cancelled` (`run-cancelled`), 61.4 s startup, `failure-retained -> complete`.
- **Verification & cleanup:** `scenarios.py` exited `0` (`9/9 passed`); `dotnet tool run hexalith-module list --output json` confirmed zero overlap across all 14 issued run IDs; `residue: {"listedIssuedRuns": [], "issuedContainers": 0}`; zero `hexalith.g4.run` Docker containers remaining; `summary.json` and `README.md` verified free of home/tmp paths and credentials; `python3 -B -m unittest discover -s eng/lifecycle-qualification -v` passed `24/24`; scratch worktree and work directory removed.
- **Note on earlier attempts during this session:** Earlier `6.10.0` runs before host Docker settled hit unrelated host Docker mutations (`foreign.unchanged=false`) and two transient `HXR027` (`stage=owner-preparation`) retries (`1830d69a...`, `19aa93e1...`); once Docker was quiescent, both the 3-row attached-suite verification and the full 9/9 evidence campaign passed on the first attempt with zero retries. Earlier diagnostic probes also established: (a) `6.12.3`/`6.12.4` on Platform `v2.16.0` (`EventStore 5.8.0`) hits `HXR021` (`RouteCatalogUnavailableException`) against the published `Parties 4.0.3` image (`EventStore 5.6.0`), and (b) `6.12.4` (`g4-host` `EventStore 5.8.0`) hits `HXP020` against Platform `v2.11.1`'s `EventStore 5.6.0` owner lock.

**2026-11-27: Builds `main` contains the source fix for `HXT006`.**

- Builds commit `028d886371c830b77bffd9bac379051492187a25` issues attached-suite tokens with the enrolled `g4-native-tests` subject and an attachment-specific `jti`. The JWT expiry is bounded by the attachment hold and the execution deadline. Tenants uses its existing membership check.
- The Builds access termination report and README now describe the shared subject, attachment-specific token ID, and credential scope. A disposable build of the Builds candidate with those changes passed all 67 `AttachedSuiteExecutionTests` and `CompositionRedactionTests` cases.
- Builds CLI `6.9.1` predates the fix. The live campaign still requires a published CLI that contains the fix, compatible pins in the reference composition, and a quiescent Docker host.

**2026-11-27: the driver now stops the campaign when an attached suite exits unsuccessfully before readiness.**

- The first failed row keeps the available diagnostics, runs cleanup, and marks the remaining rows `not-run`. Readiness timeouts while the process is still running and controlled failures after readiness retain their existing handling.
- All 24 driver unit tests passed. The pinned Platform, Builds, and Parties revisions still contain the `HXT006` authorization mismatch described below. Live qualification and Step 4 review remain pending until an approved tuple resolves the mismatch and Docker can stay quiescent throughout the run.

**2026-11-27 (renegotiation 2): rows 1–6 functionally verified on Parties `869bd043` / Platform `v2.9.0` / Builds `6.9.1`; rows 7–9 blocked by attached-subject Tenants authorization defect (`HXT006`).**

- **Verified inputs & package prep:** Confirmed `hexalith.builds.module.cli` `6.9.1` is the latest published version on NuGet. Restored CLI reported `6.9.1+91cb7cba990ffdf82930f9bf8cb68aef41baba76` (`toolContentIdentity: sha256:69782f5e263a37ccf845654b7442eaac9f00fe2ae9b15a432467f7b0ac4e1b4d`) against Parties `869bd04362f914a05a010c039227f668c8ad903f` and nested Builds `91cb7cba990ffdf82930f9bf8cb68aef41baba76` using isolated Dapr home `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2`. `prepare-build --mode package` (`mappingHash: cbc1751a10cbb20021f794f69ffd8e86426e7fae81bf038d08f7dd722ff3747e`) and Release builds of both suites (`Hexalith.EventStore.Testing` `5.6.0`) passed.
- **Driver fix (`startup-timeout`):** Live `startup-timeout` runs (`fd172733...`, `24c1038f...`) exposed a driver bug: `startup_timeout()` read only AppHost-written `diagnostics/<runId>/startup-failure.json`, which a `SIGSTOP`ped AppHost cannot write, missing runner-CLI-written `diagnostics/<runId>/summary.json` (`hexalith.g4-startup-report.v1`, which recorded `ruleId: HXR021` and all 22 unready `resources`). Updated `eng/lifecycle-qualification/scenarios.py` with `startup_failure_facts(failure, report)` to fall back to `summary.json` (projecting bounded resource names) and added unit tests in `eng/lifecycle-qualification/test_scenarios.py` (`22/22` passing).
- **Live results for rows 1–6 (all functional runner behaviors verified):**
  - `success` (`e54ea33e...`): passed (`passed` / `tests-completed`, 67.3 s startup, `not-retained -> complete`, 0 leftovers, `foreign.unchanged: true`).
  - `failure` (`8609d26f...`): passed (exit 4, `failed` / `test-failure`, `failure-retained` with 13 containers -> `down` -> `released -> complete`, 0 leftovers, `foreign.unchanged: true`).
  - `startup-timeout` (`fd172733...`, `24c1038f...`): all runner checks passed (`HXR021`, `startup-timeout`, effective 600 s, actual 600.1 s / 600.5 s, `not-overridden`, 4 partial containers retained until `down`, `firstOutcomeStable: true`, `released -> complete`, 0 leftovers, `foreign.unchanged: true`); failed only the pre-fix `unready-recorded` check before the `startup_failure_facts` fix.
  - `cancellation` (`8f40c7b2...`, `e6252d80...`): all functional checks passed on both attempts (exit 130, `cancelled` / `run-cancelled`, 0 containers at exit, `not-retained -> complete`, 0 leftovers); failed only `foreign-unchanged` due to concurrent host Docker activity.
  - `collision` (`7075c620...`/`8bfae2b1...`, `32c2533b...`/`1add935e...`): all functional checks passed on both attempts (peer refused with `HXR031` naming first run, first unaffected and passed, 0 leftovers); failed only `foreign-unchanged` due to concurrent host Docker activity.
  - `owner-finish-hold` (`05361fbf...`, `e214c32f...` in follow-up probe): all 8 functional checks passed (`holdAdmitted`, `passedWhileHeld`, `cleanupPending`, `refusal: ["HXR035", "owner-passed"]`, `holdEnded`, exit 0, `passed`, `complete`, 0 leftovers); failed only `foreign-unchanged` due to concurrent host Docker activity (the earlier campaign attempt `847b4084...` timed out at 600 s on `memories-access-telemetry-clock` under host load ~63).
- **Product defect blocking rows 7–9 (`owner-cancel-attached`, `attached-failure-expiry`, `failure-then-cancellation`):**
  - All 6 attached-suite runs (`72cfbebb...`, `305ab478...`, `f9baef36...`, `cd1e2926...`, `ae836ceb...`, `239c9a53...`) failed reproducibly in 3.1–6.9 s with exit 4 (`HXT006`, `test-failure`) before publishing `execution-ready.json`.
  - Root cause:
    1. `src/Hexalith.Platform.Composition/PlatformNativeTestPreparation.cs:168` enrolls only `"g4-native-tests"` as `TenantRole.TenantReader` on the synthetic tenant (`g4t-<ownerRunId>`).
    2. Builds `6.9.1` (`references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/NativeTestExecutor.cs:480`) mints attached-suite bearer tokens with narrowed non-admin subject `"g4-attached-tests:" + attached.RunId`.
    3. Tenants `GetTenantQueryHandler` (`references/Hexalith.Tenants/src/Hexalith.Tenants/Queries/Handlers/GetTenantQueryHandler.cs:56`, `TenantQueryHandlerBase.cs:561-567`) authorizes `GET /api/tenants/{tenant}` strictly by tenant membership (`model.Members`) or global-admin membership, refusing `"g4-attached-tests:<attachedRunId>"` with `403 Forbidden`.
    4. Parties `AttachedLifecycleQualificationTests.ReadServicesAsync` (`references/Hexalith.Parties/tests/Hexalith.Parties.Platform.AttachedLifecycleTests/AttachedLifecycleQualificationTests.cs:25-27,53-59`) calls `GET /api/tenants/{tenant}` and `EnsureSuccessStatusCode()` before publishing `execution-ready.json`.
  - Per spec constraints, no Builds, Parties, Tenants, or Platform Composition source was modified.
- **Cleanup & host-isolation note:** Every issued run cleaned up completely (`listedIssuedRuns: []`, `issuedContainers: 0`, zero `hexalith.g4.run` Docker containers remaining). The scratch worktree, temporary work/probe directories, and partial evidence directory were removed; no partial evidence was committed. Although Docker was quiescent at campaign start, concurrent unrelated suites (FrontComposer Playwright, Memories/Tenants Testcontainers, CiCd) started mid-run, mutating host containers (`foreign.unchanged: false`) and driving host load to ~63. A clean 9/9 live run requires resolving the attached-subject / Tenants-authorization product defect and running with host Docker quiescence.

**2026-11-27: manifest-driven suite resolution and package prep passed on Parties `ca637a01` / CLI `6.5.1`; live startup blocked by `parties` `3.1.1` route-catalog disagreement (`HXR021`).**

- **Driver & tests:** `eng/lifecycle-qualification/scenarios.py` now resolves `lifecycle-package` and `attached-lifecycle-package` project paths from `module/hexalith.module-manifest.v2.json` (`manifest_suites`), replacing hardcoded `SUITES`. `eng/lifecycle-qualification/test_scenarios.py` adds 3 unit tests covering renamed/legacy manifests, invalid/unsafe entries, and `Driver.prepare()` invocation (`21/21` passing).
- **Local Dapr prerequisite:** Provisioned `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.2` (`dapr` 1.19.1, `daprd`/`placement`/`scheduler` 1.19.2) with all four archive SHA-256 digests verified against `055d7df5:Props/dapr-toolchain-sha256.json`; shell profiles unchanged.
- **Package preparation & admission:** Restored CLI reported `6.5.1+055d7df5b49669d5b705ce163b0b2e187ecb9a50` (`toolContentIdentity: sha256:f64afd15624a32942c1b4757245b598dfc44992334e946d6abc66a3255ad9f10`). `prepare-build --mode package` (`mappingHash: 91ea4254...`) and Release builds of both `Hexalith.Parties.Platform.LifecycleTests.csproj` and `Hexalith.Parties.Platform.AttachedLifecycleQualification.Tests.csproj` passed. Owner admission succeeded without `HXP020`.
- **Product defect in startup (`HXR021`):** Row 1 (`success`, run `5f22692a00b8d328c4fc17cd6aa462ca`) exited with code 3 (`HXR021`, `startup-timeout`, `effectiveSeconds: 600`, `actualDurationSeconds: 600.37`, `not-overridden`) and stopped the remaining 8 rows as `not-run`. A focused diagnostic probe (`2dcc644c63fc55fd90692e913d71f7dd`) captured the `parties` container logs and reproduced the exact root cause:
  - Builds `055d7df5` (`v6.5.1`) pins `HexalithPartiesVersion = 3.1.1`, selecting `registry.hexalith.com/parties@sha256:205e374548d3cac33457551f9c6f7b5f213db804ca58ae185332522833fe83c8` (built on `.NET 10.0.403`).
  - Platform `v2.2.5` (`0aacf132`) / CLI `6.5.1` (`.NET 11.0.100`) proposes a `.NET 11` route catalog generation. Four seconds after container start, `DevelopmentRouteCatalogBootstrapWorker` throws `Hexalith.EventStore.ServiceDefaults.Routing.RouteCatalogUnavailableException: The installed owner operation schemas or eligibility differ from the proposed generation.` and stops the `parties` host (`BackgroundServiceExceptionBehavior=StopHost`, exit 0); readiness also reports `route-catalog` `Reason=catalog-disagreement`. Twenty-one seconds later the sibling containers are terminated (`exit=137`) and startup times out at 600 s.
  - Builds `v6.8.5` and `v6.9.0` advance `HexalithPartiesVersion` to `4.0.1` (alongside EventStore `5.6.0`, Memories `4.1.2`, Tenants `8.1.0`), which requires an updated Platform release + owner lock adopted by Parties before a passing live rerun.
- **Cleanup & host-isolation note:** Both runs (`5f22692a...` and `2dcc644c...`) cleaned up completely with zero issued containers and zero listed runs; the scratch worktree and temporary work directories were removed, and no `0/9` evidence directory was committed. Concurrent unrelated suites (`Hexalith.Memories.IntegrationTests`, `Hexalith.Tenants.IntegrationTests`) were mutating non-owned Docker containers on this host during `5f22692a` (`foreign.unchanged: false`); the future live rerun also requires Docker quiescence.

**The latest-release requirement blocked the campaign on 2026-11-22.**

- Builds CLI 6.6.1 is published and available through NuGet. The approved Parties revision `d8d599e611c6a2999780907369ba70febfd266c2` pins CLI 6.4.4 and catalog `dc225a6969473c21c3dad6bda8f1a18ad0aaae0d`. The catalog fix first shipped in Builds 6.5.0. [Builds 6.6.1 release](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.6.1), [Builds 6.5.0 release](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.5.0)
- The current Platform gitlink, Parties `3480c5025873bec368ed6ebd74337166e249b706`, fixes attached-suite catalog selection by moving the suite to a new project name. It still pins CLI 6.4.4. A new approved Parties revision that pins the latest released CLI is required for the live campaign. No live row ran and no live evidence was written.
- The driver now fails the affected checks when Docker or runner inventory cannot be verified, including after final cleanup. The 18 resource-free tests passed, including sample verdicts for all nine rows. Live qualification remains open.

**2026-11-21: latest released CLI 6.4.4 stopped in package preparation.**

- The restored executable reported `6.4.4+fe68718b6c074a6b500a7191e3554a1d39e17688`. `prepare-build --mode package` and the owner suite build passed. The attached suite failed with nine `CS1061` errors for `OwnerRunId`, `EnvironmentId`, `OriginalAttachmentRequestId` and `AttachmentExpiresAtUtc`. Package-mode MSBuild evaluation confirmed that the catalog at Parties' Builds gitlink selects `Hexalith.EventStore.Testing` 4.2.0.
- No scenario or owner run started. The Docker inventory, runner state files and normalized `list` entries matched before and after. The scratch worktree was removed. No lifecycle summary was produced. The earlier HXP020 refusal was outside this attempt because the CLI never reached startup.
- Builds source commit `3be0f781` retires the old catalog view. Release v6.4.4 and the catalog pinned by Parties still contain it. The live rerun needs a released and adopted catalog with the fix. CI evidence and the accepted-tool record remain open.
- The driver now stops all remaining rows on a product refusal. Owner and collision-peer discovery uses the launched process's open provisioning lock, its AppHost process group or its own terminal result. Failed cleanup calls remain eligible for retry. Resource-free tests cover these changes. Live behavior remains unverified until package preparation succeeds.

**2026-11-18: driver delivered, live campaign stopped at two product defects.**

- **Driver:** `scenarios.py` (stdlib), its unit tests and the README are in place, and the 4.47.0 controller is deleted. The driver launches the restored 6.3.0 entry assembly directly, so each owner tool leads its own process group. Run ids come from new `g4-runs` states bound to the manifest hash and to the driver's own AppHost process group. It is 733 lines, more than the ~300 estimate, because each of the nine rows has its own checks.
- **Defect 1, HXP020:** the owner `lifecycle-package` run is refused at startup with "The ordinary Parties package profile requires its trusted parent plan/key handoff and unchanged source/test inputs" (exit 3, `startup-failure`, after about 158 s). This reproduced on two owner runs, `76555c8ae12daa014a8d0bcd10ceec7a` and `460954eea8dba5b234d860a11f2b7116`. Both cleaned up completely with no leftovers, and foreign containers and `list` entries were unchanged. Story 2.14 owns this allowlist; nothing was patched.
- **Defect 2, attached suite does not compile in package mode:** Builds 6.3.0 `Props/Directory.Packages.props` lists `Hexalith.Parties.Platform.AttachedLifecycleTests` among the "measured retained SDK4.2 consumers" (`HexalithPartiesSdk42CatalogView`), so it resolves `Hexalith.EventStore.Testing` 4.2.0. Parties `AttachedLifecycleQualificationTests.cs` (since `e35b8c1e`) uses `TestEnvironmentDescriptor.OwnerRunId`, `EnvironmentId`, `OriginalAttachmentRequestId` and `AttachmentExpiresAtUtc`, which first ship in 5.0.0, so the build fails with CS1061 (9 errors). This blocks the three attached-suite rows. Builds `main` (`eae4531a`) still lists the project. The fix belongs to the Builds catalog or Parties and needs a release under 2.14's version rule.
- **Local prerequisites found:**
  - 6.3.0 selects Dapr CLI and runtime 1.19.1. The shell's `HEXALITH_DAPR_HOME` (1.18.2 and 1.18.7) is refused with HXR012. An isolated home was created at `~/.hexalith/dapr/cli-1.19.1-runtime-1.19.1` from the archives pinned in `Props/dapr-toolchain-sha256.json`; shell profiles are unchanged.
  - The tool's workspace resolver initializes the worktree's nested `references/Hexalith.Platform` itself, from GitHub, during `prepare-build` and `test`.
- **Rerun** after 2.14 and a catalog fix: follow `eng/lifecycle-qualification/README.md` with the latest released CLI and write the summary to the evidence directory named in the execution task.
- **Parked (2026-11-18, user decision):**
  - Verified: the current Parties declaration `dfb03b6e…` is absent from `IsOrdinaryDeclaration` (`src/Hexalith.Platform.Composition/PlatformPartiesPackageCatalogQualification.cs:21`). That method admits only `40cee6ce…` and `d9c193b0…`, and Story 2.14 removes it.
  - The attached-suite catalog defect is in `../../../deferred-work.md`.
  - The work is committed locally without a push. Step 04 review is deferred to the live rerun, after 2.14 and a Builds release carrying the catalog fix. The status stays `in-progress`.

## Spec Change Log

- 2026-11-21: The owner directed the campaign to use only the latest released CLI. The inputs and evidence path now identify the 6.4.4 campaign. The earlier 6.3.0 defects remain historical observations.
- 2026-11-27: Owner renegotiated `<frozen-after-approval>` to run live on current Parties `ca637a01829c57d9163fb686a56bc82b094a10d9` with its signed pinned Builds CLI `6.5.1` and catalog `055d7df5b49669d5b705ce163b0b2e187ecb9a50` (relaxing latest-only because `6.8.5`+ trips HXP020 against Platform v2.2.5's owner lock). Added manifest-driven suite discovery in `scenarios.py`, isolated Dapr `cli-1.19.1-runtime-1.19.2` home provisioning, and evidence output path `evidence/2-10/local-6-5-1-20261127/`.
- 2026-11-27 (renegotiation 2): After Platform `v2.9.0` (`a670a4c5`) and Parties `869bd04362f914a05a010c039227f668c8ad903f` adopted Builds `v6.9.1`, the owner renegotiated `<frozen-after-approval>` to pull `references/Hexalith.Parties` to `869bd04362f914a05a010c039227f668c8ad903f` (including the updated Platform gitlink), restore the latest-released CLI rule (`6.9.1` with nested Builds catalog `91cb7cba990ffdf82930f9bf8cb68aef41baba76`), confirm Docker quiescence, run all nine rows live with isolated Dapr home `cli-1.19.1-runtime-1.19.2`, verify zero residue and `foreign.unchanged=true`, and write evidence to `evidence/2-10/local-6-9-1-20261127/`.
- 2026-12-01 (renegotiation 3): After Builds CLI `6.9.1` hit `HXT006` on rows 7–9, after `edef0bc0` on Platform `v2.16.0` / Builds `v6.12.1` (`EventStore 5.8.0`) hit `HXR021` (`RouteCatalogUnavailableException` because the published `Parties 4.0.3` image was built on `EventStore 5.6.0`), and after `451982e2` with CLI `6.12.4` hit `HXP020` against Platform `v2.11.1`'s `EventStore 5.6.0` owner lock (`g4-host` bundles `5.8.0`), the owner waived the latest-only CLI rule for `6.10.0` (the latest published `EventStore 5.6.0` CLI, carrying the `028d8863` `HXT006` fix) and authorized running on local sibling `../parties` branch `qual/2-10-cli-6-10-0` (`ed7cebc86fa6d316ec8484819e6930032129b4ba`, based on `v4.0.3` `11f8a6cb`, no push) with CLI `6.10.0`, nested Platform `v2.11.1` (`5b2102ec4cb11b008ab904cb26c8deb550f5c62c`), nested Builds `v6.10.0` (`aebabdadadffa108801992253c7910f37437b115`), and the `Directory.Packages.props:23-26` package-mode guard, leaving Platform's `references/Hexalith.Parties` gitlink unchanged, and writing live evidence to `../../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/`.

## Review Triage Log

| ID | Layer | Location | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| BH-1 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:582-608` | high | patch | Verified: `_release()` calls `os.killpg` without catching `ProcessLookupError`, `proc.wait(30)` without catching `TimeoutExpired`, `read_text()` without catching `OSError`, and `down` catching only `TimeoutExpired`; any such error aborts cleanup in `finally:`. |
| BH-2 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:549-572` | medium | patch | Verified: `pause()` reads `/proc/{pid}/environ` without catching `OSError` and stores a bare PID for `SIGCONT` up to 1200 s later; using `os.pidfd_open`/`signal.pidfd_send_signal` with `OSError` handling prevents raw leaks and PID-reuse signalling. |
| BH-3 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:195-237, 612-695` | medium | patch | Verified: `success`, `collision`, `owner-finish-hold`, and `owner-cancel-attached` call `close()` without checking `containersAtExit == 0` in `CHECKS`, allowing `down` to mask exit-time container leaks. |
| BH-4 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:463-473` | medium | patch | Verified: `Driver.attached()` calls `self.poll()` instead of `self.starting()`, so pre-admission attached CLI refusals raise plain `Failure` instead of `Refused`, retrying and continuing rather than stopping the campaign. |
| BH-5 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:435-451, 549-558` | medium | patch | Verified: `Driver.pause()` passes its check to `self.starting()`, which catches `Failure('startup window missed')` and `InventoryFailure`, blocks 150 s in `proc.wait(150)`, and overwrites or misclassifies the error. |
| BH-6 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:195-237, 661-738` | medium | patch | Verified: `CHECKS` omits owner/attached/expiring/peer exit-code, outcome, retention-at-exit, and peer-clean assertions across rows, discards `attach` refusal exit codes, and uses exact list equality for `refusal`. |
| BH-7 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:697-719` | low | reject | The frozen matrix only requires a short-hold second attach to expire (`withdrawn`/`hold-expired`); blocking on `execution-ready.json` inside a 45 s hold adds timing fragility and branching beyond spec requirements. |
| BH-8 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:785-798` | medium | patch | Verified: `final = run.get('final') or first` masks missing post-`down` `test-result.json` when `'final' in run`, `bool(first)` is truthy for all-`None` terminal dicts, and `downExitCode` is dropped (`retentionAtExit` fallback is intentional when cleanly exited runs are unlisted). |
| BH-9 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:241-250, 843-857` | medium | patch | Verified: `verdict()` accepts `toolVersion is None` and omits `toolContentIdentity` checks on issued runs, and `main()` exits 0 even when `identities` is empty or conflicting. |
| BH-10 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:749-777` | low | reject | `observe()` runs only on already-failed rows (`verdict` is always `failed`) and idempotently collects final diagnostics after `release()`; restructuring teardown order adds complexity for negligible benefit. |
| BH-11 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:584-601, 648-652` | low | reject | A collision peer crashing after state creation without JSON leaves no `/proc/<pid>` ownership proof; guessing ownership post-exit would violate foreign-run isolation, and concurrent polling adds complexity without closing the race. |
| BH-12 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:295-337, 378-392, 801-857` | medium | patch | Verified: `provisioning_ids()` compares kernel-resolved readlinks against unresolved `DIAGNOSTICS`, `preflight()` omits `version.lower()` and `--version` exit check / malformed tool manifest handling, `prepare()` can raise raw `KeyError`, and `main()` allows overlapping `--work`/`--evidence`/`--checkout` and duplicate `--scenario`. |
| BH-13 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:253-277, 295-314`; `../../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/` | low | reject | The spec requires recording `source.revision` and `buildsRevision` separately (both present); `source.revision` commits `references/Hexalith.Platform`, and branch/waiver provenance is recorded in the spec. Adding new schema fields would diverge from the committed live summary. |
| BH-14 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:28-29, 254, 273-275, 844-848` | low | reject | Hardcoded Story 2.10 schema/heading strings are cosmetic for Story 2.10; parameterizing them adds unrequested public CLI flags that belong to Epic 3 if needed. |
| BH-15 | blind-hunter | `eng/lifecycle-qualification/test_scenarios.py` | medium | patch | Verified: `test_scenarios.py` lacks unit tests for retry/flaky flow, `_release()` process teardown, `preflight()`, `pause()`/`resume()`, `foreign()`, `residue()`, and `starting()`. |
| VG-1 | verification-gap | `eng/lifecycle-qualification/scenarios.py:463-473` | medium | patch | Pre-verified gap: `Driver.attached` bypasses `Driver.starting` and `test_scenarios.py:334` mocks `driver.attached`, leaving pre-admission attached refusals untested and unable to stop the campaign. |
| VG-2 | verification-gap | `eng/lifecycle-qualification/scenarios.py:827-831, 265` | medium | patch | Pre-verified gap: `main()` single-retry flaky handling and `(flaky)` README rendering are never executed by `test_scenarios.py`. |
| VG-3 | verification-gap | `eng/lifecycle-qualification/scenarios.py:505-510, 779-782, 856-857` | medium | patch | Pre-verified gap: `Driver.foreign()`, `Driver.residue()`, and `main()`'s single-sided residue exit gate are bypassed by mocks in `test_scenarios.py`. |
| VG-4 | verification-gap | `eng/lifecycle-qualification/scenarios.py:582-600` | medium | patch | Pre-verified gap: `Driver._release()` process termination and post-exit `bind_reported_owner()` are never exercised in `test_scenarios.py`. |
| VG-5 | verification-gap | `eng/lifecycle-qualification/scenarios.py:589-596` | high | patch | Verified: unguarded `os.killpg` in `_release()` raises `ProcessLookupError` if a process exits after `poll()`, aborting cleanup in `finally:`. |
| VG-6 | verification-gap | `eng/lifecycle-qualification/scenarios.py:549-558, 435-451` | medium | patch | Verified: `Driver.pause()` passes its callback through `Driver.starting()`, catching `Failure('startup window missed')` and `InventoryFailure` and blocking 150 s before overwriting/misclassifying the error. |
| ECH-1 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:589-597` | high | patch | Verified: exiting process between `proc.poll() is None` and `os.killpg` raises `ProcessLookupError`, aborting `_release()`. |
| ECH-2 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:598-608` | high | patch | Verified: `run['stdout'].read_text()` or `down` raising `OSError`/`SubprocessError` aborts `_release()` before remaining owners run `down`. |
| ECH-3 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:435-451` | medium | patch | Verified: `pause()` raising `Failure('startup window missed')` or `InventoryFailure` inside `starting()` triggers a 150 s wait and wrong error/Refused classification. |
| ECH-4 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:463-473` | medium | patch | Verified: `attached()` calls `poll()` directly instead of `starting()`, failing to raise `Refused` on pre-admission nonzero exit. |
| ECH-5 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:378-393` | medium | patch | Verified: `/proc/<pid>/fd` scan does not catch `PermissionError`/`ProcessLookupError` and compares against unresolved `DIAGNOSTICS`. |
| ECH-6 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:559-572` | medium | patch | Verified: unguarded `/proc/<pid>/environ` read leaks `FileNotFoundError`, and raw `os.kill(pid, SIGCONT)` risks signalling a recycled PID. |
| ECH-7 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:669-676` | medium | patch | Verified: `owner_finish_hold` discards the refused `attach` exit code and does not verify `attachment is None`. |
| ECH-8 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:710-717` | medium | patch | Verified: `attached_failure_expiry` discards the retry `attach` exit code and compares `expiresAtUtc` without rejecting `None == None`. |
| ECH-9 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:226-232` | medium | patch | Verified: `attached-failure-expiry` `CHECKS` does not assert `retentionAtExit == 'failure-retained'` and `containersAtExit > 0` after owner exit. |
| ECH-10 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:213-217` | medium | patch | Verified: `collision` `CHECKS` does not assert `_clean('peer')` when the peer issued a run. |
| ECH-11 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:827-857` | false | reject | Disproved: `<frozen-after-approval>` explicitly allows one re-run for a non-reproducing flaky failure, and `render()` intentionally outputs `passed (flaky)` with `firstAttempt` recorded. |
| ECH-12 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:301-304` | medium | patch | Verified: malformed `.config/dotnet-tools.json` raises raw `TypeError`/`KeyError` and `version` is not lowercased for `NUGET_PACKAGES` lookup. |
| ECH-13 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:326-337` | medium | patch | Verified: malformed `prepare-build` JSON raises raw `KeyError`/`TypeError` instead of `SystemExit`. |
| ECH-14 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:653-654` | low | patch | Verified: `collision()` iterates `peer['output'].get('diagnostics')` without `isinstance(item, dict)` (unlike `rule_ids`/`reasons`); trivial 1-line direct fix. |
| ECH-15 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:469, 841-842` | medium | patch | Verified: `bind()` does not validate `[0-9a-f]{32}` on `run_id` (unlike `bind_reported_owner()`), allowing malformed `attachedRunId` into `CONTROLS / run_id` and `shutil.rmtree`. |
| ECH-16 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:144` | low | patch | Verified: `_unready_names()` accepts empty `name: ""` on dict items (unlike line 146 for string items); trivial 1-line direct fix. |
| ECH-17 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:165-166, 693` | low | patch | Verified: `owner_cancel_attached` calls `utc()` unguarded before `close(owner)`, so malformed or naive/aware mismatched timestamps raise before cleanup; trivial 3-line guard. |
| ECH-18 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:350-353` | medium | patch | Verified: `launch()` does not block `SIGINT`/`SIGTERM`/`SIGHUP` across `Popen` and `self.procs.append(proc)`, risking an untracked child process group if a signal arrives in that window. |
| ECH-19 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:372-376` | low | patch | Verified: `group(pid)` does not validate positive `int` or catch `OSError`/`PermissionError`; trivial 2-line direct fix. |
| ECH-20 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:59-62` | low | patch | Verified: `manifest_suites()` raises `TypeError` instead of `ValueError` if `modules` or `tests` is a truthy non-list; trivial 2-line direct fix. |
| ECH-21 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:589-608` | high | patch | Verified (claim): unguarded `os.killpg`, `read_text()`, and narrow `TimeoutExpired` catch in `_release()` can abort cleanup and violate the zero-residue exit AC. |
| VG2-1 | verification-gap | `eng/lifecycle-qualification/scenarios.py:330-335` | medium | patch | Pre-verified gap: `Driver.__init__` CI/`GITHUB_*`/`RUNNER_*`/`XDG_DATA_HOME` environment scrubbing and `.dotnet/tools` PATH/MSBuild setup have no unit test in `test_scenarios.py`. |
| VG2-2 | verification-gap | `eng/lifecycle-qualification/scenarios.py:598-622` | medium | patch | Pre-verified gap: `Driver.settle()` owner/peer `bind_reported_owner` and exit-container recording and `Driver.close()` `downed`/exit-code tracking are untested in `test_scenarios.py`. |
| VG2-3 | verification-gap | `eng/lifecycle-qualification/scenarios.py:627-657` | medium | patch | Pre-verified gap: `Driver.pause()` ownership-mismatch refusal (process group / `HEXALITH_G4_RUN_ID`) and `starting()` non-starting/container predicates are untested in `test_scenarios.py`. |
| VG2-4 | verification-gap | `eng/lifecycle-qualification/scenarios.py:372-399` | medium | patch | Pre-verified gap: `Driver.prepare()` merged build environment, Release/package MSBuild flags, and nonzero `prepare-build`/`dotnet build` error exits are untested in `test_scenarios.py`. |
| VG2-5 | verification-gap | `eng/lifecycle-qualification/scenarios.py:343-370` | medium | patch | Pre-verified gap: `Driver.preflight()` happy path and dirty-checkout, Builds-gitlink, DLL-count, and version-mismatch refusals are untested in `test_scenarios.py`. |
| BH2-1 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:192, 207, 793, 915`; `../../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/summary.json` | low | patch | Verified: `_clean` and `_refused_owner_passed` accept explicit `None` (`in (None, 0)` / `code is None`); checking key absence preserves committed `summary.json` compatibility while rejecting explicit `None` on new runs. |
| BH2-2 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:216-298` | medium | patch | Verified: `CHECKS` and `verdict()` omit `firstOutcomeStable` on non-timeout rows, several owner `cause`/`retention` checks, peer exit-container check, and `environmentId`/`attemptId`/`diagnosticIds`/`startup.override` checks required by the AC. |
| BH2-3 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:871-875, 891-899` | low | reject | carried: `observe()` runs only on already-failed rows (verdict is always `failed`) and idempotently collects final diagnostics after `release()`; restructuring teardown order adds complexity for negligible benefit. |
| BH2-4 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:634-656` | medium | patch | Verified: `pause()` does not mask signals between `SIGSTOP` and `self.paused.append(...)` (risking a stopped unresumed AppHost) and does not validate `pid` is a positive non-bool `int` before `os.pidfd_open`. |
| BH2-5 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:854-858` | medium | patch | Verified: `failure_then_cancellation()` discards the second `attach --end` exit code, omits `before is not None` in `secondEndFirstOutcome` (`None == None` is truthy), and omits `attached['runId'] in failureRunIds`. |
| BH2-6 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:267, 780-790, 831` | medium | patch | Verified: `owner_finish_hold()` calls `attach --end --attached-run-id None` if `admit()` fails, neither `owner_finish_hold()` nor `attached_failure_expiry()` ends an unexpectedly admitted refusal-bypass hold, and `CHECKS` omits `'attachment-expired'` in `retryReasons`. |
| BH2-7 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:974-975` | medium | patch | Verified: `main()` filters out runs with `None`/empty `toolContentIdentity` before counting `identities`, allowing multi-row runs with a missing or whitespace identity to pass `single_identity`. |
| BH2-8 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:514-521` | medium | patch | Verified: `starting()` lines 517-521 are dead code (because `poll()` raises `process exited first` only after `proc.poll() is not None`), and a timeout or callback `Failure` followed by nonzero exit is misclassified as `Refused`. |
| BH2-9 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:576, 583-588, 901-904` | medium | patch | Verified: `listing()` does not validate `isinstance(ownerRunId, str)`, `foreign()` omits container state and `attachedRunIds`/`failureRunIds` and can raise `TypeError` sorting `None` vs `str`, and `residue()` omits `attachedRunIds`. |
| BH2-10 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:93, 392-403, 496, 603, 709, 983-984` | medium | patch | Verified: `settle()` reads `run['stdout']` without catching `OSError`, file/subprocess calls omit `encoding='utf-8'` despite emitting `→`, and `_release()` clears `self.procs` unconditionally even if a process survives `SIGKILL` wait (`close()` exceptions are already caught by `row()`/`observe()`). |
| BH2-11 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:343-370` | low | patch | Verified: `preflight()` omits `.strip()` and case-insensitive version compare, does not check `references/Hexalith.Builds` for tracked changes or missing paths cleanly, and hides `dotnet tool restore` failure behind `CalledProcessError`. |
| BH2-12 | blind-hunter | `eng/lifecycle-qualification/scenarios.py:949` | low | reject | `--skip-prepare` is a local debugging flag; recovering `mappingHash` from private prepared-workspace files adds coupling and complexity beyond spec requirements, while full qualification runs execute `prepare()`. |
| BH2-13 | blind-hunter | `../../../../implementation-artifacts/evidence/2-10/local-6-10-0-20261201/`; `eng/lifecycle-qualification/README.md:95-97`; `scenarios.py:907-922` | low | reject | carried (provenance part from BH-13); `cleanupObservedAt` is an internal helper field not required by the spec AC and adding it would diverge from committed `summary.json`; README "marked `flaky`" accurately describes `flaky: true` / `passed (flaky)`. |
| BH2-14 | blind-hunter | `../../../../implementation-artifacts/evidence/2-10/README.md`; `.github/workflows/tuple-ci.yml` | false | reject | Frozen intent explicitly prohibits hosted workflow edits (`Never: Hosted workflows`) and preserves earlier `../../../../implementation-artifacts/evidence/2-10/` as committed. |
| ECH2-1 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:412-420` | high | patch | Verified empirically: `launch()` blocks `SIGINT`/`SIGTERM`/`SIGHUP` across `Popen()` without restoring the child signal mask via `preexec_fn`, so spawned `dotnet` processes inherit blocked signals and ignore cooperative `SIGINT` cancellation. |
| ECH2-2 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:679-683` | medium | patch | Verified empirically: `release()` blocks `SIGINT`/`SIGTERM`/`SIGHUP` while invoking `self.tool('down', ...)`, so `down` subprocesses inherit the blocked signal mask unless unblocked via `preexec_fn`. |
| ECH2-3 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:688-709` | medium | patch | Verified: an unbound owner that writes its state file after `_release()`'s initial `discover()` and is later killed with `SIGKILL` cannot print its JSON `runId` and escapes `down`; re-running `discover()` before `SIGKILL` closes the window. |
| ECH2-4 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:692-704` | medium | patch | Verified: `_release()` catches only `ProcessLookupError` on `os.killpg`; `PermissionError` aborts `_release()` before clearing `procs` or running `down` on any issued owner. |
| ECH2-5 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:645-648` | medium | patch | Verified (grouped with BH2-4): `KeyboardInterrupt` arriving between `SIGSTOP` and `self.paused.append(('pidfd', pidfd))` closes `pidfd` in `finally:` without resuming the stopped AppHost. |
| ECH2-6 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:356-360` | low | patch | Verified: a relative `NUGET_PACKAGES` path is resolved by `dotnet tool restore` against `self.checkout` but looked up by `preflight()` against the driver's CWD; resolving relative paths against `self.checkout` is a 2-line direct fix. |
| ECH2-7 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:858` | medium | patch | Verified (grouped with BH2-5): `hold_view(second.get('attachment')) == before` evaluates `None == None` as `True` in `failure_then_cancellation()`. |
| ECH2-8 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:476-481` | medium | patch | Verified: `discover()` does not check `re.fullmatch('[0-9a-f]{32}', stem)` or `isinstance(state, dict)`, so a non-dict JSON file or non-hex stem in `STATE` raises `AttributeError`/`Failure` and aborts `_release()`. |
| ECH2-9 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:603` | medium | patch | Verified (grouped with BH2-10): `settle()` reads `run['stdout']` without catching `OSError`, aborting before `bind_reported_owner` and exit accounting. |
| ECH2-10 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:783-784` | false | reject | Disproved by `CompositionRunListing.cs:36,48,86-88`: `list` derives `cleanup == 'pending'` synchronously from `selected-test.json` and `attachments.json`, which are already committed before `self.poll(lambda: self.recorded(owner['runId']))` returns. |
| ECH2-11 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:412-420` | high | patch | Verified (claim, grouped with ECH2-1): `launch()`'s inherited blocked `SIGINT` mask breaks repeatability on all three SIGINT cancellation scenarios until unblocked in `preexec_fn`. |
| ECH2-12 | edge-case-hunter | `eng/lifecycle-qualification/scenarios.py:685-724` | high | patch | Verified (claim, grouped with ECH2-1/ECH2-3/ECH2-4): inherited blocked `SIGINT`, missing pre-`SIGKILL` `discover()`, and uncaught `PermissionError` from `killpg` can leak runs and containers on interrupted exits. |

| GA-BH-1 | blind-hunter | `scenarios.py:447-490` | medium | defer | Preflight predates this patch and verifies the checkout's internally pinned tuple. The frozen campaign and README select an exact tuple, but a general rerun cannot independently assert an expected tuple at the command line. |
| GA-BH-2 | blind-hunter | `scenarios.py:664-699` | medium | defer | A concurrent client attaching to the exact same owner can create an otherwise indistinguishable entry. The pinned runner issues the request identity itself and publishes no submitting PID in the ledger. This is pre-existing and outside this exclusive reference run. |
| GA-BH-3 | blind-hunter | `scenarios.py:98-102,652-665` | medium | patch | The pre-launch snapshot used the polling reader, which treated an unreadable or malformed existing file like an absent ledger. That can incorrectly classify an existing record as new. |
| GA-BH-4 | blind-hunter | `scenarios.py:717-727,1141-1148` | medium | defer | Pinned Builds writes the admission before returning its receipt. A lost receipt leaves no process-specific identity, and owner down still runs. This pre-existing receipt ambiguity requires a runner-side ownership or reconciliation contract. |
| GA-BH-5 | blind-hunter | `scenarios.py:521-525` | maybe-false | defer | The synchronous runner wrapper only reaps the direct subprocess on timeout. A test with a surviving child of a supported auxiliary CLI command would establish whether process-group termination is needed in addition to the pre-existing timeout behavior. |
| GA-BH-6 | blind-hunter | `scenarios.py:739-757,1141-1148` | medium | patch | A list containing null or otherwise invalid run IDs remained valid and could yield a clean residue verdict. Duplicate environment owner rows are also ambiguous for per-run lookups. |
| GA-BH-7 | blind-hunter | `scenarios.py:364-382` | medium | patch | Clearing the run ID on a required role bypassed per-run checks. A list containing only a blank diagnostic also satisfied the old nonempty-list check. |
| GA-BH-8 | blind-hunter | `scenarios.py:776-809,1151-1160` | medium | patch | The summary could combine IDs discovered at admission with terminal data bound to a different run or environment in the canonical document. |
| GA-BH-9 | blind-hunter | `scenarios.py:1007-1017` | medium | patch | A successful attach-end response with a passed outcome was accepted without checking that it named the original hold. |
| GA-BH-10 | blind-hunter | `scenarios.py:1050-1063` | medium | patch | The expiry comparison sampled the original attachment before the retry, so it could not catch a mutation caused by the retry. |
| GA-BH-11 | blind-hunter | `scenarios.py:1217-1223` | medium | patch | The generic flaky retry could convert a proven foreign-resource mutation into an overall passing row. |
| GA-BH-12 | blind-hunter | `scenarios.py:240-245,1277-1279` | medium | patch | The verdict rejects nonfinite startup data but the permissive JSON encoder could still serialize it as an invalid token. |
| GA-ECH-1 | edge-case-hunter | `README.md:57-69` | medium | patch | A resource-free probe reproduced the shell deleting scratch resources before the driver finished handling forwarded TERM. |
| GA-ECH-2 | edge-case-hunter | `scenarios.py:1107-1117` | medium | patch | The error-observation loop sat outside the interrupt catch and could discard an already-started row with known run IDs. |
| GA-ECH-3 | edge-case-hunter | `scenarios.py:1277-1279` | medium | patch | Same invalid-JSON failure as GA-BH-12. Rejecting the value in the verdict does not make the evidence valid JSON. |
| GA-ECH-4 | edge-case-hunter | `scenarios.py:747-753` | medium | patch | Same inventory contract gap as GA-BH-6. The residue loop discarded invalid list elements. |
| GA-ECH-5 | edge-case-hunter | `scenarios.py:1158` | medium | patch | Same binding gap as GA-BH-8. Shared-environment evidence preferred the admission ID even when the canonical result gave a conflicting ID. |
| GA-VG-1 | verification-gap | `scenarios.py:1202,1216` | medium | patch | Removing the real signal handler's interruption behavior left all 54 tests green. The active-row test must send a terminal signal to the installed handler. |
| GA-VG-2 | verification-gap | `scenarios.py:826` | medium | patch | Removing the final attachment refresh left all 54 tests green. Teardown must be exercised with a changed canonical attachment result. |
| GA-VG-3 | verification-gap | `scenarios.py:250,1002,1052` | medium | patch | The exit-zero leak fixtures did not independently test attachment rejection on nonzero refusals. Removing the presence checks left all 54 tests green. |
| GA-VG-4 | verification-gap | `scenarios.py:717` | medium | patch | Removing the admission signal block left all 54 tests green. The test should verify registration even with a pending terminal signal. |
| GA-VG-5 | verification-gap | `scenarios.py:678` | medium | patch | Removing the execution-profile filter or ambiguity rejection left all 54 tests green. Add both competing-candidate cases. |

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/lifecycle-qualification -v` -- expected: all pass
- `python3 -B eng/lifecycle-qualification/scenarios.py --checkout <worktree> --evidence <dir>` -- expected: exit 0, nine rows `passed`
- `dotnet tool run hexalith-module list --output json` (in the worktree) -- expected: no issued run ids

## v6 story contract

As a Platform maintainer,
I want the runner lifecycle proven by recorded scenarios on the reference composition,
So that local and CI integration evidence can be accepted.

**Repo:** Hexalith.Platform, Hexalith.Builds · **Covers:** FR-4, FR-5, SM-3 (proven on the reference composition), SM-C4, SM-C5

**Scope (2026-11-18 course correction):** Run the scenario list below locally on the reference composition with the pinned released tool, recording one compact summary per scenario. For CI, count Story 2.8's hosted runs under their original identities, plus Parties' normal CI through the shared CiCd workflow (success and failure with the always-run cleanup report). No dedicated hosted scenario workflow or controller is built. Tool acceptance and pins follow Story 2.14's version rule. Completing 2.8 alone grants no candidate, SM-3 or tool acceptance. **Depends on:** Story 2.14; the CI part also depends on CiCd story 21. See [sprint-change-proposal-2026-11-18.md](../../../sprint-change-proposal-2026-11-18/sprint-change-proposal-2026-11-18.md); earlier history is in git and the [implementation spec](story-qualify-the-runner-lifecycle-on-the-reference-composition-plan.md).

**Acceptance Criteria:**

**Given** the Parties reference composition
**When** scenarios run locally, and CI runs its success, failure and cancellation paths
**Then** each of these is recorded with its expected ownership, retention, cleanup and leftover reporting:
- success, failure, startup timeout, cancellation and collision;
- owner finish before attachment end, and owner cancellation before attachment end;
- attached-run failure and hold expiry;
- failure followed by cancellation

**Given** each scenario
**When** recorded
**Then** the record holds the source revision, environment, result, actual startup duration, any timeout override and diagnostics
**And** it binds the released Builds catalog and SDK package lock and records the actual Dapr CLI and `daprd` identities observed. For partial startup, record which tools were observed and where startup stopped.
**And** no other environment's resources were touched

**Given** the lifecycle implementation
**When** released
**Then** the tool version that carries it is recorded as Platform-accepted and pinned by released version in Platform and in Parties, under Story 2.14's version compatibility rule
