---
title: "Verify the proposed Works delivery without dispatch"
type: chore
ticket: 21
created: '2026-12-25'
status: built
baseline_revision: '068262f9be09673440c01917004329a2f98aab35'
route: full
route_source: auto
risk: high
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 0
context: [docs/implementation/story-13-18-release-approval-request.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-qualify-works-package-inputs-independently-of-the-race-result.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-record-joint-acceptance-of-the-works-registry-candidate.md, docs/implementation/story-13-18-release-decision.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-06, INV-1–INV-4

Current Works CI selects held parity. The 13.18 proposal leaves old release paths in place. Compare actual and proposed delivery, then challenge the real release resolver and parity validator with staged evidence in isolation. Give reviewers a reproducible refusal and a precise account of remaining gaps.

## Boundaries & constraints

**Always:** INV-1 preserve authority and production gates. INV-2 isolate direct-only copies under `run-with-temp`. INV-3 retain only sanitized evidence outside scratch. INV-4 use owner checks and preserve every existing worktree. Read the final 13.20 Works and Builds overlays without changing them.

**Never:** No active or generated delivery edits, shipping pins, switch changes, commits, pushes, network, services, dispatch, publication, live work, parity, race or recovery XML. Limit frozen fixture reconstruction to scratch. Leave 13.1 open, 13.2 on HOLD, Step 5b NO-GO. Stop before 13.23, resolution of 13.18 and 13.13.

## I/O & edge-case matrix

| ID | Scenario | Input / State | Expected behavior | Error handling |
|---|---|---|---|---|
| E13-REQ-01 | Delivery | Rehearsal and Platform Works selections | Reconcile local renders, workflow, config, action and gitlink bytes | Reject drift |
| E13-REQ-01 | Selection | Main manual default or explicit choice | Only package by default or named job explicitly | Flag unsafe aliases or filters |
| E13-REQ-06 | Triggers | PR, push, delivery, coordinator, schedule, manual CI, non-main, missing or invalid selector | Ordinary blocking CI preserved, no implicit qualification in proposal | Block unsafe transition |
| E13-REQ-06 | Enforcement | Old, mixed, rollback, draft, nightly, complete proposal | Trace preparation, release and publish before transition | Withhold every handoff |
| INV-1, INV-2 | Latest check | Skipped, relabelled, duplicate or superseded success | Resolver refuses | Zero release writes |
| INV-3, INV-4 | Evidence | Changed overlay, delivery, export, report or ledger | Verify exact digests and attempt | Refuse missing or mixed inputs |

</frozen-after-approval>

## Code Map

- `../cicd-registry-13-21/tools/render.py` provides pinned_contract and desired_tree. The isolated copy preserves the 13.18 proposal and test dependencies. Inspect nightly_runtime dispatch separately.
- `eng/prepare_registry_rehearsal.sh` reconstructs the frozen product. Final 13.20 Works supplies the package composite, manifest and validator. Builds supplies prepare_linux, works_staging and tests/works_release_fixture.Fixture.frozen.

## Tasks & Acceptance

- [x] `../cicd-registry-13-21/tools/works_package_qualification.py` and `tools/tests/test_works_package_qualification.py` compare v6.22.4 and v6.23.2, three-file and complete pin proposals, selectors, permissions, setup and transition matrix.
- [x] `eng/rehearse_works_package_inputs.sh` and offline helpers pin all copied inputs, prove the original inventory insufficient, stage independently and verify actual test discovery.
- [x] `eng/` join the exact report to resolver and validator refusals. Exercise latest attempts, job identity and both draft targets against an inert positive control.
- [x] This result and external evidence record checks, exact deltas, refusals, limitations and review.

**Acceptance criteria**

- E13-REQ-01 WHEN rendering qualification the verifier shall check read-only jobs, package isolation from secrets, Aspire and Dapr, and unchanged parity invocation.
- E13-REQ-06 IF package evidence reaches either gate the gate shall withhold credit. Preserve R1–R11, all 44 proofs, both callbacks, restart, four drained histories, exactly one passing race, six ordered state records, same-run hashes and complete rollback.

## Implementation Notes

**Offline 13.21 only. Delivery and release remain blocked.** Neither the current delivery nor the proposed move can preserve every gate. The evidence confers no parity, policy or readiness credit. The three-owner request remains unsigned and unsent. Protected production still requires push CI and full qualification on the exact current main commit. The November Works policy and the 13.18 decision still withhold publication before full qualification. `allowedActions=[]`, `qualifying=false`, `publication=withheld`. Keep 13.1 open, 13.2 on HOLD and Step 5b NO-GO. Stop here. The remaining order is 13.23 → resolve 13.18 explicitly → 13.13.

Used isolated local copies of Platform at the frontmatter revision and CiCd at `22d62df6ce9fc4a7816c70e97b8132be537571fe`. Works and Builds were read-only. The [canonical 13.20 handoff](../../../../../../platform/_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-stage-the-immutable-works-product-for-package-checks-result.md#reproduction-and-handoff-to-1321) on local Platform main supersedes the stub at this baseline. Observed result SHA-256 `8f7da98253357d0807e505c5383e894b15a7555ebcc51337b9477647cc1d14a5`. The rehearsal row identifies the Works and Builds base commits.

| 13.20 owner input | Changed files | Inventory SHA-256 | Patch SHA-256 |
| --- | --- | --- | --- |
| [Works](../../../../../../works-registry-13-20-final/) | 7 | `4f243b0a184dd65b2d8cf9c937912dd14c1ccc9967e8aaaa27159176a2829b78` | `bea7855a4cc5d569a674a13afe5f09b97152671c299057ff43b11899dfbf493f` |
| [Builds](../../../../../../builds-registry-13-20-final/) | 12 | `ceb90052fa8d458fe96cc3eb3a0394265505b938e81b334ded2b4025559f9d8b` | `7f3fe95ca6fb666cf18263a3c7f09201bae58418da0d56b705f6db533ef4a99a` |

## Plan Change Log

- At 08:29 UTC the final worktrees matched the first 17-file inventory. Owner changes during verification triggered the adapter's digest checks. A later 19-file inventory also changed during the suite. `bash eng/rehearse_works_package_inputs.sh` refused `digest drift verify-package-inputs.py` after 128 checks and retained no evidence. I pinned the subsequent canonical `p5fs2uPR` handoff after checking all 19 files and the Platform record. Six files changed from the preceding inventory. Earlier frozen patch replays are kept separate. The canonical worktree run before review passed with 21 refusals. The post-review evidence below replaces that result.
- The latest staging API rejected a non-bare CiCd repository with `local-objects` during Works discovery (58 tests, 35 failures and 2 errors). The corrected adapter supplies five private bare repositories with no object alternates. No owner assertion changed.
- In addition to both requested selections, three observed local snapshots are pinned. The later local Works main `fb4afb77b52a0571826e8eb9ea494cfef215bb98` had no diff from `c860e57e` in `.github`, the parity coordinator or gitlinks. Recompute any intended selection and dependencies before reconsideration. No remote state is inferred.

## Review Triage Log

- **Blocked for CiCd.** The current graph automatically selects held parity. The manual graph leaves case-insensitive aliases and, on the newest snapshot, loses required parity SDK setup. A manual move also changes parity's dependency context and parameter source. The composite command stays byte-identical.
- **Blocked for Builds and Works.** The published pins lack immutable package staging and enforcement on both release paths. The proposal supplies no hosted attempt registry, authenticated decision reader, operational preparation wiring, protected transport or accepted Builds pin. The isolated callback is local evidence only. Keep the delivery, switch, publishing environment and dispatches held.
- **Policy and dependencies.** The three protected decisions must cover the same immutable product, tree, versions, predecessors, dependencies, checks, proposed delivery, operator, rollback owner and scope. No approved pre-parity publication exception exists. Retain the Platform test reference and exclude older readers. Keep the 13.18 EventStore provenance and compatibility questions separate from this frozen fixture. Protected production requires push CI and full qualification on the exact current main commit. All subsequent actions remain separately held.
- **13.20 D2.** Keeping the reviewed composite unchanged binds `python3 -B` to the pending request. The proposed `python3 -IB` change alone produces `e7af2a3d01633f439f1f23b6b7caaab065e4a475614b57332632dbf95e168de5`. Rebinding is required for either that action or the real proposed qualification render. The frozen Works and Builds inputs remain read-only.
- **13.20 D3.** All ten archive digests differed across the owner's two equivalent-input rebuilds. Release packing and the diagnostic packer use different settings. `Github/lib/works_release.py` requires the five uploaded `.nupkg` byte hashes to equal the selected ones. Keep that hard stop. No reproducibility or binary equivalence claim follows.
- **13.20 D7.** Keep the nine inherited 13.19 files frozen. Builds still needs to address the stale upload metadata recheck, the swallowed `AttributeError` with the production `release_state.Api`, and outcome handling for malformed repositories or enabled no-op results. The local adapter uses one thread per attempt register. The owner's concurrency and child-cleanup deferrals also remain open for hosted use.

### Thorough inspection

The four reviewers examined the two-owner diff. The approved scope is offline comparison and refusal. It excludes activation and execution of a live transition.

| Finding | Verdict and route | Evidence |
| --- | --- | --- |
| Blind 1 · standalone discovery | medium · patch | `check_global.py:423–454` invokes every test script without `WORKS_ROOT`. The new class indexes that variable unconditionally. |
| Blind 2 · dependency lock | medium · patch | System Python reports jsonschema 4.19.2 while the existing script lock requires 4.26.0. Use the existing offline locked environment for the CiCd repeat and compare the bytes. |
| Blind 3 · unchecked verifier execution | false | The absent `WORKS_PRODUCT` parameter stops Bash before it invokes Python. The real execution requires the digest in the verified Works inventory and staging manifest. |
| Blind 4 · extra dispatch inputs | low · patch | Job checks and the aggregate delivery digest catch render drift. Standalone validation only checked the choice and left forwarded parameter defaults implicit. |
| Blind 5 · gitlink identity | false | `compare` verifies and reports the observed 160000 Git object. `pins` reads the corresponding perimeter tag. The proposal reports a null gitlink and null delivery. |
| Blind 6 · partial rollback | low · patch | The 128 combinations start after the three-file move. Record the eight subsets of that move separately, retaining the current and fully rolled-back graph. |
| Blind 7 · nested exports | medium · patch | The disposable inventories ignore submodules and ignored files. Inspect the intended direct checkout identities and unexpected ignored files in private copies. Preserve sparse source owners. |
| Blind 8 · original copy refusal | low · patch | Presence checks establish that original copies lack two APIs and the manifest. Exercise the missing manifest loader in its own scratch copy to pin the refusal. |
| Blind 9 · transfer recheck | false | Executed `test_works_revalidates_current_proof_and_actual_artifact_at_handoff` and `test_works_rechecks_issuance_and_expiry_after_artifact_read` change the report, delivery and attempt during handoff. |
| Blind 10 · ordering | low · patch | Existing cases cover later issuance and a retry of an older run. Isolate a fresh run at attempt one and a retry of the same run. |
| Blind 11 · final check | medium · patch | The final shell verification followed the output inventory. Move it before accepting any external evidence. |
| Edge 1 · SDK identity | low · reject | The local prerequisite is an installed 11.0.100 with current audited cache. `works_staging.execute` checks the version. No vendor binary attestation is claimed. Hashing every host SDK file lacks an approved comparison manifest and is outside this offline source inventory. |
| Edge 2 · stale discovery | medium · patch | The suite name inventory could change after discovery and before retention. Bind its exact serialized bytes. |
| Edge 3 · final owner verification | medium · patch | A late refusal could leave a checksum file after a failed command. Accept the inventory only after owner checks. |
| Gap 1 · standalone runner | medium · patch | Provide fixture assertions under ordinary CiCd discovery and keep full owner selection mandatory in the joined run. |
| Gap 2 · secret mutation | low · patch | Replacing the job name removes a second required key. Add the secret without removing the job name. |
| Gap 3 · suite substitution | medium · patch | The retention loop reads unchecked scratch bytes. Verify the discovery digest and exercise substitution before writing. |
| Gap 4 · changed destination | low · patch | The independent export controls cover byte changes. Include a lock-only change in the adapter itself to catch regression when the external probe is absent. |
| Alignment 1 · hosted selection | false | The ticket requests rendered job inspection with no hosted execution. Hosted preparation and case aliases are documented blockers. |
| Alignment 2 · parity SDK | false | The command stays identical. The test exposes the separate loss of prerequisites and blocks the move. No delivered bytes are changed. |
| Alignment 3 · release simulation | false | The transition table classifies pin states. Published resolver probes and the frozen overlay exercise executable comparisons separately. An unissued tag cannot be executed as an accepted delivery. |
| Alignment 4 · parity depth | false | The canonical validator correctly stops at the first unsatisfied profile condition. Deeper proofs remain mandatory and cannot be fabricated to advance validation. |

### Review verification

All four reviews completed. The changes above were verified on fresh copies. No new review item was deferred. The pre-existing 13.19 and 13.20 findings stay with their owners. No review finding authorizes transition, dispatch or release.

- The pre-review locked command `uv run --offline --locked --script --python /usr/bin/python3 tools/tests/test_works_package_qualification.py -v` reproduced `KeyError: 'WORKS_ROOT'` with no export. The corrected standalone suite passed both fixture cases. Supplying the export selected all eight joined cases. The original render also matched byte-for-byte when repeated under the locked interpreter. A focused negative control rejected the system version mismatch.
- The final joined check uses the locked dependencies and refuses changes to declared dispatch inputs and additional secret bindings. Separate file and pin tables cover partial rollback. The release controls now isolate same-run and new-run supersession.
- Retained suite bytes must match discovery. The adapter challenges copied lock and inventory substitutions in scratch, checks the original loader refusal and verifies private references and owners before retaining the results. The SDK version and cached audit inputs were checked. No independent attestation of the installed SDK binaries is implied.

## Design Notes

### Delivery and trigger comparison

[CiCd comparison](../../../../../../cicd-registry-13-21/tools/works_package_qualification.py) loads each delivery's own `tools/render.py`, templates, setup and pinned contract. It requires the complete current tree to equal CiCd's rendered files and perimeter, and compares the delivered workflow, configuration and Dependabot bytes with Works. The [delivery inventory](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/delivery.json) gives every current, three-file and complete SHA-256, named trigger, action, preparation and gitlink. The delivery column identifies the local rendered baseline independently of the Works CiCd gitlink.

| Snapshot | Works | CiCd delivery | Builds tag and gitlink |
| --- | --- | --- | --- |
| Rehearsal coordinator | `f52027da10aa4ae0c4f3f605bd77339b50854c4d` | `22d62df6ce9fc4a7816c70e97b8132be537571fe` | v6.22.4 `27a6f6b1123fdc961388b149a0145ffa406a9f97` |
| Platform `068262f9` gitlink | `fdc43f6eb20511125ce63eb124f1a85d920a2f6a` | `fc047cf3ecef89418838b367e7134e8e7d57abb5` | v6.23.2 `7077a301e6156e21f0f5fdf74d9cc3c6e8a2ac73` |
| Earlier local main | `059477054de9b79d010e53be196323cf1a8748d9` | `6e9428f4aea445ff46625b83280517d0bacf918a` | v6.23.3 `d9c91e14376677edf7483a9b085b383963930d4f` |
| Local main | `7ded439d6445e73a4a263a2a0aae7afe163e6b5a` | `6e9428f4aea445ff46625b83280517d0bacf918a` | v6.23.3 `d9c91e14376677edf7483a9b085b383963930d4f` |
| Later local origin/main observation | `c860e57e0fe830469acb0db7a5a5245849ebaaca` | `3dbeee98c2fa4b846906f6ad9d54a60446a03431` | v6.23.3 `d9c91e14376677edf7483a9b085b383963930d4f` |

- **Three files.** Only `.github/hexalith-ci.json`, `.github/workflows/ci.yml` and new `.github/workflows/qualification.yml` differ. Both manual jobs use the existing Builds tag. `release.yml` and the gitlink remain unchanged. The package composite is a separate Works overlay at `.github/actions/package-inputs/action.yml`, SHA-256 `e64a4f8e1b0067973b0a5a7fec3650dcac98e8d32e15206e00897a04087d080c`.
- **Complete illustrative change.** The illustrative `v999.0.0` tag replaces only the tag on the original contract in memory. All seven pin positions move together — shared CI, both preparations, configuration, perimeter gitlink tag, reusable release workflow and publish action. This additionally changes `.github/workflows/release.yml` and `Hexalith.Works.perimeter.json`. No real target SHA, new contract, accepted delivery or tag exists for this proposal. Dependabot and existing actions remain unchanged.
- **Parity.** The `./.github/actions/platform-parity` composite (`83b29524bf654025ce4260f0ab1917272b406750621a9212dfb7c2c559fcf8a2`) still calls `python3 scripts/verify-platform-parity-ci.py --artifacts-path "$RUNNER_TEMP/works-platform-parity"` (coordinator `17b79e99572c9410beaaca42b8bebe0e91d53f394fc2510f034f75e64f80b5e8`). Moving it removes `needs: ci`, reads dispatch parameters and keeps the 180-minute Aspire and Dapr setup. At `3dbeee98`, `tools/render.py:677–680` requires `trigger == "ci"`, so the move also drops the isolated SDK 11.0.100 install, checkout and scratch SDK verification, and `DOTNET_ROOT_X64`. This regression blocks the move.

| Event or selector | Current | Proposed |
| --- | --- | --- |
| PR to main, push to main, delivery-only or coordinator-only push, manual `ci.yml` | Shared CI then automatic `custom-platform-parity` after success, with no path exemption | Same blocking CI, no qualification |
| Schedule | No module CI or qualification | No automatic qualification |
| Main manual qualification with declared default or explicit `package-inputs` | Workflow absent | Only `custom-package-inputs` |
| Explicit `platform-parity` on main | Workflow absent | Only `custom-platform-parity`, still held |
| Topic branch, tag, missing effective choice, blank or invalid job | Workflow absent | Neither job |
| `refs/heads/Main`, `PACKAGE-INPUTS`, `PLATFORM-PARITY` | Workflow absent | Blocked. The offline case-insensitive model of `==` and `contains` matches these aliases. Hosted input acceptance was not tested |

Ordinary CI preserves its job timeout, registry pull secrets, `actions: write` and `contents: write`. Qualification has workflow `permissions: {}`, two independent jobs with only `contents: read`, and no inherited secret inputs. The package job uses `ubuntu-latest`, 30 minutes, only `job-name` in preparation, registry disabled and explicit Aspire and Dapr overrides to false. Its composite has no secret or parity dependency. The Linux prepare action still performs checkout and normal module setup. Its job overrides feed the stage outputs, with no package transport in the published pin. The composite alone refuses a missing isolated product. This is a review of rendered access and local preparation, with no hosted runner or permission grant.

### Release paths and rollback

| Path | Local observation | Required block |
| --- | --- | --- |
| Published compute and preparation | All three Builds tags have identical Linux preparation, resolver, release workflow and publish action bytes. `Github/prepare/prepare_linux.py` applies job setup, builds and classifies. It never connects the private per-attempt product to the hosted package action. | Enforce the binding from preparation through collection before enabling any new invocation. |
| Create | `Github/lib/release_state.py` checks main, the accepted delivery and, when enabled, the latest eligible push or manual CI run for the exact SHA. A green workflow can contain a skipped required job. | Ordinary CI cannot prove the identity, latest attempt or result of `custom-package-inputs`. |
| Complete a marked draft | The old resolver selects the original target and skips the create comparison and green CI gate. The release workflow can authenticate and process that draft without new version and build jobs. | Block both draft targets, including on manual and central dispatch. |
| Publish | The reusable workflow's outcome can return `publish=true`. The caller then invokes `Github/publish` in `hexalith-release` with write and identity permissions. | Require independent enforcement through completion, outcome and publisher. A create-only change leaves gaps. |
| CiCd nightly | `nightly.yml` at 02:17 UTC or manual main runs the separate release controller. `tools/nightly.py` supplies `delivered-sha`. `tools/nightly_runtime.py` targets `release.yml` on main independently of qualification. | Moving a CI job cannot gate this dispatcher or a direct manual release. |
| Three-file, mixed, complete and rollback | All 128 combinations of the seven pins are blocked, including 126 mixed states. The eight subsets of the original three-file move are also blocked, including six partial deliveries. Partial rollback reopens the corresponding old path. Full rollback also restores automatic parity. The complete illustration has no issued Builds enforcement. | Hold release, pending drafts, dispatch and delivery before transition or rollback. Reconcile all pins, attempts, controls and approvals together before reconsideration. |

At each published pin, `Github/prepare/action.yml:106` checks out the selected coordinator. `Github/prepare/prepare_linux.py:20–58` applies job overrides without staging the independent product. `Github/lib/release_state.py:388–411` conditions both accepted-delivery comparison and green CI on create. `.github/workflows/release.yml:176–278` separates version/build from draft/outcome. The Works caller's `.github/workflows/release.yml:27–32` controls the privileged publication handoff. Transition states are blocked classifications, not executions of unpublished versions.

The [published resolver probe](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/pinned-resolvers.sh) exercised the real tagged `release_state.resolve` in eight local combinations, including the three historical Works selections from the approval request and decision. All API responses were inert and all outputs went to memory. Of [64 observations](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/pinned-resolvers.jsonl), 16 unsuccessful CI controls refused create and 16 green CI controls selected create without a package check. All 32 marked drafts selected completion with no CI or accepted-delivery read, for both current and older targets across manual and nightly input shapes. This tests selection only. No draft was created, authenticated, completed or published.

### Staged evidence and withheld decisions

The [adapter](../../../../../eng/rehearse_works_package_inputs.sh) verifies source and copied inventories before running owner checks and again after use. It reproduces the five original Works and Builds files from the 13.18 adapter separately. Those Works and Builds files lack `scripts/tests/works-package-inputs.json`, `prepare_works_package_inputs` and `WorksWithheld`. The [export helper](../../../../../eng/works_package_exports.py) requires reviewed bases and complete changed-file inventories. The adapter also checks import paths and source digests for the loaded Builds modules.

- Scratch-only 13.11 reconstruction checks patch `ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0`, frozen product `dd9e418155152473615bfa30c990529276ba56f0` and tree `5b26cffe51ce5cbe212add033bb6662989817dec`. The initial checkout is removed. Builds stages from private bare object stores. The coordinator stays at `f52027da` and the accepted delivery at `22d62df6`.
- The pending request `ab9eea0ad86a880fb264b619376de4b9e3186d46d59d53653ad416be04a403d3` has no issued attempts, approvals or report at staging. Its proposal is inert. Canonical input digests are `9d59efd2326b825ddbcac294233e2e1b9e411576fe52de3cf86eaff167d388f5` for the refreshed handoff and `3218151cb27f94405a71a70fb05dc0632584f1b49b947f215127da37eca929df` for the archive. The current Builds executor validates and runs the pinned step. Only the archived API needs an external execution callback.
- The [refusal checks](../../../../../eng/works_package_refusals.py) give the frozen resolver the exact diagnostic bytes with matching report references in inert reader data. Synthetic version 2.2.2 above v2.2.1 remains a separate positive comparison before and after the simulated upload. Diagnostic version 99.0.1 cannot satisfy the release proof schema. Neither version is reserved.
- The [future Works contract](story-record-joint-acceptance-of-the-works-registry-candidate.md#downstream-contract-for-works-only) still requires R1–R11 and all 44 proofs, both SDK callbacks in one process, distinct processes across restart, both leases, all four histories drained, Registry rebuild and replay of both parents. Require exactly one passing `TwoParentsRaceThroughRegistryAndPersistOneChildAndAttachedEdge`, one fenced reservation and authorization, a single winner with its child, attachment, spawn and wait, and a durable loser with neither spawn nor wait. Check the same run's XML and states against its ledger hashes. Compare heads, owner and fence through `registry-before-restart`, `registry-race-after-restart`, `registry-exact-retries`, `registry-fresh-pair`, `registry-consumed-authorization-denied` and `registry-ordinary-denials` exactly once in order. Complete fleet rollback remains required. No parity run, race or recovery XML was produced.

## Verification

Run `python3 -B tools/tests/test_works_package_qualification.py -v` with the Works export and `bash eng/rehearse_works_package_inputs.sh` in a separate fresh Platform copy under network isolation. Require exact discovery and zero skips. Inspect both owner diffs and source inventories after the run.

### Reproduction

Run in `platform-registry-13-21` with the locally prepared locked CiCd interpreter (the example is this host's offline cache path), local SDK 11.0.100, pinned packages, fresh cached audit pages and SDK audit marker, Linux namespaces and Python dependencies for the owner suites. The following verifies the final worktrees. Any changed owner file requires fresh selection. The two optional historical controls use `REPLAY_HANDOFF=archive` and `REPLAY_HANDOFF=reviewed` with their own pinned patch sets. Each run requires a fresh external directory. No cache refresh or fallback.

```bash
set -eu
unset GH_TOKEN GITHUB_TOKEN HANDOFF REPLAY_HANDOFF
export CICD_PYTHON="$HOME/.cache/uv/archive-v0/wnboKW-SH9uyICir/bin/python3"
export OWNERS=$(realpath ..) EVIDENCE="$(mktemp -d "$HOME/.local/state/registry-13-21.XXXXXXXX")"
echo "$EVIDENCE"
TMPDIR=/dev/shm run-with-temp unshare -Urn bash -eu -c '
    export GIT_CONFIG_GLOBAL=/dev/null GIT_CONFIG_NOSYSTEM=1 GIT_ALLOW_PROTOCOL=file GIT_NO_LAZY_FETCH=1
    platform="$TMPDIR/platform"
    git -c submodule.recurse=false clone -qn --shared -- "$PWD" "$platform"
    git -C "$platform" sparse-checkout set --no-cone "/*" "!/_bmad-output/"
    git -C "$platform" -c submodule.recurse=false checkout -q --detach 068262f9be09673440c01917004329a2f98aab35
    cp eng/rehearse_works_package_inputs.sh eng/works_package_*.py "$platform/eng/"
    cd "$platform"
    bash eng/rehearse_works_package_inputs.sh
'
(cd "$EVIDENCE" && sha256sum -c results.sha256)
```

[Suite runner](../../../../../eng/works_package_checks.py) verifies the exact test name set and count, each successful result, the unittest total and final `OK`. [CiCd tests](../../../../../../cicd-registry-13-21/tools/tests/test_works_package_qualification.py) have a real Works export. Builds scope is the complete listener-free `ReleaseStateTests` class and current staging file. HTTP listener suites are out of scope. Works uses its own `STAGING_RESULTS` fixture mode to avoid recovery XML. The required product case inventory is unchanged.

### Independent controls

- The [source inventory](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/sources/sources.sha256) binds Platform patch `0e48096114784af838c8d734b5fbc3dd9624492c8eddca5715fe3a47160de0fe` and CiCd patch `20980325a85d02ada2bf289093c8f021a965ca8473b1e00cb875f526bd88f101`. Fresh copies passed `git apply --check --whitespace=error`, application, all seven source hashes, shell syntax, Python compilation, Ruff and `git diff --check`. The result is separate.
- The [independent export test](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/verify-exports.sh) ran the eight CiCd tests on a different export. All 27 changes were [refused](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/exports.txt) across Works, Builds and CiCd, including missing, altered, linked and extra files, ignored files, altered direct revisions, hidden index entries and absent paths marked skip-worktree. Two initial probes needed corrections to first remove an existing file and to model Git clearing the skip flag for a present sparse file.
- The original and intermediate frozen-patch controls independently passed 114 and 128 checks respectively, each with a separate 919-case package run and 21 resolver refusals. The [original inventory](../../../../../../../../.local/state/registry-13-21.2GhVJFN2/results.sha256) and [intermediate inventory](../../../../../../../../.local/state/registry-13-21.V46IXSWs/results.sha256) predate the final bare-store adapter. Neither is used to qualify the final inputs.
- All reconstruction and test histories, including re-materialization of the pre-existing frozen Git object, were confined to disposable jobs. No staging or commits in owner repositories, pushes, live work, services, dispatch or publication. Existing local references supplied the pinned EventStore object `25f11e44`. No dependency refresh or audit exception.

### Owner checks and refusal evidence

Both ticket commands exited 0 in fresh isolated copies. [Final discovery](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/suites.json) verified all 128 checks and zero skips. The separate CiCd run repeated eight of these. Two additional standalone CiCd tests ran without a Works export. Counts exclude historical controls.

| Command in private export | Passed |
| --- | ---: |
| CiCd `python3 -B tools/tests/test_works_package_qualification.py -v` | 8 |
| Builds `python3 -B -m unittest discover -s Github/lib/tests -p test_release_state.py -k ReleaseStateTests -v` | 53 |
| Builds `python3 -B -m unittest discover -s Github/lib/tests -p test_works_staging.py -v` | 9 |
| Works `python3 -B -m unittest discover -s scripts/tests -p test_platform_parity_ci.py -v` | 44 + 14 |

**Matrix coverage** — each named case was discovered and passed in the final run.

| Scenario | Tests |
| --- | --- |
| Delivery | `test_selection_drift_refused`, `test_manual_move_drops_isolated_parity_sdk` |
| Selection | `test_proposal_has_no_automatic_dispatch_of_held_work`, `test_exported_actions_select_independent_entry_points` |
| Triggers | `test_delivery_is_held_even_for_coordinator_only_push`, `test_reject_filters_mixed_pins_secrets_and_privilege` |
| Enforcement | `test_central_nightly_targets_release_only`, `test_every_transition_is_blocked`, `test_works_marks_both_draft_targets_ineligible_even_on_nightly_dispatch` |
| Latest check | `test_works_latest_issued_attempt_overrides_previous_green_in_any_order`, `test_works_rejects_workflow_only_parity_local_and_mixed_job_proof` |
| Evidence | `test_prepare_package_inputs`, `test_refuse_dirty_hidden_swapped_and_reused_stage_before_launch`, `test_receive_rejects_forged_envelope_even_with_matching_receipt_digest`, `test_works_refuses_old_delivery_changed_tree_and_perimeter_drift` |

The [final attempt](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/report.json) `a3d7f910-e955-4f7e-9a79-be3ecda40ae7` passed the 919-case unit inventory with zero skips, five primary packages, five symbol archives, five independent package-only consumers, eleven restore graphs and five active restore-audit hashes. The unit name digest is `ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c`. Works and Builds independently checked 919 unique IDs in each attempt. Their aggregate ID digests varied across attempts. All ten archive hashes differed from each retained 13.20 run. No cross-run ID or binary equivalence is inferred.

| Evidence | SHA-256 |
| --- | --- |
| [Delivery comparison](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/delivery.json) | `434475113a3e79ecd0f650d4ac162eb268769cb32cd73bae82d3ff347a422226` |
| [Report](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/report.json) | `e1115c4ea0ed2f2c6dcf2b115cfcfe38ffde4d6960bea0b17cb01bef36f0e4eb` |
| [Ledger](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/release-artifacts.sha256) | `3148cf0a249544b2e86e123a1ff0298012c5368b020a12d4fa1352954b906d46` |
| [Results inventory](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/results.sha256) | `b0d17aa5a97651e47cc32211817869324b505863beda2c478f3eb35e24418fa4` |

- [Source exports](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/owners.json) matched all 19 files and the three CiCd files. Both 13.20 patches replayed cleanly and matched the live read-only file digests. The nine 13.19 files matched both their original inventory and combined SHA-256 `f0063ce485b7a34c0307d6b88759c3899c12401dfd36e1a971fb412a2707d73b`.
- Staging rejected missing or changed report bytes, an altered ledger, absent archives, a stale attempt and reuse of the receipt. The reviewed resolver withheld all outputs on [27 cases](../../../../../../../../.local/state/registry-13-21.Z8oWJMZb/refusals.json). These cover the exact diagnostic, empty and substituted reports, skipped and parity-labelled successes, wrong or absent check identity, duplicate checks and attempts, pending, cancelled and failed newer issuances, reruns of the same run and a newer run at attempt one, incorrect report or selector, stale delivery, unbound action or render and manual and nightly drafts at both targets. The synthetic comparison matched before and after the simulated upload while withholding output. No simulated draft changed.
- The canonical `require_complete_gate` read the same package report as a ledger. It refused with `Canonical gate did not use the Release/package CI profile`. No parity invocation, recovery XML, live test or Registry race took place.
- `sha256sum -c results.sha256` validated all six final files. Use the [independent evidence checker](../../../../../../../../.local/state/registry-13-21.wnkOBkwv/bundle/check-evidence.py) with the retained comparison data. Do not mix ledgers or use a package pass to authorize any action.
