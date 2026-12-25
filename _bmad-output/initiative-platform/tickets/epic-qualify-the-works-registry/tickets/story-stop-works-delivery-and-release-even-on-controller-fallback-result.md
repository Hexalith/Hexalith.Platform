---
title: "Stop Works delivery and release even on controller fallback"
ticket: 28
status: built
interactive: true
review: high
baseline_revision: "2cef30ece9b05fb739ea6e170c9d11e3dc027352"
---

# 13.28 · Works delivery and release stop

**Offline only.** The [CiCd successor](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools) denied Works before the module mint, including when it selected a controller from an older accepted ref. It refused stale grants again at invocation and write time. Works failed the report and the aggregate. Builds passed independently. The [workflow pin](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/.github/workflows/deliver.yml#L220) still selects a bootstrap that enabled Works in this replay. **Hosted enforcement remains unverified.** Neither this successor nor the recorded delivery is an approved transition or rollback target.

Works 1B, Builds 2B and CiCd 3B remain **WITHHELD**. `qualifying=false`, `publication=withheld`, `allowedActions=[]`. Keep 13.18 blocked, 13.13–13.17 held, 13.1 open, 13.2 HOLD, Step 5b NO-GO, Works 6.1 in progress and 6.2 held. No candidate, writer, qualification, parity or production credit. No operational authority changed.

## Exact inputs and handoff

Both isolated worktrees use `fix/registry-13-28-offline`. During the initial replay another process recorded the exact input changes as CiCd `95b2f74d569429dd49e681c6481af6226f4f9ec8` and the earlier result as Platform `4a23f6aa1408b672dc0d482e8bec3a80247730f2`. The latter changes only this result over Platform baseline tree `d653af9c82fa96f7f1dff9a4766c55e6b5632935`. CiCd commit `f24231ba24f3e2af060ffcc6e7c3c3eb5c151548` matches the reviewed 13-file tree and the four-file delta below. The local review grants no delivery or release authority.

| Local input | Revision | Tree |
| --- | --- | --- |
| Works delivery | `5e4a19748d4769f7cae10955adf38a780908adf3` | `a15c6bbe1cd65b8044121c3387e952a7b2136af3` |
| CiCd delivery | `70f79dd2e33f88eff201333cef294a8257030549` | `2eeec65e8d75e71b48a824cdd3c880d7ecc4e80f` |
| Builds v6.24.0 | `6c46e86d4660713d3091757a8eeaebfdf6d234c4` | `d23e68b3d8279c7656c3dc904edf8c747aa06401` |
| Historical CiCd repair fixture | `9c83133d8d4f6bec1876c7965251518ff514e713` | `9b39022646603c522936e6d29f8f4d71d0022449` |
| Literal bootstrap | `03d130f82366dec8ed70a21a14177ae55ea09ca1` | `5e3ffac0d2f8fd235b19e7077bdbf6815082cd8e` |

The [13.26 inventory](../review/13-26-final.md) matched all 15 files. Applying its verified patch in scratch reproduced `175bc427ac0671684f541d44f88b4e095add0593`. Both CiCd bases had identical tools, workflows, Works setup and templates. Only the seven applicable controller and policy deltas formed the starting point. The successor also covers poll scope, interrupted reports and per-module acceptance. No renderer or product files changed.

The [unsigned packet](../review/requests/cicd-release-request.json) matched all five file digests and all three withheld owner records. Offline request `66d4f25a8ad4a4f2a8748e68d9e8b28157f1c2edf028bbaaf5e81e3ea0af8569` and selection `bfec6581fe28337030a89f8bbd3ca90f8f84e80fe2eb1b6ee6f67860399646a6` remain historical comparison inputs. No protected field was filled.

The [original comparison](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/before-verified.log) reproduced all 237 checks and the exact CiCd tree `b168ab3e89a1f58d9f35ea4f5d2c231e62d6d358` at `95b2f74d`. The first inventory check expected unstaged files. After the concurrent commit the replay verified its parent and patch bytes and reconstructed the original comparison in scratch.

For 13.29 use **scratch tree `773e116301198a2605b9390e14d5c33bbf3207a2`**. Apply either the [complete 13-file patch](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after/cicd.patch) to `70f79dd2` or the [four-file review changes](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/overlay.patch) to `95b2f74d`. Their SHA-256 digests are `f5e26ce7c47a7ba0e8582041830814ab534933fe13492c9ef65c1c96fd44051d` and `75458d11e3144a8f803983cc962f7e2387b2ab5b6b72f355cbf047a8542f6979` respectively. The [13-file inventory](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after/cicd.sha256) has SHA-256 `0cffb5e76f53b0ad10d3cf4d2ac3aa889ee3095285c38f160ac5ec80bbe9d208`. This tree has no protected binding.

| Source | SHA-256 |
| --- | --- |
| Both original controllers, `tools/deliver.py` | `94fbe91d4ce5b18a43b52c945cd36b3b4a7090fb87127192f7e4c455e91c7df7` |
| Successor [controller](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/deliver.py) | `a1b46b2b590d3db0dcb72485b943064ce028b1435cc5be3a068f73390015f347` |
| Successor [bootstrap](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/delivery_bootstrap.py) | `5b2a9227795cdb453a216f58c104ba4dfe47e56f817c618f176d564d5dec6bdc` |
| Successor [delivery runtime](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/delivery_runtime.py) | `281a23add03fce6ac670a01ad95bcb279e062e0128ebb789f8d5355f6fcbb6d3` |
| Unchanged [fixture manifest](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/tests/fixtures/delivery-bootstrap.json) | `b139ab6223b45e1a5c7499f9db85f7ad754f5b59c6fc854cdb081dbfbcdd38ca` |
| Fixture bootstrap | `4432b135997e953c18d86e5ae249fb3fbe28514fcc75ca543847e4b1773b3beb` |
| Fixture runtime | `47d4df754552fd62d0723c819a5b8b0b6acaa71142c20bc80ab747ce22860da4` |
| Original App policy | `d730d96bbdf44c6847f3969b084bbc7a893ec25656f18b32660266e914969749` |
| Successor [App policy](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/app-workflow-policy.json) | `c528263375a36ddcbf2b4b035772f4b3ea2a46e4f71e244b322b3f32dc63b6ea` |

## Verification & AC Proof

Paths start in [CiCd tools](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools). T denotes [test_works_hold.py](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/tests/test_works_hold.py) and A denotes [test_nightly_acceptance.py](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/tests/test_nightly_acceptance.py). [Baseline](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/baseline-final.log), [history](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after/history.log), [transition](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after/transition.log), [interruption](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after-interrupt.log), [receipts](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after-receipt-context.log) and [verification](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after-verify-receipt.log) are sanitized local observations. History used real Git exports and selected controller initialization and finalization. Module transports, credentials, verdicts and run observations were inert.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Isolation | `delivery_bootstrap.py:143`, `nightly.py:324` | T:90, T:123, T:220, history | Controls kept their ordinals and permissions before and after the held slot. All 12 other modules processed in the no-ref simulation. Builds alone reached the recording dispatcher. |
| E13-REQ-06 — Bootstrap | `delivery_bootstrap.py:144,249` | T:51, baseline, history | Slot 13 changed from active to blank with a negative permit. Four spellings denied. No module mint. |
| E13-REQ-06 — Fallback | `delivery_bootstrap.py:173` | T:90, history | Global failure selected `9c83133d`. Neither stale permit nor missing setup forwarded Works to the selected controller. |
| E13-REQ-06 — Delivery | `deliver.py:150,180,265`, `delivery_runtime.py:530,541` | T:136, T:159, historical `TransitionHolds` | Both candidate and older accepted ref refused. Zero Works advances or pushes. |
| E13-REQ-06 — Dispatch | `nightly.py:239,343,412`, `nightly_runtime.py:229,494` | T:220, T:273, T:319, transition | Positive historical grant, retry and direct POST all stopped. No Works lookup or dispatch. |
| E13-REQ-06 — Drafts | `nightly.py:205,673`, `nightly_publish.py:75,217`, `nightly_runtime.py:516` | T:273, T:319, T:377, transition | No Works publication slot, helper call or PATCH. Verified prior publication and uncertainty remained visible after repeated refusal. |
| E13-REQ-06 — Reporting | `deliver.py:305`, `nightly.py:126,576`, `nightly_publish.py:295`, `nightly_acceptance.py:376,443,1120,1220,1298` | T:175, T:297, A:1013, A:1029, A:1061, A:1078, A:1087 | Works failed even after prior success or skip. Aggregate failed. Builds passed. Failed, pending, skipped and missing verdicts blocked acceptance. Even an explicit earlier pass produced a failed Works receipt. Case variants left the control independent. |
| E13-REQ-06 — Rollback | `delivery_runtime.py:68`, `nightly_runtime.py:769` | T:159, T:377, verification | Stop remained in force for both source orders. No safe target or owner bound. No authority to restore automatic parity. |
| INV-1 — Authority | `app-workflow-policy.json:3`, `nightly_delivery_wait.py:476` | `check_app_inventory.py`, T:341, verification | 7 workflows, 11 jobs, 87 mint steps. Only seven selector digests and descriptions changed. Offline digest match only. No permission or authority expansion. |
| INV-2 — Deployment | `delivery_runtime.py:530,541` | T:159, `git diff --cached --exit-code` in scratch for workflows, refs and rendered inputs | No change to deployment, writer, pins, workflows or switches. |
| INV-3 — Evidence | `nightly_runtime.py:762`, `delivery_runtime.py:48` | history, transition, verification | Retained input digests matched. Reports excluded inert secrets. Saved observations contain counts and identities only. |
| INV-4 — Ownership | `delivery_runtime.py:64` | `git diff --cached --name-only` against source inventory, Platform `git diff --name-only 2cef30ec` | CiCd changes cover tools, tests and the nightly guide. Platform carries the result. Works topology and EventStore enforcement untouched. |
| Ready Works slot | `delivery_bootstrap.py:144,249` | T:51, history with global true and false | Pinned bootstrap allowed Works in both cases. Successor denied Works and allowed slot 1. |
| Failed global validation | `delivery_bootstrap.py:173`, `deliver.py:265` | T:90, T:136, history | Old accepted identity retained. No Works module child, token request or ref change. |
| Central nightly selection | `nightly.py:217,412`, `nightly_publish.py:295` | T:220, T:245, T:297, transition | Builds-only recorded dispatch and polling. Works failed, Builds passed, aggregate failed. |
| Work already in flight | `delivery_runtime.py:74`, `nightly_runtime.py:769`, `nightly_delivery_wait.py:448` | T:175, T:245, T:341, T:377, transition | Old permits lost effect. Prior push, unchanged, no-ref, run, outcome and publication evidence survived. No draft resumption, repack or rollback. |

## Reproduction and limits

[Full offline run](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/after.log) · 240 methods across 12 suites or selections, zero skips. The 13 hold and 77 receipt methods include the new cases. The App inventory, observer, workflow, runtime, handoff and repository boundary checks ran on the successor. Seven frozen transition methods ran on the reconstructed 13.26 fixture with the successor controllers. The App checker matched seven workflows, eleven jobs and 87 mint steps. The [producer and reader comparison](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/alias-check.log) tested four recorded Works spellings against four requested spellings. All 16 selections refused Works without a Works read. The control and Builds passed. The original state stayed intact.

The [evidence manifest](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/evidence.sha256) has SHA-256 `1d9e6d4d6315cd79224234ea14c1d5d8362e1eebcd9c84a381a5645764ed0f57`.

```bash
set -eu
cd /home/administrator/.local/state/registry-13-28-replay.Cr1onRAg
sha256sum --quiet -c evidence.sha256
label="repeat-$(date -u +%Y%m%dT%H%M%SZ)"
bash replay baseline
for job in suites-receipt interrupt receipt-context verify-receipt check-coverage alias-check; do
    bash replay test "$PWD/$job" "$label"
done
```

[Replay](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/replay) uses `run-with-temp`, private network and mount namespaces, a no-listen guard, direct local objects, cached uv 0.11.16 and Python 3.12.13. Only the disposable index stages patches and computes trees. **NOT VERIFIED** includes hosted validation, workflow uv 0.13.7, suites that create Git commits and every operational or live effect. The offline replay used no remote access or real credentials. It performed no delivery, deployment, dispatch, publication, parity, writer, race or recovery XML operations.

## Review

**High review passed for offline use.** Four independent session-model reviewers checked control flow, cross-file interactions, test coverage and contracts. The fourth started when a reviewer slot became available. A fresh reviewer checked the complete change after repairs and found no further issues. No separate review target was configured. All five reviews covered their assignments. No findings were rejected.

- **Confirmed and fixed.** The reader rejected an entire report on upper- or lowercase Works prefixes. [Nine failures](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/red.log) reproduced the issue and a case-collision gap. The [corrected reader](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/tools/nightly_acceptance.py#L376) supports ASCII Works variants in the CLI and registry, preserves original observations, rejects ambiguous registries and keeps unrelated name and scan rules intact. [Focused checks](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/green.log) passed.
- **Confirmed and fixed.** Tests now require the later control's slot, permit and check output with no Works ref, use a valid ready document and observe zero validator calls, and model pending publication on completed non-ready outcomes. [Four scratch mutations](/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/coverage.log) failed as expected. The [guide](/home/administrator/projects/hexalith/cicd-registry-13-28-offline/docs/nightly.md#works-hold-in-the-offline-controller) records the exceptions for missing refs, historical success, reruns and token scope.
- **Protected work remains withheld.** Retain the current bootstrap fixture for the historical positive permit. If the owner later changes the protected pin, separate that regression from the new fixture and repeat both tests.

**Ruling** — Match only the held Works name across ASCII case variants. This keeps valid controls independently readable without broadening acceptance for other names. An ambiguous registry still rejects the entire report.

## Protected bindings for 13.29

Pass the inventory, controller pair, refusal logs and [open owner bindings](../review/requests/gaps.json) to the complete delivery review. The workflow retains its old pin. `reviewed_revision` still identifies `4206334e5edf7275bf03acd34387261f7923fc16`. Future protected review must bind the actual controller, bootstrap and runtime pair, workflow pin, matching fixtures, historical regression case and App policy to the reviewed successor. Verify independent delivery and nightly stops. Bind immutable renderer and delivery commits and trees, all seven enforcing positions, environment, evidence route, operator and rollback owner.

The recorded Works files match the four rendered files on `70f79dd2`. Automatic parity remains, six positions select v6.24.0 and package preparation is absent. Builds `53a5c9881adb6958b38c109dd7ff45f95f248aab` lies outside that tag. Keep the [Epic 13 enforcement gaps](../epic-qualify-the-works-registry.md#cicd-offline-follow-ups) open. Works still needs an applicable five-package policy and exclusion of older readers. Builds needs enforcement, trusted check identities and protected single-use transfer of original artifacts. Recompute the common scope after any change and require three current independent owner decisions.

Fence in-flight consumers, revoke stale authority and account for original bytes before any future transition. Escalate discrepancies to the owners. Keep the stop until a separate target proves every hold. No safe rollback target, switch operator or rollback owner has been established. No later story started.

## Code Review

### 2026-12-25

> **Code review complete.** 0 `decision-needed`, 2 `patch`, 0 `defer`, 1 rejected.

- **Scope:** Medium sharded review (`two-pass-tools`, `two-pass-tests`, `two-pass-docs`, `two-pass-seam`) over `/home/administrator/projects/hexalith/cicd-registry-13-28-offline` (`70f79dd2..f24231ba`, 13 files, +740/-57 LOC). Hosted workflow enforcement and pinned hosted bootstrap `03d130f8` remain unverified offline by design.
- [x] [Review][Patch] Pin `target_budget` exclusion of later held Works targets in `tools/tests/test_works_hold.py` [tools/nightly.py:553]
- [x] [Review][Patch] Pin `publication_failure` reset of unbound publication flags without a valid `runId` in `tools/tests/test_works_hold.py` [tools/nightly_runtime.py:773]

#### Rejected

- **REFUTED:** Result claim of 77 receipt methods (`story-stop-works-delivery-and-release-even-on-controller-fallback-result.md:75`) versus 78 defined methods in `tools/tests/test_nightly_acceptance.py` — disproved by `/home/administrator/.local/state/registry-13-28-replay.Cr1onRAg/suites-receipt:40-50` and `after.log:64`, which intentionally run the 77 non-Git-commit methods (excluding `DeliveryAndCheckpointTests.test_bad_builds_pin_produces_no_candidate_and_fails_the_checkpoint`, matching `NOT VERIFIED` on line 89).
