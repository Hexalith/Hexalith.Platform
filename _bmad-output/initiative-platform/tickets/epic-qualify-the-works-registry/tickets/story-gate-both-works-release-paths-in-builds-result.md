---
title: "Gate both Works release paths in Builds"
ticket: 19
status: built
interactive: true
review: high
review_model: "session model"
baseline_revision: "27a6f6b1123fdc961388b149a0145ffa406a9f97"
---

## Disposition

**Offline comparison only. Release withheld.** [Story 13.19](story-gate-both-works-release-paths-in-builds.md) exercises the real resolver in [the Builds successor](../../../../../../builds-registry-13-19/Github/lib/release_state.py). An enabled Works request raises `WorksWithheld` even when its comparison matches. Its diagnostic exposes mode, frozen SHA and an optional immutable comparison. Nothing translates a match into a workflow output or permission. No operational decision reader exists.

## Inputs and source delta

- Builds `../builds-registry-13-19`, branch `feat/registry-13-19`, base above, tree `044ea0ad7a65c57e99a31ce99e988c9dbfda15ab`. Only direct AI.Tools `7a3614d04561da0da044d9b26eff6011333880e7` came from local `../aitools`. All successor edits are unstaged and uncommitted.
- Read-only `../builds-registry-13-18` at that same base supplied `Github/lib/works_package_rehearsal.py` SHA-256 `4c7db34514376596fbee829275d1f271168e5181f3fbd18bb48b6786af992287` and `Github/lib/tests/test_release_state.py` SHA-256 `2be1fd0432eecddf1553de6d93e5646fc808fab60160a30ce46c5c96166077f2`. Checked before copying and after verification. The successor retains all 34 original tests. Its legacy matcher refuses ambiguous histories without issuance order.
- Platform started at `2ccce7761b9ed17d84e680de3560a4cbbfc624b9`. Concurrent work moved the shared checkout to `97d8f6adec6d789b3dc56a8bdc3404d0854538fa` without changing the story inputs or [fixture helper](../../../../../eng/prepare_registry_rehearsal.sh). Only this result belongs to 13.19 in Platform.
- Reconstructed the [13.11 product](story-rehearse-the-released-registry-binding-offline-result.md) under the private temporary directory. Works `f52027da10aa4ae0c4f3f605bd77339b50854c4d` plus six-file patch SHA-256 `ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0` produced `dd9e418155152473615bfa30c990529276ba56f0`, tree `5b26cffe51ce5cbe212add033bb6662989817dec`. Local `delivered/Hexalith.Works` pointed at CiCd `22d62df6ce9fc4a7816c70e97b8132be537571fe`. The real perimeter comparison used the Builds v6.22.4 tag. This delivery still lacks the proposed qualification workflow.
- [Fixture inputs](../../../../../../builds-registry-13-19/Github/lib/tests/works_release_fixture.py) identify EventStore 7.4.0 `713f7c77071133f39b4246d3fc15b7ec63d9880f`, serializer 2.0.7 `42d990413c128f735d73cbffa4382d7a8a617d03`, published Builds 6.22.0 `b3f1e2a9c67a0c974a022697707aab8cfb7a3247` and retained Platform reference `5c9e5cabe0d923a0bc2187c0567e0effe203d9d7`. The joined 13.11 feed and its disposable versions supply no release proof. The 13.18 report `b64ec069150ae717dfddc46ba236e3a13997424fceb3ec7d6062fd0ac855b006` remains local and ineligible.

## Reproduction and handoff

The [patch](/home/administrator/.local/state/registry-13-19.v5J45BU4/builds.patch) includes all nine changed and new files from the Builds base. Its SHA-256 is `4e7443d1ba1343b637d0ce06743b49f4e5e6863c79a13b67ffe8c59dbf37c41b`. The [file inventory](/home/administrator/.local/state/registry-13-19.v5J45BU4/overlay.sha256) hashes to `f0063ce485b7a34c0307d6b88759c3899c12401dfd36e1a971fb412a2707d73b`. Use the existing successor as a read-only input for later stories. From Platform run the [wrapper](/home/administrator/.local/state/registry-13-19.v5J45BU4/verify.sh) with a fresh external evidence directory. It selects local objects, reconstructs the product, checks the base and copied files, and runs only the named class under `run-with-temp bash -eu`.

```bash
saved=/home/administrator/.local/state/registry-13-19.v5J45BU4
(cd ../builds-registry-13-19 && sha256sum -c "$saved/overlay.sha256")
EVIDENCE=$(mktemp -d "$HOME/.local/state/registry-13-19.XXXXXXXX")
bash "$saved/verify.sh" "$EVIDENCE" 53
```

[Fixture.frozen](../../../../../../builds-registry-13-19/Github/lib/tests/works_release_fixture.py) supplies the pre-report request with product, tree, direct gitlink digest, separate inert proposal and dependency digests, expected packages, version, predecessor and test inventory. The accepted delivery governs the perimeter. The proposed revision, tree and workflow digest are synthetic. The action digest identifies the 13.18 Works proposal. The protected reader is simulated with ephemeral role-specific keys, a fixed UTC clock and an independent decision and issuance register. No real owner approval exists.

**Ruling**

I supplied an inert patch increment over reachable `v2.2.1` at `a4ba074bba204baefc290c29827cd7eab26bc5a4` to exercise real version computation and strict successor checks without installing plugins. `2.2.2` is unreserved. A different increment requires another comparison. The signed synthetic selection uses `ci.yml` push 10/1 and `qualification.yml` manual 11/2 on main, issue 3, `custom-package-inputs` check 31 and report artifact 41. The release build receipt binds run 20 and artifact 21 only at handoff. Five in-memory package archives and five symbol hashes use synthetic bytes. The original 919-test inventory SHA-256 `ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c` is an input. No Works package suite ran here.

[Observed hashes](/home/administrator/.local/state/registry-13-19.v5J45BU4/final/stdout.log) include request `ab9eea0ad86a880fb264b619376de4b9e3186d46d59d53653ad416be04a403d3`, selection `354fdc6e3c0e2ee7189de0a9d211569f0525954cf2b2b7622db9703a13ea6d34`, synthetic report `aa3250d4027df3ea5726f0e5faf919fd7de7d3dbcd5be536c7b736cda0f4439e` and upload `4005e7b4ae3ef685ed3273ae997ccd7296248c8c1d87d56ca65834a75c3cd810`. Keep `qualifying=false` and `publication=withheld`. Later staging and delivery comparisons need their own exact inputs.

## Verification & AC Proof

Python 3.14.4, [baseline](/home/administrator/.local/state/registry-13-19.v5J45BU4/baseline/results.log) 34/34, [final](/home/administrator/.local/state/registry-13-19.v5J45BU4/final/results.log) 53/53 with 19 additional tests, zero skips and exit 0. The wrapper checks every inherited name and exact unique discovery. It separates stdout from unittest diagnostics. An earlier combined-stream counter missed one passing line. Both HTTP classes stayed excluded. The initial 35-test run reproduced all three unguarded selections. The final sweep reproduced five stale matches before the fix.

```bash
python3 -B -m unittest discover -s Github/lib/tests -p 'test_release_state.py' -k ReleaseStateTests -v
```

Paths below are relative to Builds `Github/lib/`. Test lines refer to [ReleaseStateTests](../../../../../../builds-registry-13-19/Github/lib/tests/test_release_state.py).

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Target | works_release.py:176 | Tests 297,363,533 | Exact product, tree, links and accepted delivery matched. Changed perimeter, predecessor delivery, proposal or dependencies refused. |
| E13-REQ-01 — Creation | release_state.py:291,381 | Tests 329,342,691 | Real ordinary CI lookup required. No substitute workflow, PR, wrong source, ambiguous CI or generic green alone. |
| E13-REQ-01 — Owners | works_release.py:83 | Tests 381,402 | All three authenticated current roles required on one request. |
| E13-REQ-06 — Proof | works_release.py:110 | Tests 428,447,508 | Exactly one successful manual main package job on the latest issued attempt. Duplicate, skipped, pending, failed, cancelled and withdrawn results refused. |
| E13-REQ-06 — Completion | release_state.py:439, release_complete.py:102 | Tests 297,329,624 | Both marked targets refused before resume, even with a green dispatch and old delivery. |
| E13-REQ-06 — Drift | works_release.py:138,151,189 | Tests 465,518,543,568 | Rechecked version, reachable tag and target, original approval set, proof, actual ZIP and each package hash. |
| E13-REQ-06 — Isolation | release_draft.py:475, release_outcome.py:125, release_publish.py:122,598 | Tests 608,650 | Direct draft, completion, publication and retry withheld. No release writes or enabled handoff. |
| INV-1 — Authority | tests/works_release_fixture.py:91,153 | Tests 381,402 | Tampering, changed principal and caller-supplied trust refused. No operational reader or keys. |
| INV-2 — Deployment | release_state.py:407 | Tests 600,638 and patch inventory | Disabled behavior and security settings retained. No workflow, delivery, switch, realm, parity or deployment edits. |
| INV-3 — Evidence | release_state.py:56 | Test 297 and recorded digests | Only synthetic references, identities, counts and hashes retained. No sensitive payloads or credentials. |
| INV-4 — Ownership | tests/works_release_fixture.py:72 | Test 297 and source checks | Local accepted perimeter and exact tag verified. No changes to Works, CiCd, EventStore or 13.18. |
| Inert trusted request | release_state.py:441 | Test 297 | Only create matched before and after the build. Both raised refusal with an empty fixture sink. |
| Generic green CI alone | works_release.py:110 | Tests 342,428,508 | Parity, workflow-only and local evidence earn no credit. |
| Missing or forged role | works_release.py:83 | Tests 381,402,465 | Duplicate, stale, premature, revoked, expired, wrong operator or withdrawn during download refused. |
| Duplicate checks or attempts | release_state.py:407, works_release.py:110 | Tests 447,465,543,568 | Superseding retries, changed report, new CI, changed delivery or a new draft during download invalidated the earlier pass. |
| Marked draft | release_state.py:439 | Tests 297,624,638,650 | Same and older SHA, valid trailers, nightly settings and disabled switch exercised. Example/ReleaseFixture retains ordinary behavior. |

## Review

High review used four independent session-model reviewers for control flow, cross-file behavior, coverage and contracts, followed by one fresh gap sweep. The session model was the fallback. All assigned files and callers were covered. Review passed after repairs. No findings rejected.

- Reproduced the initial unguarded creation and both completion targets. Kept validated dispatch security outputs on the ordinary path and preserved the unrelated repository output order. Checked direct draft and completion entry points, the real outcome adapter and replay of an earlier publisher handoff.
- Bound the proposed workflow, action, dependency manifest and issuance independently. Refused premature approvals and unknown test-summary fields. Tested coherently signed mismatches and a valid replacement ZIP whose Server bytes changed. Bound the upload only when available.
- Checked withdrawal, expiry, a changed report, new attempts, a new draft and changed CI or delivery during upload. The gap sweep also exposed stale observations during owner authentication. The final comparison validates the register generation and the original receipt and expiry through the last owner read.

## Remaining gates

**13.18 stays blocked. 13.13 waits. 13.1 stays open in review. 13.2 stays on HOLD. Step 5b remains NO-GO.** No work on 13.20 or 13.21. Their staging and rendering evidence, the independent 13.22 and 13.23 checks, a compliant route and explicit disposition of 13.18 remain prerequisites. The [three-owner request](../../../../../docs/implementation/story-13-18-release-approval-request.md) remains unsigned and unsent. The [13.12 simulated starts](story-exercise-both-caller-starts-without-the-race-result.md) grant no writer clearance.

NOT VERIFIED or authorized here — real protected trust, hosted staging or delivery, published pins, package release, exact-source hosted CI, full parity, production gates and live acceptance. The historical Works CI path still selects the held race. No remote access, services, listeners, push, dispatch, publication, parity, race or recovery XML. The scratch Git objects serve only the prescribed tests. No durable commit or index change.
