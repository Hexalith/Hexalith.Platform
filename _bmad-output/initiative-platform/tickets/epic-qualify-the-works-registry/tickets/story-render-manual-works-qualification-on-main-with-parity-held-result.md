---
title: "Render manual Works qualification on main with parity held"
ticket: 26
status: built
interactive: false
review: quick
review_source: pinned
lenses_ran: [quick]
baseline_revision: "9c83133d8d4f6bec1876c7965251518ff514e713"
context:
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-render-manual-works-qualification-on-main-with-parity-held.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/offline-replay.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/review/13-25-final.md
  - ../cicd-registry-13-26-review/AGENTS.md
---

## Offline result and handoff to 13.27

**Keep delivery, release and parity withheld.** The [story](story-render-manual-works-qualification-on-main-with-parity-held.md) covers a scratch render and inert decisions. The live configuration can still start automatic parity. The current bootstrap predates the stop, and none of the seven pins selects an enforcing release. No switch, active workflow, shipping pin, generated delivery or owner decision changed. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.

### Reviewed sources

- [CiCd review worktree](../../../../../../cicd-registry-13-26-review/) on `fix/registry-13-26-review` starts at `9c83133d8d4f6bec1876c7965251518ff514e713`, tree `9b39022646603c522936e6d29f8f4d71d0022449`. The uncommitted successor has tree `b5c336bd9b436bc1e47b221a45732433c1a39a53`. [Full patch](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/complete.patch) SHA-256 `559985f326052f3250fdb8abb6990111fcfff29f69fe44df1331591942a20cc5`. [15 source hashes](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/cicd.sha256) SHA-256 `9bac38d01df74c8af8ce023c5caec8b424a573189173971722eaa3990da78962`. The [Works setup](../../../../../../cicd-registry-13-26-review/setup/Hexalith.Works.yml) hashes to `284f592fecf3585d8177492bb88d4c4124c1091276f0f85b28a55e9803934f71`. No immutable successor commit or accepted delivery exists.
- Concurrent verification used [the original branch](../../../../../../cicd-registry-13-26/) with [source tree](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/CiCd-initial.json) `93b7848373b458ece346bb9b7390bf9ce917d84f`. It includes the digest-locked historical fixture added after the earlier 14-file check. The new [comparison](../../../../../../cicd-registry-13-26-review/tools/works_package_qualification.py) and [locked tests](../../../../../../cicd-registry-13-26-review/tools/tests/test_works_package_qualification.py) are the only differences from that tree. [Initial corrections and failure reproductions](../../../../../../../../.local/state/registry-13-26.C1MIaFwQ/report.md) precede the review fixes below.
- [Works product](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/Works-initial.json) `e509ba0644442ad62c91f2a83b6e92668e896c3f`, tree `068823f24e49c648a771da47c007c745aa5d5c83`, keeps Platform `068262f9be09673440c01917004329a2f98aab35` and CiCd `e76b37197bd15833566afa3066cb39364b4d71f2`. The [final staging overlay](../../../../../../works-registry-13-25-final/) has local tree `775f812ce1c059ec4b87261af35dee53a8ad4f2d`. Its [seven inputs](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/replay/packages25/works.sha256) include action `e7af2a3d01633f439f1f23b6b7caaab065e4a475614b57332632dbf95e168de5` and diagnostic verifier `3d544aa247da07ec02467f63592d8cf1eb85b4baa816c268393362b96fdd1148`. The parallel 13.25 verifier and earlier attempts stay separate.
- [Isolated Builds](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/Builds-initial.json) uses [the sealed worktree](../../../../../../builds-registry-13-24-sealed/) at `456508ed108cca32a0ddbae7db6504897e6b1447`, tree `2d33238010dd68000bf467825a7334ef816eb40f`, with reviewed local tree `c36ea3148ad518f691e601d93faccace09f8de63`. The inert driver uses this preparation code and verifies its inventory. The released catalog and both rendered preparations still resolve to `v6.23.4` at `82ffd84987ea2acc46319bb44edcc413bae9404c`. They cannot supply the private product export or hosted custody.

### Delivery decision

The [six rendered hashes](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/replay/render26/render02.sha256) match every scratch repeat. The [full comparison](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/review.json) binds the accepted files, old three-file proposal, held files, action hashes, seven pin targets, 25 trigger cases and all 136 blocked states. Its SHA-256 is `944cf9b170c7d09e3028598f9b3d7d1c687aab67a3fc14ed0e894b4371784ae4`. The five-file [render](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/render/Hexalith.Works/) has [tree](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/replay/render26/tree.log) `9216ca3dd498ad0102f156eb561a690b755364a2` and tree `0edc1e5b0ec4065df21afe26719ee99870b0df95` with its perimeter.

Use the [stop and rollback procedure](#transition-and-rollback). The [Works upload](../../../../../../works-registry-13-25-final/.github/actions/platform-parity/action.yml#L38) omits physical Registry callback files required by the canonical validator. Works must provide a protected same-run handoff before a downloaded artifact could prove full parity. Platform must supply exact-source host evidence for both Agents steps. A future dispatch must explicitly supply the parity selector and parameters and satisfy ordinary CI before preparation. This path was inspected in memory only. Production also requires push CI on the exact current main commit. None of these conditions authorize a parity run. The owner worksheets must treat this review as a distinct unissued selection.

## Verification & AC proof

- [x] **E13-REQ-01 · Ordinary CI and selection.** [The render and interface run](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final-validate.log) checked 13 module interfaces, actionlint, deterministic generation and source path rules. Only four Works outputs changed from accepted delivery. PR, push, delivery-only, coordinator-only and manual ordinary CI stay blocking. Only exact manual main with the resolved default or explicit package job passes the read-only qualification preflight. The 25 cases include case aliases, extra input, missing selector, schedule, branch, tag and explicit parity.
- [x] **E13-REQ-06 · Hold and release paths.** The renderer preserves SDK 11.0.100 in the checkout and scratch directory, the isolated install and `DOTNET_ROOT_X64`, timeout, Aspire, Dapr and coordinator. [Tests](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/export.log) reject deletion of just the manual SDK verification. The in-memory future comparison uses explicit parameters and separate ordinary CI before mock preparation. Only the held workflow was rendered to disk. Central release, ready drafts, controller repair, transport and rollback stayed stopped in inert checks. [The aggregate check](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final-support.log) preserved the Works refusal and independent Builds eligibility.
- [x] **E13-REQ-06 · Production evidence.** The comparator requires current push CI, an independent run and artifact custody record, both Works coordinator commits, the matching deployed owner, Platform source and both Agents results. It checks unique JSON keys, the completed bootstrap, coordinator hashes and report bytes before and after canonical inspection. The positive test isolates the consumer with a substitute for the complete gate. Only refusal controls invoke the real reader. No hosted acceptance, runtime evidence, recovery XML or production operation.
- [x] **INV-1–INV-4 · Verification scope.** [157 distinct CiCd methods](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final-discovery.json) passed with zero skips, SHA-256 `b13b58e15dbd9c53d3c2d04bcaf406614797483fe81bd8c801edff5191f65395`. The [full](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/checks.sha256) and [depth-one](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/shallow/results.sha256) checkouts each passed 18 standalone and 22 with the Works export. These count once. The historical comparison refused absent history without emitting a report. [135 supporting methods](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/final/support/names.json) cover App inventory, renderer, repository input rules, bootstrap, delivery and nightly behavior. Local Python 3.12 and uv 0.11.16 were available. Hosted uv 0.13.7 and online global validation remain unverified.
- [x] **Historical control.** The [frozen Platform adapter](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/history/results.sha256) reproduced the exact 128-name inventory, 919 passing package cases with zero skips and [27 resolver refusals](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/history/refusals.json). The suite digest stayed `77455310c5a7b06fc589c044aa540cccebd9cc2adb177207439dd9cce60414f6`. The 99.0.1 diagnostic has its own report, attempt and ten archives. Its results cannot fill in any successor evidence.
- [x] **Current product and artifact transfer.** The [joined rehearsal](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/replay/packages25/package.sha256) ran the exact preflight and real action with no prefilled exports. The driver substituted the sealed Builds implementation explicitly in scratch and rebound the pending test request to the five-file tree. Nine creation and refusal methods passed with zero skips. Version 2.3.0 was computed locally. [The independent reconciliation](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/audit.json) verifies 919 passing named cases, five pack calls, five consumers, ten archives and six identical sets of digests from collection through recording publication. Attempt `cbb02424-6bcb-4145-a63f-0518e01385b8` produced ZIP SHA-256 `0e645cf12bc025a92d38e94082a3972a1b41239193f54b45ffb652020a3894ea`. The real canonical reader rejected [its package report](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/replay/packages25/package/report.json) for the missing Release/package CI profile. Only the digest records persist. No version reservation, real transfer or publication.

### Reproduce on the verification host

Use [the retained evidence](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/) with the identified object stores, SDK 11.0.100 and cached dependencies. [The replay](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/repeat.sh) creates fresh results outside all disposable workspaces, uses local Git objects and isolated workers, and checks for source drift. The [manifest](../../../../../../../../.local/state/registry-13-26-resume.KI2tV9zz/manifest.sha256) has SHA-256 `18cf64477b602d2b1303219611660f38da9bd90167f03aed300b3b937a5a3661`. The two attempts issue independent identifiers and digests. The replay uses the serial SDK launcher for the frozen adapter. Run from Platform.

```bash
set -euo pipefail
R="$HOME/.local/state/registry-13-26-resume.KI2tV9zz"
(cd "$R" && sha256sum --quiet -c manifest.sha256)
out=$(mktemp -d "$HOME/.local/state/registry-13-26-recheck.XXXXXXXX")
bash "$R/repeat.sh" "$out/results"
```

Keep 13.18 blocked, 13.13 waiting, 13.1 open, 13.2 held and Step 5b NO-GO. The ticket store declined a note on 13.27 because that build had already read its ticket. Use the handoff above and the [deferred callback requirement](../../../deferred-work.md). No owner decision is implied.

## Earlier offline comparisons

The records below describe earlier attempts on the original isolated branch. Their hashes remain available for comparison. The reviewed source and fresh verification above govern this handoff.

## Current delivery control

`qualifying=false`, `publication=withheld`, `allowedActions=[]`. This is a local comparison only. The isolated branch is `feat/registry-13-26`, tree `9b39022646603c522936e6d29f8f4d71d0022449` at baseline. The selected delivery comparison and the product’s CiCd gitlink remain separate.

```bash
D="$HOME/.local/state/epic13.L2V86rSb"
bash "$D/baseline26/check.sh"
```

[Original locked renderer and file comparisons](../../../../../../../../.local/state/epic13.L2V86rSb/baseline26/before.log) SHA-256 `939fa747171dde24d83c80b17b3a161a7b0cf625886036dd04f01776fff1b95e`. All four files on Works `85ab423ac42fe6019531604e2186550f3417adb6` and `e509ba0644442ad62c91f2a83b6e92668e896c3f` match the locked local comparison. CI SHA-256 `2734ba9ec19d37171351c33996054896bda07b89db2601090a069bed61e7aa85` still schedules parity automatically. There is no separate qualification workflow. The existing stable tag lacks the enforcing Builds code. Do not deliver this state or restore it as rollback.

## Isolated proposal

[Setup](../../../../../../cicd-registry-13-26/setup/Hexalith.Works.yml), [renderer](../../../../../../cicd-registry-13-26/tools/render.py), [comparison](../../../../../../cicd-registry-13-26/tools/works_package_qualification.py) and [locked tests](../../../../../../cicd-registry-13-26/tools/tests/test_works_package_qualification.py). The full renderer ran in scratch. The checkout’s generated deliveries and active workflows remain untouched.

| Rendered input | SHA-256 |
| --- | --- |
| [All five files and perimeter](../../../../../../../../.local/state/epic13.L2V86rSb/render26/render02.sha256) | `00048567d3e0b33307df4fd94b2bfecc78507ec2a959a87d463dbf04a1fa280b` |
| [Ordinary CI](../../../../../../../../.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/ci.yml) | `364edad544f06949925b7f640ff5d49ed8192600e2bd1c14bed8f7b7833f588a` |
| [Manual qualification](../../../../../../../../.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/qualification.yml) | `b5512ea65900fed81e83e6da871763f5ef20eeec8e82e128bbcd73c327213602` |
| [Release hold](../../../../../../../../.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/release.yml) | `56124eeb0a0e71d8ad0189265008d49ccf3be2af2bcd8887537d1c41027cd6ca` |
| [Configuration](../../../../../../../../.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/hexalith-ci.json) | `505de2bdf27b0d205aeaeb305c919846a2a84d1f9e43b7fe20dfee3328f57660` |

The five delivered files have detached tree `9216ca3dd498ad0102f156eb561a690b755364a2`. Including the sidecar perimeter and module folder gives `0edc1e5b0ec4065df21afe26719ee99870b0df95`. The [tree calculation](../../../../../../../../.local/state/epic13.L2V86rSb/render26/tree.log) does not issue a revision. The proposal fixture uses a derived test identity only. Discard its run, check, approval, delivery and artifact identifiers for all real decisions.

### Transition and rollback

1. Keep automatic delivery, old controller revisions, central nightly release and manual release stopped for Works. Preserve mandatory ordinary CI. The current accepted configuration is unsafe to restore. The offline render does not change it.
2. Keep the Builds switch off and disallow new creation, completion or resumption of any existing draft. Revoke stale authority, fence in-flight consumers, account for the original bytes and record the interruption. Never repack or convert the interruption into a retry.
3. Before any transition, recheck the complete renderer, stable contract source, active bootstrap, controlling revision and every pinned position against the approved selection. Require exact agreement across shared CI, both preparations, configuration, perimeter gitlink, reusable release and publish action. A partial application or a new tag name supplies no evidence of enforcement.
4. If any verification fails, retain the stop and escalate to CiCd and Builds owners. Only a separately authorized coherent successor preserving every safeguard is eligible for rollback. Recheck the accepted bytes and revoke superseded decisions. Never roll back to automatic parity or unguarded creation. No known live rollback target or owner is authorized here.

## Verification and trigger proof

- The [first complete renderer pass](../../../../../../../../.local/state/epic13.L2V86rSb/render26/report.md) has [manifest](../../../../../../../../.local/state/epic13.L2V86rSb/render26/SHA256SUMS) SHA-256 `6335b327de57d842e8e23555e45e9a75f6fe43303f9951eb45a435b9b86142ec`. [The 25-case matrix](../../../../../../../../.local/state/epic13.L2V86rSb/render26/verify1/review.json) hashes to `564b55e1d5424837958009929b9a7bee005d8735eb9c2197f0627296e29ac14a`. Twelve standalone tests plus two export-only tests make 14 distinct checks. The supporting 21 App inventory, five renderer and two legacy tests passed. The full pinned render passed all 13 module interfaces. Only four Works output files changed. The other 12 modules retained all bytes.
- PR to main, push to main, delivery-only, coordinator-only and manual ordinary CI preserve the blocking caller without path exemptions. The manual qualification preflight has no token permission or checkout. It checks case-sensitive event, ref, effective input and raw dispatch values. A resolved default with empty raw values and an explicit package choice select only the read-only package job. The only permitted effective input is `{"job":"package-inputs"}`. No Aspire, Dapr, registry access or secret inheritance for that job. Every other case selects no workload. No skipped check counts as evidence.
- Manual parity stays disabled, including aliases. The future job preserves the prior 180-minute timeout, both SDK checks, private 11.0.100 install, `DOTNET_ROOT_X64`, Aspire, Dapr and action. Releasing it requires a new reviewed configuration with explicit parameters and current CI. The canonical validator [rejected the actual intermediate package report](../../../../../../../../.local/state/epic13.L2V86rSb/canonical26.json) before any runtime or recovery file access. SHA-256 `b4e50a8c9d23bb0fda72597de72aaa3b662a00fdccffb2497cbf0f790b2cb83e`.
- All 128 pin combinations and eight three-file subsets remain blocked. The seven positions still select `v6.23.4`, commit `82ffd84987ea2acc46319bb44edcc413bae9404c`. The current delivery workflow still selects bootstrap `03d130f82366dec8ed70a21a14177ae55ea09ca1`, which predates the new holds. The delivery owner must rebind the protected bootstrap and matching fixtures. No automatic enforcement on existing branches can be inferred from isolated edits.

### Frozen Platform adapter

[The retained comparison](../../../../../../../../.local/state/epic13.L2V86rSb/history.log) verified three reports, five renders, 64 legacy observations, 128 checks, 128 pin states, eight subsets and 27 refusals. The new isolated rerun used the original four patch inventories and adapter on the original Platform revision. The first disk run was stopped before the parallel SDK steps. Shared temporary storage then filled during cloning. The private mount replay completed without skips. The SDK launcher forces serial workers and preserves all test and verifier bytes.

[New evidence manifest](../../../../../../../../.local/state/epic13.L2V86rSb/history-final/results.sha256) SHA-256 `9362e836f7c91a5d960a0704c41876422788bed1c15879e7e334877b9fb3be02`. [The 128-name inventory](../../../../../../../../.local/state/epic13.L2V86rSb/history-final/suites.json) `77455310c5a7b06fc589c044aa540cccebd9cc2adb177207439dd9cce60414f6` comprises 8 CiCd, 53 resolver, 9 Builds staging and 58 Works methods. The [919-case diagnostic](../../../../../../../../.local/state/epic13.L2V86rSb/history-final/report.json) `d10cfe48ac46c8bdac56580f04a0f3c87e112bc4c366b6ab951723d551349575` received [27 refusals](../../../../../../../../.local/state/epic13.L2V86rSb/history-final/refusals.json) `a0f9f58b301c1479319f7b1c801c0dcb504e41f77dbe130f75d7568461754f4a` and no parity credit. The [original delivery comparison](../../../../../../../../.local/state/epic13.L2V86rSb/history-final/delivery.json) `434475113a3e79ecd0f650d4ac162eb268769cb32cd73bae82d3ff347a422226` remains distinct from the successor. See [replay commands](../review/offline-replay.md).

## High-risk review corrections

The first comparison synthesized its own setup and pin. The corrected comparison reads the actual setup and contract version, checks the complete render and refuses stale sources. The original CLI import failed the repository path scan. The current CLI uses the renderer's root selection and passes both path checks. The production comparison requires a separate custody observation for the run, attempt, job, report hashes and source, then compares the canonical gate, completed bootstrap and deployed owner. A successful CI label cannot supply the artifact proof. No trusted issuer or hosted handoff was available. The inert checks carry no production authority.

[Pre-sweep 14-file inventory](../../../../../../../../.local/state/epic13.L2V86rSb/close/first/cicd.sha256) SHA-256 `b84289fde12c8493dda57de0c93ac884f9772f9814d2ed58f40fbf730c34ac0b`, [patch](../../../../../../../../.local/state/epic13.L2V86rSb/close/first/cicd.patch) `aad54d551ae8a3f57a982ee80338792a911f7df0dd9c359e1ed9f1ec3b70b304`. The local source tree is `581c1ba404ebde7138326b4ede74bd12906d0b43`. This is a measurement of uncommitted source. No delivery revision has been issued.

[Verification manifest](../../../../../../../../.local/state/epic13.L2V86rSb/repairs26/verify3/evidence.sha256) SHA-256 `f5f178bf07adce8549364bfc35a6573181bc7f5bcb5b0d3dd8cd93420421efbf` and [final report](../../../../../../../../.local/state/epic13.L2V86rSb/repairs26/verify3/review.json) `944cf9b170c7d09e3028598f9b3d7d1c687aab67a3fc14ed0e894b4371784ae4`. The locked suite passed **15 standalone and 18 with the Works export**, 18 distinct methods, zero skips. The action now resolves the reviewed 13.25 verifier. The six rendered digests, 25 observations and 128 plus eight blocked transition cases remain unchanged. The production render, deterministic check, pinned interfaces and actionlint passed in scratch.

[Repair report](../../../../../../../../.local/state/epic13.L2V86rSb/repairs26/report.md) SHA-256 `f03f9353184cb664813ed1dfb68e14691b7c21c6311f8d0cfd2ef197d15e78ca` and [full manifest](../../../../../../../../.local/state/epic13.L2V86rSb/repairs26/SHA256SUMS) `ff0f7a0598e981cebb5332c289b496e7aeaed92d682afa4f8c744b1008ca1b59`. All 46 distinct methods passed, including 21 inventory, five renderer and two legacy tests in addition to the 18. The nightly permit controls now use eligible targets. Removing just the two guards in private copies reproduced seven failures. The restored controls passed. A separate [integration repeat](../../../../../../../../.local/state/epic13.L2V86rSb/close/verify-integration/review.json) reproduced identical review bytes. Local uv was 0.11.16. Hosted uv 0.13.7 was unavailable. The App inventory negative case warns about its intentionally empty nested fixture. The locked Works tests had no such warning.

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Coordinator identity | high | patch | The pinned Platform producer records the coordinator twice in `worksConsumerSource` and `canonicalSources.Works`. A matching bootstrap and deployed owner alone allowed a ledger from a different coordinator. The comparator now requires both commits to match the current main observation. |
| Missing callback files | medium | defer | The pinned [Works action](../../../../../../works-registry-13-25-final/.github/actions/platform-parity/action.yml#L38) omits `gate/registry-callbacks/*.json`. Its [existing evidence reader](../../../../../../works-registry-13-25-final/scripts/verify-platform-parity-ci.py#L337) requires those physical files. This predates the CiCd change. A downloaded artifact alone cannot qualify. Works must resolve the protected transfer before a future parity release. |
| Agents evidence | high | patch | [Platform host evidence](../../../../../.github/workflows/tuple-ci.yml#L152) records two separate step results. The legacy configuration value does not prove either ran. The comparison now checks both independent results against the selected Platform commit in the bootstrap and ledger. |
| Future selection | medium | patch | The held job has a constant false condition. Checking a completed observation alone missed pre-preparation behavior. A separate in-memory check now exercises the retained steps, explicit inputs and exact ordinary CI before mock preparation. |

## Integrated high review for 13.27

Use the [final integration comparison](../review/13-26-final.md) on `fix/registry-13-26-bound` for the [unsigned worksheets](../review/requests/proposal.json). It retains the full render above and adds the coordinator recheck, required runtime pin, independent host candidate and a future-only graph free of privileged CI jobs. The earlier review and its distinct tests remain recorded here. No protected transition was approved. The [complete owner matrix](../epic-qualify-the-works-registry-result.md#blocker-matrix) includes the held nightly outcome, bootstrap and missing callback upload.

| Invariant | Final offline verification |
| --- | --- |
| INV-1 | Explicit main dispatch and independent CI checks precede any preparation. The future-only model has no extra privileged job. |
| INV-2 | The tested render changed four Works paths in scratch. The live configuration and all seven released pins remain unchanged. |
| INV-3 | Both coordinator hashes and both report digests survive the gate check. A mismatched candidate, missing custody or package-only report fails. |
| INV-4 | CiCd owns the controller and delivery. Works retains responsibility for the future upload and canonical evidence. |
