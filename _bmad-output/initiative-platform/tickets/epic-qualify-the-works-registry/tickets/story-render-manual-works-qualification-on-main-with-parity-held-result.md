---
title: "Render manual Works qualification on main with parity held"
ticket: 26
status: in-progress
interactive: false
review: high
baseline_revision: "9c83133d8d4f6bec1876c7965251518ff514e713"
---

## Current delivery control

`qualifying=false`, `publication=withheld`, `allowedActions=[]`. This is a local comparison only. The isolated branch is `feat/registry-13-26`, tree `9b39022646603c522936e6d29f8f4d71d0022449` at baseline. The selected delivery comparison and the product’s CiCd gitlink remain separate.

```bash
D="$HOME/.local/state/epic13.L2V86rSb"
bash "$D/baseline26/check.sh"
```

[Original locked renderer and file comparisons](/home/administrator/.local/state/epic13.L2V86rSb/baseline26/before.log) SHA-256 `939fa747171dde24d83c80b17b3a161a7b0cf625886036dd04f01776fff1b95e`. All four files on Works `85ab423ac42fe6019531604e2186550f3417adb6` and `e509ba0644442ad62c91f2a83b6e92668e896c3f` match the locked local comparison. CI SHA-256 `2734ba9ec19d37171351c33996054896bda07b89db2601090a069bed61e7aa85` still schedules parity automatically. There is no separate qualification workflow. The existing stable tag lacks the enforcing Builds code. Do not deliver this state or restore it as rollback.

## Isolated proposal

[Setup](../../../../../../cicd-registry-13-26/setup/Hexalith.Works.yml), [renderer](../../../../../../cicd-registry-13-26/tools/render.py), [comparison](../../../../../../cicd-registry-13-26/tools/works_package_qualification.py) and [locked tests](../../../../../../cicd-registry-13-26/tools/tests/test_works_package_qualification.py). The full renderer ran in scratch. The checkout’s generated deliveries and active workflows remain untouched.

| Rendered input | SHA-256 |
| --- | --- |
| [All five files and perimeter](/home/administrator/.local/state/epic13.L2V86rSb/render26/render02.sha256) | `00048567d3e0b33307df4fd94b2bfecc78507ec2a959a87d463dbf04a1fa280b` |
| [Ordinary CI](/home/administrator/.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/ci.yml) | `364edad544f06949925b7f640ff5d49ed8192600e2bd1c14bed8f7b7833f588a` |
| [Manual qualification](/home/administrator/.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/qualification.yml) | `b5512ea65900fed81e83e6da871763f5ef20eeec8e82e128bbcd73c327213602` |
| [Release hold](/home/administrator/.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/workflows/release.yml) | `56124eeb0a0e71d8ad0189265008d49ccf3be2af2bcd8887537d1c41027cd6ca` |
| [Configuration](/home/administrator/.local/state/epic13.L2V86rSb/render26/render02/Hexalith.Works/.github/hexalith-ci.json) | `505de2bdf27b0d205aeaeb305c919846a2a84d1f9e43b7fe20dfee3328f57660` |

The five delivered files have detached tree `9216ca3dd498ad0102f156eb561a690b755364a2`. Including the sidecar perimeter and module folder gives `0edc1e5b0ec4065df21afe26719ee99870b0df95`. The [tree calculation](/home/administrator/.local/state/epic13.L2V86rSb/render26/tree.log) does not issue a revision. The proposal fixture uses a derived test identity only. Discard its run, check, approval, delivery and artifact identifiers for all real decisions.

### Transition and rollback

1. Keep automatic delivery, old controller revisions, central nightly release and manual release stopped for Works. Preserve mandatory ordinary CI. The current accepted configuration is unsafe to restore. The offline render does not change it.
2. Keep the Builds switch off and disallow new creation, completion or resumption of any existing draft. Revoke stale authority, fence in-flight consumers, account for the original bytes and record the interruption. Never repack or convert the interruption into a retry.
3. Before any transition, recheck the complete renderer, stable contract source, active bootstrap, controlling revision and every pinned position against the approved selection. Require exact agreement across shared CI, both preparations, configuration, perimeter gitlink, reusable release and publish action. A partial application or a new tag name supplies no evidence of enforcement.
4. If any verification fails, retain the stop and escalate to CiCd and Builds owners. Only a separately authorized coherent successor preserving every safeguard is eligible for rollback. Recheck the accepted bytes and revoke superseded decisions. Never roll back to automatic parity or unguarded creation. No known live rollback target or owner is authorized here.

## Verification and trigger proof

- The [first complete renderer pass](/home/administrator/.local/state/epic13.L2V86rSb/render26/report.md) has [manifest](/home/administrator/.local/state/epic13.L2V86rSb/render26/SHA256SUMS) SHA-256 `6335b327de57d842e8e23555e45e9a75f6fe43303f9951eb45a435b9b86142ec`. [The 25-case matrix](/home/administrator/.local/state/epic13.L2V86rSb/render26/verify1/review.json) hashes to `564b55e1d5424837958009929b9a7bee005d8735eb9c2197f0627296e29ac14a`. Twelve standalone tests plus two export-only tests make 14 distinct checks. The supporting 21 App inventory, five renderer and two legacy tests passed. The full pinned render passed all 13 module interfaces. Only four Works output files changed. The other 12 modules retained all bytes.
- PR to main, push to main, delivery-only, coordinator-only and manual ordinary CI preserve the blocking caller without path exemptions. The manual qualification preflight has no token permission or checkout. It checks case-sensitive event, ref, effective input and raw dispatch values. A resolved default with empty raw values and an explicit package choice select only the read-only package job. The only permitted effective input is `{"job":"package-inputs"}`. No Aspire, Dapr, registry access or secret inheritance for that job. Every other case selects no workload. No skipped check counts as evidence.
- Manual parity stays disabled, including aliases. The future job preserves the prior 180-minute timeout, both SDK checks, private 11.0.100 install, `DOTNET_ROOT_X64`, Aspire, Dapr and action. Releasing it requires a new reviewed configuration with explicit parameters and current CI. The canonical validator [rejected the actual intermediate package report](/home/administrator/.local/state/epic13.L2V86rSb/canonical26.json) before any runtime or recovery file access. SHA-256 `b4e50a8c9d23bb0fda72597de72aaa3b662a00fdccffb2497cbf0f790b2cb83e`.
- All 128 pin combinations and eight three-file subsets remain blocked. The seven positions still select `v6.23.4`, commit `82ffd84987ea2acc46319bb44edcc413bae9404c`. The current delivery workflow still selects bootstrap `03d130f82366dec8ed70a21a14177ae55ea09ca1`, which predates the new holds. The delivery owner must rebind the protected bootstrap and matching fixtures. No automatic enforcement on existing branches can be inferred from isolated edits.

### Frozen Platform adapter

[The retained comparison](/home/administrator/.local/state/epic13.L2V86rSb/history.log) verified three reports, five renders, 64 legacy observations, 128 checks, 128 pin states, eight subsets and 27 refusals. The new isolated rerun used the original four patch inventories and adapter on the original Platform revision. The first disk run was stopped before the parallel SDK steps. Shared temporary storage then filled during cloning. The private mount replay completed without skips. The SDK launcher forces serial workers and preserves all test and verifier bytes.

[New evidence manifest](/home/administrator/.local/state/epic13.L2V86rSb/history-final/results.sha256) SHA-256 `9362e836f7c91a5d960a0704c41876422788bed1c15879e7e334877b9fb3be02`. [The 128-name inventory](/home/administrator/.local/state/epic13.L2V86rSb/history-final/suites.json) `77455310c5a7b06fc589c044aa540cccebd9cc2adb177207439dd9cce60414f6` comprises 8 CiCd, 53 resolver, 9 Builds staging and 58 Works methods. The [919-case diagnostic](/home/administrator/.local/state/epic13.L2V86rSb/history-final/report.json) `d10cfe48ac46c8bdac56580f04a0f3c87e112bc4c366b6ab951723d551349575` received [27 refusals](/home/administrator/.local/state/epic13.L2V86rSb/history-final/refusals.json) `a0f9f58b301c1479319f7b1c801c0dcb504e41f77dbe130f75d7568461754f4a` and no parity credit. The [original delivery comparison](/home/administrator/.local/state/epic13.L2V86rSb/history-final/delivery.json) `434475113a3e79ecd0f650d4ac162eb268769cb32cd73bae82d3ff347a422226` remains distinct from the successor. See [replay commands](../review/offline-replay.md).

## High-risk review corrections

The first comparison synthesized its own setup and pin. The corrected comparison reads the actual setup and contract version, checks the complete render and refuses stale sources. The original CLI import failed the repository path scan. The current CLI uses the renderer's root selection and passes both path checks. The production comparison requires a separate custody observation for the run, attempt, job, report hashes and source, then compares the canonical gate, completed bootstrap and deployed owner. A successful CI label cannot supply the artifact proof. No trusted issuer or hosted handoff was available. The inert checks carry no production authority.

[Pre-sweep 14-file inventory](/home/administrator/.local/state/epic13.L2V86rSb/close/first/cicd.sha256) SHA-256 `b84289fde12c8493dda57de0c93ac884f9772f9814d2ed58f40fbf730c34ac0b`, [patch](/home/administrator/.local/state/epic13.L2V86rSb/close/first/cicd.patch) `aad54d551ae8a3f57a982ee80338792a911f7df0dd9c359e1ed9f1ec3b70b304`. The local source tree is `581c1ba404ebde7138326b4ede74bd12906d0b43`. This is a measurement of uncommitted source. No delivery revision has been issued.

[Verification manifest](/home/administrator/.local/state/epic13.L2V86rSb/repairs26/verify3/evidence.sha256) SHA-256 `f5f178bf07adce8549364bfc35a6573181bc7f5bcb5b0d3dd8cd93420421efbf` and [final report](/home/administrator/.local/state/epic13.L2V86rSb/repairs26/verify3/review.json) `944cf9b170c7d09e3028598f9b3d7d1c687aab67a3fc14ed0e894b4371784ae4`. The locked suite passed **15 standalone and 18 with the Works export**, 18 distinct methods, zero skips. The action now resolves the reviewed 13.25 verifier. The six rendered digests, 25 observations and 128 plus eight blocked transition cases remain unchanged. The production render, deterministic check, pinned interfaces and actionlint passed in scratch.

[Repair report](/home/administrator/.local/state/epic13.L2V86rSb/repairs26/report.md) SHA-256 `f03f9353184cb664813ed1dfb68e14691b7c21c6311f8d0cfd2ef197d15e78ca` and [full manifest](/home/administrator/.local/state/epic13.L2V86rSb/repairs26/SHA256SUMS) `ff0f7a0598e981cebb5332c289b496e7aeaed92d682afa4f8c744b1008ca1b59`. All 46 distinct methods passed, including 21 inventory, five renderer and two legacy tests in addition to the 18. The nightly permit controls now use eligible targets. Removing just the two guards in private copies reproduced seven failures. The restored controls passed. A separate [integration repeat](/home/administrator/.local/state/epic13.L2V86rSb/close/verify-integration/review.json) reproduced identical review bytes. Local uv was 0.11.16. Hosted uv 0.13.7 was unavailable. The App inventory negative case warns about its intentionally empty nested fixture. The locked Works tests had no such warning.
