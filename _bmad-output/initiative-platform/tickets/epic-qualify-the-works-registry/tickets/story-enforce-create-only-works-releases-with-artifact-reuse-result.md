---
title: "Enforce create-only Works releases with artifact reuse"
ticket: 24
status: built
interactive: true
review: high
review_model: "session model"
baseline_revision: "456508ed108cca32a0ddbae7db6504897e6b1447"
---

## Offline result

**Built for review. Release withheld.** [Story 13.24](story-enforce-create-only-works-releases-with-artifact-reuse.md) exercised the real package job, resolver, download, draft, outcome and publisher with inert dependencies. The final create attempt built Works **2.3.0** once. Five successful pack executions in that attempt produced five packages and five symbol archives. The recording publisher received the same ten byte strings once. No external publication, hosted permission or actionable workflow output resulted. All evidence has `qualifying=false` and `publication=withheld`.

[Builds successor](../../../../../../builds-registry-13-24/Github/) on `feat/registry-13-24` starts at the revision above, tree `2d33238010dd68000bf467825a7334ef816eb40f`. Changes remain unstaged and uncommitted. [Original patch](/home/administrator/.local/state/registry-13-24.132AsfaY/create/builds.patch) SHA-256 `11cb68f4d39e7fcbf1d85d9ca5b66517d9aa37caf826982ca0323cda6d0964df`. [Original 13-file inventory](/home/administrator/.local/state/registry-13-24.132AsfaY/create/builds.sha256) SHA-256 `b9c39e42537d9fed23178b02d25ecf0d636f0a6a3a9a13723395ae6e69cebbd9`. Production +540/−66, tests +774/−3. The [offline follow-up](#offline-test-follow-up) adds three test files to the inventory and covers all five exclusions. Platform `60cfc464a75c0f316b9e4e069413ee33d6058835` retains Works `fdc43f6eb20511125ce63eb124f1a85d920a2f6a`. Only this result records the story on Platform. The shared Platform checkout advanced during verification to `ff25fe9ca07d2a6b7afed1c48d07bacdd1f1e79d`. Its sole change added 248 lines to `eng/module-intake.json`. All story input hashes and direct gitlinks remained unchanged.

## Exact inputs

[Context and canonical file hashes](/home/administrator/.local/state/registry-13-24.132AsfaY/context.log) and [input verification](/home/administrator/.local/state/registry-13-24.132AsfaY/create/inputs.log) include trees, direct gitlinks, exact manifests, and SHA-256 values for the [release policy](../epic-qualify-the-works-registry.md#release-dependency), [13.18 decision](../../../../../docs/implementation/story-13-18-release-decision.md) and 13.19–13.21 results.

- Before creating the successor, matched the 12 canonical files on `900963445036af34106540601c891476c7ebdf22` and the integrated Builds base. The [13.20](story-stage-the-immutable-works-product-for-package-checks-result.md) inventory hashes to `ceb90052fa8d458fe96cc3eb3a0394265505b938e81b334ded2b4025559f9d8b`. The nine [13.19](story-gate-both-works-release-paths-in-builds-result.md) files match `f0063ce485b7a34c0307d6b88759c3899c12401dfd36e1a971fb412a2707d73b`.
- Matched all seven Works files at `81e8a80a98950ba149b5727ac7398f22a4984902` against manifest `4f243b0a184dd65b2d8cf9c937912dd14c1ccc9967e8aaaa27159176a2829b78`. Verified the [13.21](story-verify-the-proposed-works-delivery-without-dispatch-result.md) source inventories at Platform `068262f9be09673440c01917004329a2f98aab35` and CiCd `22d62df6ce9fc4a7816c70e97b8132be537571fe`. Historical preflight replayed the exact patches on Works `f52027da10aa4ae0c4f3f605bd77339b50854c4d`, Builds `27a6f6b1123fdc961388b149a0145ffa406a9f97` and that CiCd base in separate private copies.
- Reconstructed Works `dd9e418155152473615bfa30c990529276ba56f0`, tree `5b26cffe51ce5cbe212add033bb6662989817dec`, under the wrapper only. Direct staging used Builds 6.22.4 at `27a6f6b1`, published tool 6.22.0 at `b3f1e2a9c67a0c974a022697707aab8cfb7a3247`, EventStore 7.4.0 at `713f7c77071133f39b4246d3fc15b7ec63d9880f` and PolymorphicSerializations 2.0.7 at `42d990413c128f735d73cbffa4382d7a8a617d03` with producer `1aec95842214d0e165ae403033305478de10c336`. Kept the Platform test reference `5c9e5cabe0d923a0bc2187c0567e0effe203d9d7`.
- The historical accepted perimeter is `22d62df6`. It lacks the qualifying workflow. The positive control models a distinct **inert** successor observation and verifies the workflow and action hashes independently. No successor delivery exists from this work. The four later Works `85ab423a` files match CiCd `9c83133d` with automatic parity and Builds v6.23.4 `82ffd849`, which lacks this enforcement. Works `85ab423a` and `fb4afb77` point to EventStore `7642e92e` (7.6.0) but both props and source-debug declarations still select 7.5.1. Builds v6.23.4 declares 7.6.0 and YamlDotNet 18.1.2. No dependency selection changed.

## Artifact contract for Works

[Preparation](../../../../../../builds-registry-13-24/Github/prepare/prepare_linux.py#L34) requires an empty product environment, reviewed inputs, a protected reader and its single issuance stream. [Version and sealing](../../../../../../builds-registry-13-24/Github/lib/release_build.py#L356) use the ordinary module rules. Locked analyzer 13.0.1 and notes generator 14.1.1 computed 2.3.0 from `v2.2.1` at `a4ba074bba204baefc290c29827cd7eab26bc5a4`. A patch increment failed before pack. The private overlay changes the pending action, proposed identity, version and verifier input digest. It preserves the action SHA-256 `e64a4f8e1b0067973b0a5a7fec3650dcac98e8d32e15206e00897a04087d080c`. The [historical comparison](/home/administrator/.local/state/registry-13-24.132AsfaY/checks/frozen.json) still withholds 2.2.2. Separate 99.0.1 diagnostic builds have distinct receipts and supply no create bytes. Earlier development runs are excluded. This includes snapshots invalidated by concurrent edits and an older harness that stopped after its test run when I edited the script in place.

[Single-use custody](../../../../../../builds-registry-13-24/Github/lib/works_release.py#L294) binds the pending request to a later observed selection. Issuance 3, manual qualification run 11 attempt 2, check 31 and artifact 41 are distinct from CI 10/1 and consuming manual release 20/1. Artifact identity is assigned only after collection. The immutable ZIP contains the manifest, original report, ledger and ten archives. The [recording control](../../../../../../builds-registry-13-24/Github/lib/tests/works_create.py#L306) compares each byte and digest after collection, transfer, draft, outcome, authentication and publication. It counted five bounded downloads and ten metadata reads. The sink received no credentials. Fresh jobs must obtain fresh independent decisions. Process-local custody provides no hosted storage or cross-process grant.

| Final create record | SHA-256 |
| --- | --- |
| Pending request | `7722bf132e779ab53fcc45de3220acee952c11c7e2248c1488e476ffdeaea683` |
| Rebound inputs | `6d184f9d477ee13cb531269d093d5da49400f0dd49fa02e9dc0cd4a86cb72316` |
| Rebound verifier | `8783fa26a842b00d54cd07469ccee8558ece0b0199a5c2fb5c39a95f003ff63c` |
| Observed selection | `f771cdb2beb0b2f381e0871768237c384d006cf781125448d2ddd5c1023ed53f` |
| Original ZIP | `b920e065a7982fd59f48b7aba7ea5abdeb246543b845c1bd47a2bf2c12b732ad` |
| [Independent report](/home/administrator/.local/state/registry-13-24.132AsfaY/create/report.json) | `64268382ada911e5c03b58d1c5af960fe3fba2a8d5b86931690eb26966f45fee` |
| [All ten archive hashes](/home/administrator/.local/state/registry-13-24.132AsfaY/create/release-artifacts.sha256) | `75dd16b5dcac098ebb6a18be1f0b7e06bac53082e2befe21800734bcf53a6bfb` |
| [Six sets of matching hashes](/home/administrator/.local/state/registry-13-24.132AsfaY/create/comparison.json) | `496d2cb015ad81f2086d440ef6283a35645df66c3ff63ac632bc3571696f1dcf` |

## Verification & AC Proof

[Exact discovery and refusal groups](/home/administrator/.local/state/registry-13-24.132AsfaY/summary.json) cover **272 passing test methods, zero skips**. The private product ran **919 distinct cases, zero skips**, inventory `ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c`. Each final job exited 0 on the same patch. [Evidence manifest](/home/administrator/.local/state/registry-13-24.132AsfaY/evidence.sha256) SHA-256 `8f72bd5cf6e12e5169b60c92fd8248f2b847846dc22654c35fb32c3ba48ee62b`. Paths below start at [Builds Github/lib](../../../../../../builds-registry-13-24/Github/lib/) unless specified.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Product | `../prepare/prepare_linux.py:34`, `works_staging.py:142,205` | `test_prepare_package_inputs` | Two coordinator heads supplied independent clean product directories for the same commit and tree. |
| E13-REQ-01 — Build | `release_build.py:356,402` | [Pack trace](/home/administrator/.local/state/registry-13-24.132AsfaY/create/packs.json), `test_build_refuses_independent_pack` | One pack each for Contracts, Projections, Reactor, Server and Testing. No release pack. |
| E13-REQ-01 — Custody | `works_staging.py:359,371`, `release_build.py:376` | `test_one_artifact_through_recording_publisher` | Original ZIP, report, ledger, producer and ten byte strings agreed after scratch removal. |
| E13-REQ-01 — Create | `works_release.py:104,131,217,365` | `test_ineligible_producer_dispatch_or_approval_never_reaches_draft` | Three current roles and separate action permission required. All 22 invalid selections stopped before draft. |
| E13-REQ-06 — Freshness | `release_state.py:171`, `works_release.py:86,159,373` | `test_expired_metadata_after_download_and_ci_wait`, `test_recheck_all_ten_original_bytes_and_metadata_at_last_handoff` | Refused expiry, deletion, new pending/failed/cancelled or withdrawn issuance, changed producer, ref, tags, draft, CI and last-owner revocation. |
| E13-REQ-06 — Bytes | `release_draft.py:310`, `release_publish.py:319` | `test_recheck_all_ten_original_bytes_and_metadata_at_last_handoff` | ZIP, package, symbol, report and ledger changes stopped with zero sink calls, including identical DLL/PDB contents. |
| E13-REQ-06 — Resume | `release_state.py:410`, `release_draft.py:494`, `release_complete.py:100` | `test_both_draft_targets_even_on_direct_and_nightly_calls`, `test_actual_nightly_shape_cannot_retry_as_an_ordinary_dispatch` | Rejected current and older marked drafts, delivered-SHA dispatch and retry. Only the same uninterrupted creation can finish. |
| E13-REQ-06 — Outcome | `release_outcome.py:69,94`, `release_publish.py:228,630` | `test_enabled_noop_and_invalid_identities_fail`, `test_publication_requires_separate_permission_and_unchanged_outcome` | Missing or invalid repository, enabled no-op, malformed, skipped, replayed and inconsistent results failed. Disabled and unrelated controls passed. |
| E13-REQ-06 — Staging | `works_staging.py:565,572,582,594,607` | `test_external_issuance_cannot_be_packed_again_under_a_new_uuid`, `test_concurrent_consumers_only_one_receives_bytes` | One of eight consumers won. A fresh stream could not reserve the same issuance. |
| E13-REQ-06 — Cleanup | `package_archive.py:70`, `works_staging.py:97,500` | `test_group_signalled_before_wait_or_pid_reuse`, `test_child_retaining_stdout_cannot_extend_process_deadline` | Owned group signalled before reap. Bounded waits, no surviving child holding the pipe. |
| INV-1 — Authority | `works_release.py:104,365` | Last-owner and permission controls | Revocation of Works during the CiCd read prevented recording. No installed live reader. |
| INV-2 — Deployment | `release_state.py:395`, `release_publish.py:319` | `git diff --check`, 13-file manifest, adapter controls | No workflow, deployment, release switch or pin edits. |
| INV-3 — Evidence | `tests/works_create.py:306` | [Independent reconciliation](/home/administrator/.local/state/registry-13-24.132AsfaY/verify.py) | Retained digests and bounded observations only. No packages, ZIP, raw decisions or keys in evidence. |
| INV-4 — Ownership | `works_staging.py:371`, `../prepare/prepare_linux.py:34` | Historical preflight and source comparison | Only isolated Builds implements enforcement. No Works, CiCd, EventStore or Platform runtime edits. |
| Empty product environment | `../prepare/prepare_linux.py:38,94` | [14 staging methods](/home/administrator/.local/state/registry-13-24.132AsfaY/coordinators/suites.json) | `f52027da` and `906d6d5173d25fd69b00ec2053ed3b265e93b093` passed. Missing authority, mutable inputs, stale audits, path replacement and dirty or mixed sources refused. |
| Eligible exact main push or manual | `release_state.py:303`, `works_release.py:131,342` | [Frozen controls](/home/administrator/.local/state/registry-13-24.132AsfaY/checks/suites.json), [joined tests](/home/administrator/.local/state/registry-13-24.132AsfaY/create/suites.json) | Push and manual CI exercised. PR, workflow-only, wrong issuer, duplicate or skipped job, older success, caller trust, diagnostic evidence and mismatched delivery or hashes refused. |
| Inert authorized create | `release_build.py:376`, `release_publish.py:228,319` | `test_one_artifact_through_recording_publisher` | Five independent package-only consumers, eleven restore graphs, five audit inputs and ten archives. One recording. |
| CI wait or download | `works_release.py:159,174,217` | `test_artifact_api_has_bounded_download_and_missing_capability_is_specific`, final handoff tests | Missing capability raised `Works artifact download unavailable`. All 25 final mutations failed. |
| Current or older marked draft | `release_complete.py:100`, `release_publish.py:228` | `test_works_create_rechecks_the_frozen_product_after_version_and_build`, outcome and caller tests | Frozen product and coordinator targets both selected complete mode and stopped with zero CI reads. Replayed outcome and ambiguous caller failed. |
| Concurrent begin/complete/consume | `works_staging.py:558`, `package_archive.py:70` | [Guard methods](/home/administrator/.local/state/registry-13-24.132AsfaY/checks/suites.json), interruption and post-action drift controls | Serialized ownership through both sinks. Cancellation, timeout and supersession left no usable partial result or exported path. Unrelated process remained alive. |

## Reproduction and limits

From Platform, [run.sh](/home/administrator/.local/state/registry-13-24.132AsfaY/run.sh) uses `run-with-temp` with private network and PID namespaces. [Job setup](/home/administrator/.local/state/registry-13-24.132AsfaY/job.sh) replays the successor and historical inputs separately. It sets `WORKS_ROOT`, `WORKS_RELEASE_DELIVERY` and `HexalithBuildsRoot` to isolated local stores. The original jobs were `checks frozen`, `coordinators diagnostics`, `create joined` and `additional`. The [follow-up replay](#offline-test-follow-up) runs the original verifier against its exact 13 files before adding the test changes. [Suite selection](/home/administrator/.local/state/registry-13-24.132AsfaY/suites.py) checks discovered method names and counts against the selected source. Python 3.14.4, Git 2.53.0, frozen .NET 11.0.100, Builds SDK 11.0.101 and Node 26.4.0 were available. The release plugin lock requires Node ≥24. The checkout guidance lists ≥26.13, which this machine lacks.

- [222 methods](/home/administrator/.local/state/registry-13-24.132AsfaY/checks/suites.json) include 53 resolver, nine Builds staging, 12 guards, 40 outcome, 21 release build, 36 draft, 16 completion, 22 publisher, seven Linux preparation, five strict package and one API deadline test. [14 Works methods](/home/administrator/.local/state/registry-13-24.132AsfaY/coordinators/suites.json) run separately from the [seven create methods](/home/administrator/.local/state/registry-13-24.132AsfaY/create/suites.json). [29 additional cases](/home/administrator/.local/state/registry-13-24.132AsfaY/additional/suites.json) exercise 16 resolver adapters, one drifted outcome and 12 version tests. [Their harness](/home/administrator/.local/state/registry-13-24.132AsfaY/adapters.py) replaces loopback GETs with inert reads and supplies the locked, locally verified plugin install. No hosted API or signature-audit credit.

### Offline test follow-up

**All five previously excluded tests passed offline.** The [follow-up inventory](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/summary.json) records 52 passing methods with zero skips. Of these, 28 also passed in the original 272-method run. The two records cover 296 distinct methods. [Five additional cache controls](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/fixtures/controls.log) are counted separately.

- **Container builds.** The [four baseline failures](/home/administrator/.local/state/registry-13-24.132AsfaY/container-baseline.log) occurred when NuGet tried to refresh its vulnerability index. The [offline runner](../../../../../../builds-registry-13-24/Github/lib/tests/works_release_checks.py) verifies the reviewed Works advisory hashes, the service index and SDK sentinel before using a private cache. The [25 release-build tests](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/release/build.tests) include the original four methods. [Audit controls](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/release/build.log) still rejected a vulnerable package and a deliberate `NU1900`.
- **Container archives.** After restore, the [default SDK task](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/registry-check.log) still required the Microsoft registry. With user approval, the [test-only target](../../../../../../builds-registry-13-24/Github/lib/tests/fixtures/works_offline_image.targets) substituted a layerless Linux base at `_PublishSingleContainer`. It uses internal .NET SDK 11.0.101 image and archive APIs. The real restore, build, RID-specific publish, label evaluation and archive assertions ran. The [four-case replay](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/images/images.log) made no IPv4 or IPv6 connections or binds. [Layer checks](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/images/layers.json) matched all nine executables and nine DLLs to the published files, including six AMD64 and three ARM64 executables. [All 16 OCI tests](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/fixtures/oci.log) passed.
- **Git fixture.** The preliminary Linux run started a loopback HTTP fixture inside an isolated namespace. Git refused the HTTP clones, the fixture shut down and joined its thread, and no external access occurred. The [shared fixture](../../../../../../builds-registry-13-24/Github/lib/tests/test_ci_pipeline.py#L1652) now uses local bare repositories when `GIT_ALLOW_PROTOCOL=file`. [Eight Linux methods and the CLI test](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/fixtures/prepare.log) passed with zero IP binds or listen calls. The [Windows and macOS composite tests](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/fixtures/platforms.log) also passed locally.
- **Source.** The [three test files](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/followup.sha256) add [a separate patch](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/followup.patch) with SHA-256 `7d7d0dd56930bfc9209067027af061da04f98d189c1907ff2722c22024e56590`. The [combined patch](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/builds.patch) hashes to `27434c1b73c6cdf919698848f6d774f531c922d9c87fa4981cf907a3e53c42d1` and the [16-file inventory](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/builds.sha256) to `602f113c9b01cbed27e40645d99bd89d78ca9090adeddf9c9e3bd1c13a0db48d`. The original 13 files retain their exact hashes. [Platform input checks](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/release/story.log) at `673c7d4d` found only the intake and unrelated SmartDNS backlog updates since `60cfc464`. All ten story hashes and [direct gitlinks](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/release/inputs.log) matched.

Run the [replay](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/replay.sh) from Platform with the reviewed cache available. Each job verifies the original receipt in a clean private copy before applying the test patch. The [follow-up evidence manifest](/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO/evidence.sha256) hashes to `210af5a175dfdc51e6f9f64a453ee947ac5e5d690f22c41cf0034e7d1221aefc`.

```bash
F=/home/administrator/.local/state/registry-13-24-offline.dx7ed8TO
(cd "$F" && sha256sum --quiet -c evidence.sha256)
python3 -B "$F/verify.py" | diff - "$F/summary.json"
out=$(mktemp -d "$HOME/.local/state/registry-13-24-replay.XXXXXXXX")
for suite in release images fixtures; do
    bash "$F/replay.sh" "$suite" "$out/$suite" || exit 1
done
```

**Limits.** The offline checks give no live audit, registry pull, runtime, hosted qualification or publication credit. The default registry-backed task, listener-dependent suites and fresh npm signature audit remain unverified. Release stays withheld.

## Review

High review used four independent session-model reviewers for control flow, cross-file behavior, coverage and contracts, followed by one fresh gap sweep. Three reviewers ran together and the fourth started when a slot opened. All checked the 13 files and callers. Confirmed and fixed retry after failed resolution or reduction, stale ownership at draft recording, repeated issuance, preassigned artifact identity, stale source, tag, producer and draft reads, ambiguous workflow reference, unbounded waits, simulated acceptance binding and the old patch assumption. Added the actual nightly dispatch shape and both coordinator controls. The [regression replay](/home/administrator/.local/state/registry-13-24.132AsfaY/regression.log) captured both failing sweep cases before repair and confirmed that rejected nightly, skipped and replayed transitions now become terminal. The final guard suite passed both sweep cases. No rejected findings or unresolved material findings in the offline scope. Process-local serialization assumes one trusted reader per issuance stream. Durable hosted custody remains outside this rehearsal.

## Remaining gates

**13.18 blocked · 13.13 waiting · 13.1 open · 13.2 held · Step 5b NO-GO.** Works, Builds and CiCd remain WITHHELD with `allowedActions = []`. The [owner request](../../../../../docs/implementation/story-13-18-release-approval-request.md) remains unsigned and unsent. Remaining gates include Works dependency and action alignment, CiCd manual-main rendering with parity held, three separate owner decisions and explicit reassessment of 13.18. Older readers require exclusion before any writer. Caller, G5, exact-source CI, accepted delivery, action authority, runtime and production gates remain independent. No dispatch, delivery, publication, parity, race or recovery XML. Stopped at 13.24.

## 25 December follow-up and high review

**Reviewed successor.** Preserve both originals above. Use [the revised Builds worktree](../../../../../../builds-registry-13-24-review/Github/) on `fix/registry-13-24-review` for the successor checks. All results are offline only. `qualifying=false`, `publication=withheld`, `allowedActions=[]`. Paths below start at [the evidence root](/home/administrator/.local/state/epic13.L2V86rSb/).

| Evidence | SHA-256 |
| --- | --- |
| [16 reviewed file hashes](/home/administrator/.local/state/epic13.L2V86rSb/review-builds.sha256) | `a1b736ede1dedc95cc40d705b4f4c347b1df9b52e6f509d65c282e1e5721c292` |
| [Complete patch](/home/administrator/.local/state/epic13.L2V86rSb/final24/builds.patch) | `9673e27515d1237bfb912b1a5ce2b9195d65743c6a4d9a9eb12ca69f553fbe3b` |
| [Read-only inventory including modes](/home/administrator/.local/state/epic13.L2V86rSb/builds.json) | `cd3070695401b96fb4ee0774ae05c8b48bd3206c6ca946daea9d43159f2cedbd` |
| [25 release build tests](/home/administrator/.local/state/epic13.L2V86rSb/final24/release/evidence.sha256) | `1efdd0e35ceb8f2a46dbd6803d40112e3471de53a6aa8546214fa84c2450686f` |
| [Four traced container tests](/home/administrator/.local/state/epic13.L2V86rSb/final24/images/evidence.sha256) | `89819e442a76929c5f6a51850a88bb5ffb32b111cc1f370532f0646ab5d5ebd1` |
| [Fixture suites](/home/administrator/.local/state/epic13.L2V86rSb/final24/fixtures/evidence.sha256) | `6a23fcd31b514f78ad194092d0a0d374183f3de8b03dbab679035a54eff7f01f` |
| [29 adapters](/home/administrator/.local/state/epic13.L2V86rSb/final24/extra.sha256) | `72482c4ff2c6b67c3a58b74e63a8b8c7fb817a695a19fbd69126bb71158f54d9` |

The Git tree computed in memory over the 16 edits is `8a92fa4938bf365697cc67aae321498e9e1e616e`. No release tag, commit, authorization or delivery exists for this overlay. The original follow-up still has inventory SHA-256 `602f113c9b01cbed27e40645d99bd89d78ca9090adeddf9c9e3bd1c13a0db48d`. Its complete patch is `27434c1b73c6cdf919698848f6d774f531c922d9c87fa4981cf907a3e53c42d1`. Recomputed **272 + 52 − 28 = 296 distinct methods** by class and method name. The four traced methods are the same four container errors from the old NU1900 baseline and already count in the 25. Five cache controls and 919 product cases stay outside this total.

### Findings and checks

Four independent reviewers covered execution, removed behavior and callers, tests and contract. The [repair log](/home/administrator/.local/state/epic13.L2V86rSb/fix24/report.md) links to the failing observations and passing reruns.

- The public transition now consumes one attempt. Rechecks use the owning thread. Failure during build, draft, authentication or publisher identity validation also retires the handoff. Approval mutation tests now construct the initial decision state before the attempt snapshot.
- Malformed release documents produce a failed dispatch and zero publisher calls. CLI submodule fixtures use file-only repositories under both default and explicit configuration. The pre-fix bind probe was intercepted before binding.
- The inert base-image fixture now preserves the SDK command, arguments, port mappings, user, environment and labels. [Nine images](/home/administrator/.local/state/epic13.L2V86rSb/final24/images/layers.json) contain six AMD64 and three ARM64 children. All 18 executable and DLL comparisons passed. The two configured children additionally verify launch settings and layer ownership. These checks do not pull or start an image.
- All successful replays used private network and PID namespaces and inherited denial of `listen`. The image and direct Git traces found no remote connections or listeners. Test transports remained local files, injected responses and a recording sink. [Snapshot checks](/home/administrator/.local/state/epic13.L2V86rSb/final24/fixtures/controls.log) retain audit and warning failures. An expired or incomplete snapshot stops the job. No network refresh, audit bypass or warning demotion. Parallel MSBuild attempted a local socket under isolation. Those attempts stalled and are excluded. The repeat uses the same pinned SDK with one worker. Builds adapter tests use the Builds manifest SDK, while product and parity validation require 11.0.100.

[Pack trace](/home/administrator/.local/state/epic13.L2V86rSb/final24/fresh/packs.json) SHA-256 `69b223f84cc73ae370305b0f7e52de63cfaac6ddf54c7bec16c1607765e10bea` shows one pack for each of the five package IDs in this attempt. [Report](/home/administrator/.local/state/epic13.L2V86rSb/final24/fresh/report.json) `1c4a2df797ff9dbb6c8b1c38003a40b40359994415ab5a9d046b9af552809b5d`, [ledger](/home/administrator/.local/state/epic13.L2V86rSb/final24/fresh/release-artifacts.sha256) `8d94590420227cd83df61f3f360b696b09d493e163983ef368b72b1f66c63cfc` and [stage comparisons](/home/administrator/.local/state/epic13.L2V86rSb/final24/fresh/comparison.json) `c12f0609be4bc2bebfb70056b3ce729ee9009eedf82b534697a42b8b78139ea5` refer to the same original ZIP `05e8f8f7397253757f555a61ed52c1875f69fe86dc7247350c15d9e04751f404`. Nine creation methods passed with zero skips. The product is the frozen control. Use 13.25 for the successor.

### Reproduction of the reviewed checks

Run from the shared Platform root. These launchers use fresh private workspaces. Use a fresh evidence root to retain the existing records. The four original SDK tests are also members of the complete release build suite. Each independent creation computes new attempt-local hashes. Compare bytes only within a single attempt.

```bash
set -eu
D="$HOME/.local/state/epic13.L2V86rSb"
F="$HOME/.local/state/registry-13-24-offline.dx7ed8TO"
(cd "$F" && sha256sum --quiet -c evidence.sha256)
python3 -IB "$F/verify.py" | diff - "$F/summary.json"
(cd ../builds-registry-13-24-review && sha256sum --quiet -c "$D/review-builds.sha256")
python3 -IB "$D/source-audit.py" Builds | diff - "$D/builds.json"
python3 -IB "$D/count24.py" | diff - "$D/count24.json"
N=$(mktemp -d "$HOME/.local/state/repeat-1324.XXXXXXXX")
mkdir "$N/final24"
cp "$D"/{review-builds.sha256,namespace.sh,single-sdk.sh,no-listen.py,count24.py} "$N/"
cp "$D"/final24/{*.sh,*.py,builds.patch} "$N/final24/"
for name in release fixtures images
do
  bash "$N/namespace.sh" bash "$N/final24/followup.sh" "$name" "$name"
done
bash "$N/namespace.sh" bash "$N/final24/verify.sh" extra additional
bash "$N/namespace.sh" bash "$N/final24/verify.sh" fresh full
bash "$N/namespace.sh" bash "$N/final24/verify.sh" diagnostics diagnostics
python3 -IB "$N/count24.py"
```

### Final sweep disposition

The fresh sweep identified two further issues in `Github/lib/release_publish.py`. A stale success without `values` lacked a repository binding. An early identity refusal skipped cleanup. The revised publisher checks repository identity before reporting a successful or ready state. A legitimate early failure can remain a failure without values. The outcome phase now retires only an owned, physical attempt directory. Unmarked earlier state, another attempt, a replacement or a symlink is ineligible for removal. Never treat a path alone as proof of ownership.

The [final Builds successor](../../../../../../builds-registry-13-24-final/Github/) on `fix/registry-13-24-final` supersedes the first review patch. Its 16 files resolve to an uncommitted tree `f0624de8ece46a10c0619deb52b7e11174a0aed0`. [Inventory](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/builds.sha256) SHA-256 `49bb81785e9eca192cf0908daaac38f631232928f45b1a6cea9eedba8e7e112c`, [patch](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/builds.patch) `a102380b40c9e88f6f6ab9dac17213508d9cfee913bffad6a89f9b4498469a01`. The two changed methods failed 14 subcases before repair and passed afterward. All [50 related methods](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/related.log) passed. Their 13 guard, 22 publisher and 15 outcome methods overlap the prior discovery. [Endpoint checks](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/cli.log) cover real refusal and cleanup paths. The trace saw no IP bind, connection or listen calls. The publisher edits do not affect the OCI, image or audited SDK fixtures. The 13.25 preparation launcher now binds the final 12-file set `5a4d24369f086f6080e0ee30c3e4cd8cd9352ced6d5ad85cce8ccebf13a3fdae`.

[Final focused report](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/report.md) and [evidence manifest](/home/administrator/.local/state/epic13.L2V86rSb/gapfix/evidence.sha256) SHA-256 `0c9d6e6ffa8cf07c7872e710966f37a7f916d3f89c5edd750de073c4c009b962` cover nine CLI probes plus the 50 related tests. The two revised methods are already in the broader inventory.

[Reconciled method set](/home/administrator/.local/state/epic13.L2V86rSb/count24.json) SHA-256 `97b633ef21f9d66db23f30d52152b1afd070c4ba84ad02035162c1e8450d81a1`. The broad repeat has **232 + 29 + 14 = 275** distinct methods before the image and fixture supplement. The union is **275 + 52 − 28 = 299**. Every earlier name passed again. The three additions test failed external handoff, failed identity and malformed publisher state. Zero skips. [The 232-method manifest](/home/administrator/.local/state/epic13.L2V86rSb/final24/fresh.sha256) hashes to `6c66c43c939dc27fffff1d7ef7369188ec41bf290e97f09702bfe99ea9238527`. [The 14 staging methods](/home/administrator/.local/state/epic13.L2V86rSb/final24/diagnostics.sha256) hash to `e08277bea621aba8e24a2cf4af9567e82004110fb829f3a1c875bebb27ad6c26`. The full union was measured before the last two method extensions. The focused run covers the final publisher edits. No counts are added for repeat attempts or overlapping controls.

The pre-existing receipt was preserved byte-for-byte before this appendix. Its SHA-256 was `959ab2d50967e92beae7f2a844d8d54c79bba345877210411bde069f6c03a890`. Platform reached `caf9d0cc361020e318cc7b1c4f7a2e34bdad0c1d` with LAN DNS changes only since `673c7d4d`. All ten original story inputs, the initial 14-document set and every direct Platform gitlink matched before the append. A separate 13.25 progress note did not alter these inputs. The earlier and final owner worktrees remain isolated. The released Builds version still lacks the guard, hosted transport and protected authority.

## Final integration selection

Use this section and the [integration replay](../review/offline-replay.md) for the latest 16 files. The preceding sections preserve the history. Another process committed an intermediate Builds state as `d4953dd7b20a8920ef9a05d6cc00eba2c1840d17`, then rebased that worktree onto a different base as `468ed355acd0a89d772edc55239b699ea2c88e12`. The current shared Builds checkout is no longer the board baseline. This review did not use that rebase as a producer. The preceding two worktrees used for counting also disappeared from the shared workspace. The replay restored both inventories privately from the original committed source and saved patches, rechecked all file digests and recovered the counts of 296 and 299.

The [sealed Builds successor](../../../../../../builds-registry-13-24-sealed/Github/) on `fix/registry-13-24-sealed` preserves precisely the 16 paths on `456508ed108cca32a0ddbae7db6504897e6b1447`. The uncommitted source tree is `c36ea3148ad518f691e601d93faccace09f8de63`. These local fingerprints grant no release authority.

| Evidence | SHA-256 |
| --- | --- |
| [16-file inventory](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners/builds.sha256) | `8cbb78afef7765c0f63b097460915d492f2a4074ea4edcee62c121079a420a1f` |
| [Patch against the original base](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners/builds.patch) | `d6b7be70de089e3656fbc55999b3dc754fb308d12d5a1e33e7dce8ef019bd862` |
| [12 inputs for Works staging](/home/administrator/.local/state/epic13.L2V86rSb/integrate24/preparation.sha256) | `7e701729d18dff3d7658b4383bf62cf82a93762f7b16e8ad7a443eb9d97d2387` |
| [Final guard repair and reproductions](/home/administrator/.local/state/epic13.L2V86rSb/integrate24/SHA256SUMS) | `12689408ce59e5f97b7646e05b0e39798866309d234896aed483009712038482` |
| [103 related methods](/home/administrator/.local/state/epic13.L2V86rSb/integrate24/methods.json) | `03a562491ef14a60c9e5786d3c7ffbc42f6c07757010c3c6eae095dbaee545b7` |

The integration review reproduced five failures. The general resolver ignored unmarked or human-owned drafts. The Works Create path now refuses any other draft before a write. Handoff rechecks reject replacement CI immediately. Initial resolution keeps its normal wait. The disabled, diagnostic and other-repository paths retain the previous selector. Existing test methods were extended. The [repair proof](/home/administrator/.local/state/epic13.L2V86rSb/integrate24/report.md) covers 53 resolver, 13 guard, 22 publisher and 15 outcome methods. These 103 distinct names and nine CLI probes include no live traffic. The traces show no IP bind, connection or listener calls. Count overlapping methods only once.

### Final run and counting rule

The [complete method list](/home/administrator/.local/state/epic13.L2V86rSb/close/count-sealed.json) has SHA-256 `923355e6c5c0d7dcfc2ce873492a8eb9e28be71e434a163bb61343b06caa8437`. The final run repeated all four components of the 275-method group after the last changes. The [historical count](/home/administrator/.local/state/epic13.L2V86rSb/count24.json) reproduces **272 + 52 − 28 = 296**. On the final source, **223 + 9 + 29 + 14 = 275**, then **275 + 52 − 28 = 299** distinct methods with zero skips. This mixed Builds and Works inventory includes the frozen Works staging group. The three new methods cover handoff, identity and malformed publisher state. Exclude all reruns, CLI probes, five cache controls and 919 product cases from that union. The nine-method regression and the one-method joined consumer recording have different attempts.

| Final evidence manifest | SHA-256 |
| --- | --- |
| [223 core](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/frozen-final.sha256) | `4aa5f5b60720eda01ab39c144459b8370eb9889c0e2b846e8d2c492bcdfdd8f8` |
| [9 creation](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/full-review.sha256) | `2fc5484cbab1164e744f527eea64ea54f1385eed868a1de288d75813b398fbbf` |
| [29 additional](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/additional-final.sha256) | `81581613fa752d8c63b5cfed1f170525090103ecf0d9c9c87dee1e7f392e6ae5` |
| [14 diagnostic](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/diagnostics-final.sha256) | `f518930627fab5f067f69cfd28e3d3ff27232baca1142a7d725acd0029e9a6e5` |
| [25 release build](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/release-replay/evidence.sha256) | `595fa1a787fea10a8037735afb3db2cae95e4c85afb792b3df2750dce9143f92` |
| [9 preparation, 2 platform, 16 OCI and the separate audit controls](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/fixtures-replay/evidence.sha256) | `a969593cb0c49c340173af627f1a997ac0215b8f788147132136f6a3942cdf04` |
| [Four traced repeats](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/images-replay/evidence.sha256) | `86274aa12c39edda057013d613e906f0f5920831c38becb0690904783cc48f98` |

The [four exact names](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/images-replay/images.log) are a subset of the 25. The approved `fixture.invalid/empty:offline` supplied the base. [Nine image records](/home/administrator/.local/state/epic13.L2V86rSb/last/final24/images-replay/layers.json) cover six linux-x64 and three linux-arm64 images and 18 application files. The reviewed probes also check command identity. NuGet auditing and warnings as errors stayed enabled. Isolated networking and an inherited listener denial guarded the replays. The SDK trace found zero IP binds or connections. The inert adapters and Git checks use local fixtures. These tests establish no remote registry behavior.

At closeout the ten original inputs, unchanged board, 13.18 decision and request, all prior receipts through 13.23 and direct Platform gitlinks matched the original measurements. The original 13.24 receipt was retained as the exact prefix. [Initial document inventory](/home/administrator/.local/state/epic13.L2V86rSb/initial.sha256) SHA-256 `8a1b8231fe2daadfe9c1f3d6a1da7f00bda641bfed86f53af32d7b00ce21dba1` and [reference list](/home/administrator/.local/state/epic13.L2V86rSb/gitlinks) `874f262d0cd0820ed61947ee4c9a19ca75d262c09021fd9c59320e875c7ccbbf`. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.
