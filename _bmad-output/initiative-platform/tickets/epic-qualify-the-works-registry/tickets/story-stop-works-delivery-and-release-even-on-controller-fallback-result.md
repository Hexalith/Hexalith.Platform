---
title: "Stop Works delivery and release even on controller fallback"
ticket: 28
status: built
interactive: true
review: high
baseline_revision: "2cef30ece9b05fb739ea6e170c9d11e3dc027352"
---

# 13.28 · Works delivery and release stop

**Offline only.** The [CiCd successor](/home/administrator/projects/hexalith/cicd-registry-13-28/tools) denied Works before the module mint, including when it selected a controller from an older accepted ref. It refused stale grants again at invocation and write time. Works failed the report and the aggregate. Builds passed independently. The [workflow pin](/home/administrator/projects/hexalith/cicd-registry-13-28/.github/workflows/deliver.yml#L220) still selects a bootstrap that enabled Works in this replay. **Hosted enforcement remains unverified.** Neither this successor nor the recorded delivery is an approved transition or rollback target.

Works 1B, Builds 2B and CiCd 3B remain **WITHHELD**. `qualifying=false`, `publication=withheld`, `allowedActions=[]`. Keep 13.18 blocked, 13.13–13.17 held, 13.1 open, 13.2 HOLD, Step 5b NO-GO, Works 6.1 in progress and 6.2 held. No candidate, writer, qualification, parity or production credit. No operational authority changed.

## Exact inputs and handoff

The isolated Platform and CiCd worktrees use separate local branches named `fix/registry-13-28`. Platform adds only this result to baseline tree `d653af9c82fa96f7f1dff9a4766c55e6b5632935`. The user authorized local commits after offline verification.

| Local input | Revision | Tree |
| --- | --- | --- |
| Works delivery | `5e4a19748d4769f7cae10955adf38a780908adf3` | `a15c6bbe1cd65b8044121c3387e952a7b2136af3` |
| CiCd delivery | `70f79dd2e33f88eff201333cef294a8257030549` | `2eeec65e8d75e71b48a824cdd3c880d7ecc4e80f` |
| Builds v6.24.0 | `6c46e86d4660713d3091757a8eeaebfdf6d234c4` | `d23e68b3d8279c7656c3dc904edf8c747aa06401` |
| Historical CiCd repair fixture | `9c83133d8d4f6bec1876c7965251518ff514e713` | `9b39022646603c522936e6d29f8f4d71d0022449` |
| Literal bootstrap | `03d130f82366dec8ed70a21a14177ae55ea09ca1` | `5e3ffac0d2f8fd235b19e7077bdbf6815082cd8e` |

The [13.26 inventory](../review/13-26-final.md) matched all 15 files. Applying its verified patch in scratch reproduced `175bc427ac0671684f541d44f88b4e095add0593`. Both CiCd bases had identical tools, workflows, Works setup and templates. Only the seven applicable controller and policy deltas formed the starting point. The successor also covers poll scope, interrupted reports and per-module acceptance. No renderer or product files changed.

The [unsigned packet](../review/requests/cicd-release-request.json) matched all five file digests and all three withheld owner records. Offline request `66d4f25a8ad4a4f2a8748e68d9e8b28157f1c2edf028bbaaf5e81e3ea0af8569` and selection `bfec6581fe28337030a89f8bbd3ca90f8f84e80fe2eb1b6ee6f67860399646a6` remain historical comparison inputs. No protected field was filled.

The [13-file patch](/home/administrator/.local/state/registry-13-28.UwFFiYtT/check5/cicd.patch) has SHA-256 `5b8aca1b39a19ec01c33a9abea379ab27d86fbb47d040655c3f4e9db7a38228c`. Applying it to the recorded CiCd delivery reproduced scratch tree `b168ab3e89a1f58d9f35ea4f5d2c231e62d6d358`. The [complete source inventory](/home/administrator/.local/state/registry-13-28.UwFFiYtT/check5/cicd.sha256) has SHA-256 `50a3b7138420513d3b79894e46431966dec9008e2e1df5827b641e3844b2ad11`. Local CiCd commit `95b2f74d569429dd49e681c6481af6226f4f9ec8` matches the reviewed tree and patch exactly. It has no protected binding.

| Source | SHA-256 |
| --- | --- |
| Both original controllers, `tools/deliver.py` | `94fbe91d4ce5b18a43b52c945cd36b3b4a7090fb87127192f7e4c455e91c7df7` |
| Successor [controller](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/deliver.py) | `a1b46b2b590d3db0dcb72485b943064ce028b1435cc5be3a068f73390015f347` |
| Successor [bootstrap](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/delivery_bootstrap.py) | `5b2a9227795cdb453a216f58c104ba4dfe47e56f817c618f176d564d5dec6bdc` |
| Successor [delivery runtime](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/delivery_runtime.py) | `281a23add03fce6ac670a01ad95bcb279e062e0128ebb789f8d5355f6fcbb6d3` |
| Unchanged [fixture manifest](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/tests/fixtures/delivery-bootstrap.json) | `b139ab6223b45e1a5c7499f9db85f7ad754f5b59c6fc854cdb081dbfbcdd38ca` |
| Fixture bootstrap | `4432b135997e953c18d86e5ae249fb3fbe28514fcc75ca543847e4b1773b3beb` |
| Fixture runtime | `47d4df754552fd62d0723c819a5b8b0b6acaa71142c20bc80ab747ce22860da4` |
| Original App policy | `d730d96bbdf44c6847f3969b084bbc7a893ec25656f18b32660266e914969749` |
| Successor [App policy](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/app-workflow-policy.json) | `c528263375a36ddcbf2b4b035772f4b3ea2a46e4f71e244b322b3f32dc63b6ea` |

## Verification & AC Proof

Paths below start in [CiCd tools](/home/administrator/projects/hexalith/cicd-registry-13-28/tools). `T` denotes [tests/test_works_hold.py](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/tests/test_works_hold.py). [Baseline](/home/administrator/.local/state/registry-13-28.UwFFiYtT/baseline.log), [history](/home/administrator/.local/state/registry-13-28.UwFFiYtT/check5/history.log), [transition](/home/administrator/.local/state/registry-13-28.UwFFiYtT/check5/transition.log) and [verification](/home/administrator/.local/state/registry-13-28.UwFFiYtT/verify5.log) are sanitized local observations. History used the real Git export and selected controller initialization and finalization. The module transports, credentials, verdicts and run observations were inert.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Isolation | `delivery_bootstrap.py:143`, `nightly.py:324` | T:74, T:204, history | Control kept its ordinal and ran. All 12 other modules processed in the no-ref simulation. Builds alone reached the recording dispatcher. |
| E13-REQ-06 — Bootstrap | `delivery_bootstrap.py:144,249` | T:51, baseline, history | Slot 13 changed from active to blank with a negative permit. Four spellings denied. No module mint. |
| E13-REQ-06 — Fallback | `delivery_bootstrap.py:173` | T:74, history | Global failure selected `9c83133d`. Neither stale permit nor missing setup forwarded Works to the selected controller. |
| E13-REQ-06 — Delivery | `deliver.py:150,180,265`, `delivery_runtime.py:530,541` | T:120, T:143, historical `TransitionHolds` | Both candidate and older accepted ref refused. Zero Works advances or pushes. |
| E13-REQ-06 — Dispatch | `nightly.py:239,343,412`, `nightly_runtime.py:229,494` | T:204, T:257, T:298, transition | Positive historical grant, retry and direct POST all stopped. No Works lookup or dispatch. |
| E13-REQ-06 — Drafts | `nightly.py:205,673`, `nightly_publish.py:75,217`, `nightly_runtime.py:516` | T:257, T:298, T:356, transition | No Works publication slot, helper call or PATCH. Verified prior publication and uncertainty remained visible after repeated refusal. |
| E13-REQ-06 — Reporting | `deliver.py:305`, `nightly.py:126,576`, `nightly_publish.py:295`, `nightly_acceptance.py:440,1114` | T:159, T:278, `tests/test_nightly_acceptance.py:1013,1029,1061` | Works failed even after prior success or skip. Aggregate failed. Builds passed. Failed, pending, skipped and missing verdicts blocked acceptance. Even an earlier explicit Works pass produced a failed receipt. |
| E13-REQ-06 — Rollback | `delivery_runtime.py:68`, `nightly_runtime.py:769` | T:143, T:356, verification | Stop remained in force for both source orders. No safe target or owner bound. No authority to restore automatic parity. |
| INV-1 — Authority | `app-workflow-policy.json:3`, `nightly_delivery_wait.py:476` | `check_app_inventory.py`, T:320, verification | 7 workflows, 11 jobs, 87 mint steps. Only seven selector digests and descriptions changed. No permission or authority expansion. |
| INV-2 — Deployment | `delivery_runtime.py:530,541` | T:143, `git diff --cached --exit-code` in scratch for workflows, refs and rendered inputs | No change to deployment, writer, pins, workflows or switches. |
| INV-3 — Evidence | `nightly_runtime.py:762`, `delivery_runtime.py:48` | history, transition, verification | Retained input digests matched. Reports excluded inert secrets. Saved observations contain counts and identities only. |
| INV-4 — Ownership | `delivery_runtime.py:64` | `git diff --cached --name-only` against source inventory, Platform `git diff --exit-code HEAD` | CiCd changes cover tools, tests and the nightly guide. Platform carries the result. Works topology and EventStore enforcement untouched. |
| Ready Works slot | `delivery_bootstrap.py:144,249` | T:51, history with global true and false | Pinned bootstrap allowed Works in both cases. Successor denied Works and allowed slot 1. |
| Failed global validation | `delivery_bootstrap.py:173`, `deliver.py:265` | T:74, T:120, history | Old accepted identity retained. No Works module child, token request or ref change. |
| Central nightly selection | `nightly.py:217,412`, `nightly_publish.py:295` | T:204, T:229, T:278, transition | Builds-only recorded dispatch and polling. Works failed, Builds passed, aggregate failed. |
| Work already in flight | `delivery_runtime.py:74`, `nightly_runtime.py:769`, `nightly_delivery_wait.py:448` | T:159, T:229, T:320, T:356, transition | Old permits lost effect. Prior push, unchanged, no-ref, run, outcome and publication evidence survived. No draft resumption, repack or rollback. |

## Reproduction and limits

[Suite log](/home/administrator/.local/state/registry-13-28.UwFFiYtT/check5.log) · **237 passed, zero skipped**, exit 0. The suite ran 12 hold tests, 7 frozen transition checks, 21 App inventory, 19 observer, 7 validation boundary, 6 workflow, 1 wait horizon, 48 runtime, 75 receipt and 41 repository input tests. The [evidence manifest](/home/administrator/.local/state/registry-13-28.UwFFiYtT/receipt-evidence.sha256) has SHA-256 `d0e7e046bc2b19646b7262d23e0cae0710c75fbeea2db3f6c77e063502e88298`.

```bash
EVIDENCE=/home/administrator/.local/state/registry-13-28.UwFFiYtT
(cd "$EVIDENCE" && sha256sum --quiet -c receipt-evidence.sha256)
bash "$EVIDENCE/replay-local" baseline
bash "$EVIDENCE/replay-local" test "$EVIDENCE/suites-receipt" fresh
bash "$EVIDENCE/replay-local" test "$EVIDENCE/interrupt" fresh
bash "$EVIDENCE/replay-local" test "$EVIDENCE/receipt-context" fresh
bash "$EVIDENCE/replay-local" test "$EVIDENCE/verify-receipt" fresh
```

Use a new label in place of `fresh` on each replay. The [local replay wrapper](/home/administrator/.local/state/registry-13-28.UwFFiYtT/replay-local) restores both review baselines and checks the committed CiCd delta against the original patch in scratch. Its SHA-256 is `12274c8130f6267b3e5706f154d04991306057a7557bdd799029d5e6c2c5a6bc`. It uses `run-with-temp`, a private network namespace, a no-listen guard, direct local Git objects, cached uv 0.11.16 and Python 3.12.13. It stages the comparison and writes its tree only in scratch. **NOT VERIFIED** includes hosted checks, workflow uv 0.13.7, live validation, and suites that create Git commits. No remote access, real credentials, delivery, deployment, dispatch, publication, live test, parity, writer, race or recovery XML.

## Review

**High review passed for offline use.** No separate review model was configured. Four independent session-model reviewers checked control flow, cross-file behavior, coverage and contracts. A fresh reviewer checked the complete change after repairs. All assigned files and callers were covered. No findings were rejected.

- The receipt reader issued success on three failed rows. Retries replaced prior publication facts. Delivery finalization erased a completed observation. The fixes preserve earlier observations and fail the current verdict.
- Tests now exercise valid observer state, recorded Builds dispatch and polling, and dispatch finalization after earlier success or skip.
- The fresh sweep found that an interruption before finalization could leave a pending Works row with a passing receipt. The [same replay after repair](/home/administrator/.local/state/registry-13-28.UwFFiYtT/interrupt5.log) produced a failed row, aggregate and receipt at publication initialization. A stale positive retry also persisted failure before finalization.

**Acceptance rule** — Each selected target needs an explicit passing verdict. The current Works hold also applies when an older nightly report recorded success. The reader retains the historical outcome and aggregate, refuses the new Works receipt and checks other selected targets independently.

### Historical receipt follow-up

**High review passed.** Four independent session-model reviewers checked this follow-up. Both findings were confirmed and resolved. The guide now explains the held receipt, and the test checks the parsed report. A fresh sweep found no further issues. No findings were rejected.

The [delivery bootstrap](/home/administrator/projects/hexalith/cicd-registry-13-28/.github/workflows/deliver.yml#L220) at `03d130f8` granted the slot 13 permit in isolation. The separate nightly reducer at `70f79dd2` produced simulated passing rows for `published`, `ready` with verified prior publication, and `nothing`. The [previous reader](/home/administrator/.local/state/registry-13-28.UwFFiYtT/receipt-context-before.log) returned a passing receipt for each. The [updated reader](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/nightly_acceptance.py#L1114) [refused all three](/home/administrator/.local/state/registry-13-28.UwFFiYtT/receipt-final.log) with no Works requests to the recording transport. The original state stayed intact. The control passed. [Regression tests](/home/administrator/projects/hexalith/cicd-registry-13-28/tools/tests/test_nightly_acceptance.py#L1029) also cover a mixed-case name, an unrelated name with the same prefix and incomplete unheld targets.

The [follow-up patch](/home/administrator/.local/state/registry-13-28.UwFFiYtT/receipt-delta.patch) has SHA-256 `e657402178ab0dfad526e4c3a2397aa09c48f58b7d8594ccdc5f6683cbf4afa9`. [Reapplying it](/home/administrator/.local/state/registry-13-28.UwFFiYtT/receipt-integrity.log) to the prior scratch tree `de286a6b7bb59f82b4ab13db89c7db02796fdd10` reproduced the current inventory. The [nightly guide](/home/administrator/projects/hexalith/cicd-registry-13-28/docs/nightly.md#L224) explains why a held Works receipt has no deciding scan or publication proof. A scratch-only negative control rewrote the parsed historical verdict and publication. The original observation assertion missed this change. The revised assertion caught it in all six cases.

## Protected bindings for 13.29

Pass the inventory, controller pair, refusal logs and [open owner bindings](../review/requests/gaps.json) to the complete delivery review. The workflow retains its old pin. `reviewed_revision` still identifies `4206334e5edf7275bf03acd34387261f7923fc16`. Future protected review must bind the actual controller, bootstrap and runtime pair, workflow pin, matching fixtures, historical regression case and App policy to the reviewed successor. Verify independent delivery and nightly stops. Bind immutable renderer and delivery commits and trees, all seven enforcing positions, environment, evidence route, operator and rollback owner.

The recorded Works files match the four rendered files on `70f79dd2`. Automatic parity remains, six positions select v6.24.0 and package preparation is absent. Builds `53a5c9881adb6958b38c109dd7ff45f95f248aab` lies outside that tag. Keep the [Epic 13 enforcement gaps](../epic-qualify-the-works-registry.md#cicd-offline-follow-ups) open. Works still needs an applicable five-package policy and exclusion of older readers. Builds needs enforcement, trusted check identities and protected single-use transfer of original artifacts. Recompute the common scope after any change and require three current independent owner decisions.

Fence in-flight consumers, revoke stale authority and account for original bytes before any future transition. Escalate discrepancies to the owners. Keep the stop until a separate target proves every hold. No safe rollback target, switch operator or rollback owner has been established. No later story started.
