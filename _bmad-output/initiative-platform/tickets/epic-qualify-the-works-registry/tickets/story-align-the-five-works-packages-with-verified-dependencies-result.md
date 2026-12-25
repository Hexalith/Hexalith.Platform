---
title: "Align the five Works packages with verified dependencies"
ticket: 25
status: in-review
interactive: false
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
baseline_revision: "e509ba0644442ad62c91f2a83b6e92668e896c3f"
---

## Scope and input reconciliation

**All five package checks passed offline. Release and writer clearance remain withheld.** `qualifying=false`, `publication=withheld`, `allowedActions=[]`. Evidence paths below start at [the isolated evidence directory](../../../../../../../../.local/state/epic13.L2V86rSb/).

| Input | Reconciliation |
| --- | --- |
| Works | The two board snapshots `fb4afb77` and `85ab423a` disagree with their EventStore gitlink. The newer local `7a67fca5c272e42ad7f328f51ccf1c94e219cfa5` ports G5 to 7.5.1. Existing commit `e509ba0644442ad62c91f2a83b6e92668e896c3f`, tree `068823f24e49c648a771da47c007c745aa5d5c83`, updates both props and source-debug declarations to 7.6.0. That exact product passed 19 original verifier tests but the integrated G5 check refused `source.Builds`. See [before](../../../../../../../../.local/state/epic13.L2V86rSb/g5-before.json), SHA-256 `2a507aa0d6595d54615afc1228cb3fbe9384130d632036ade377a4f91aa10115`. |
| Builds | Distinguish the Works catalog 6.23.4 `82ffd84987ea2acc46319bb44edcc413bae9404c`, published tool 6.23.2 `7077a301e6156e21f0f5fdf74d9cc3c6e8a2ac73` and isolated enforcement overlay. The released catalog does not contain this enforcement. |
| EventStore | Local lightweight v7.6.0 points to `7642e92e54ded6f5337a0ab8f86929b34c1ce515`, tree `756610f0ef5f2dff9072bf962bfcd9c66c06c94d`. Its producer uses Builds 6.23.2 and CLI 6.21.0. Verify producer and consumer independently. |
| Other references | Works retains Platform `068262f9be09673440c01917004329a2f98aab35`, serializer source `ddf6878c4b028d14be099692340027299b2b03a4` and CiCd gitlink `e76b37197bd15833566afa3066cb39364b4d71f2`. Local delivery comparison uses `9c83133d8d4f6bec1876c7965251518ff514e713`. A later coordinator has not been selected. |

## Producer and historical evidence

- [13.22 replay](../../../../../../../../.local/state/epic13.L2V86rSb/history22/evidence.sha256) SHA-256 `3a04b4d7bba5c12f66d55e01c414d5dfc8a732563454a80108c310820ce9b160` reproduced IntegrationTests NU1903 on YamlDotNet 18.1.1 and the 18.1.2 correction with 31 Python checks, 15 policy, 22 golden and four harness-refusal rows. This control uses 7.4.0. Repeat from `../works-registry-13-22` under the same cached snapshot.
- [Package signatures](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/signatures.json) SHA-256 `d28de0fe458f5b628e2efc6ce96f3907765b2f8e16a20aaa47e17664edda5eec`. Gateway archive SHA-256 `658716889979fd300932c522a44c19431e1cd63dfc5611198ccc2c1a6bef5e87`, Server `abd76a8dada55630be9fda9da74904f27606264270fbed15a8539a01d4b7847a`.
- [Package-only consumer](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/consumer.json) SHA-256 `e068635977999756bcf404c5f6eeb53ffe23ef66acf4a1b0120b8b1a1d441b28`. Rejected 7.5.1 Gateway, same-label Server with producer `964bf9c0` and a different DLL claiming `7642e92e`. [Signed assembly replay](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/signed.json) SHA-256 `aa737613a64c27712436d747ae94f742f58c9026d0907097825b6bfb17df45b1`. Six classes, 159 cases, zero skips.
- [Producer evidence and reproducible commands](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/REPRODUCE.md), [manifest](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/SHA256SUMS) SHA-256 `ced1039ba0a0d7a33d74e6ef050d48b190ba97f1b9f8a3b7e3a85d0c7bd5e7af`. SDK 11.0.100 loaded the expected signed libraries in the isolated consumer. All 16 cached package signatures verified, covering 13 EventStore packages plus Commons and the two tools. The seven owner archives and Aspire matched the eight Platform lock hashes. The 95-package closure is in the report. Verification depends on current cached revocation and advisory data. Expiry requires a fresh authorized cache snapshot.
- [Tagged build](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/source.json) SHA-256 `42f9bfaaeb7cca33d8451572d4a1b440b9aa82d7899d69eec7aae075e29a7b2a`. Source, copied signed outputs and direct package consumption passed the **same 159 cases**. These include 27 receipt, 43 restricted-human gateway, 12 command archive, 36 status store, 18 retention and 23 effect identity tests. LiveSidecar only compiled in Release with zero warnings and errors. The isolated test build differs from the signed binaries. No reproducible release build or trusted source CI is inferred. [Producer reconciliation](../../../../../../../../.local/state/epic13.L2V86rSb/producer25/provenance.json) SHA-256 `4773ba9fcbfb77db4b1dbda6b89e712555da731578fa2fbb78ec28a845e6c11a`.
- [Staging inputs](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/binding.log) contain the offline manifest, canonical inputs, pending request, action, verifier and dependency digests. The disposable fixture revision and run are unusable as policy bindings. The original 13.20 action and stale request cannot supply the reviewed input. The staging coordinator is distinct from the tested Works product.

## Remaining owner evidence

EventStore must supply trusted producer CI, G1 evidence for joint receipt and event persistence, conflict handling and restart durability, rollback and cleanup. The Development provider still needs measured state.redis v1 with interruption, cancellation, lost replies, strong reads, replacement and physical expiry. AD-26 still requires Dapr inventory, production PostgreSQL v1 append protection, role separation, Kafka, catalog and issuer binding, restore, exact-source qualification and maintainer acceptance. The disposition remains WITHHELD. Never admit a new writer alongside historical readers that lose authority.

## Product and package evidence

The tested product remains `e509ba06`. The two independent coordinators are `7a67fca5` and `85ab423a` with the reviewed staging overlay. The uncommitted successor is [Works feat/registry-13-25](../../../../../../works-registry-13-25/scripts/). The product manifest `tools/release-packages.json` has SHA-256 `ed539fbdd6b0fdef383b06c35de958e989dfcfd06ed4cf9cf399c8e502065a53`. Its five IDs are Hexalith.Works.Contracts, Hexalith.Works.Server, Hexalith.Works.Projections, Hexalith.Works.Reactor and Hexalith.Works.Testing.

The highest reachable stable tag observed locally was `v2.2.1` on `a4ba074bba204baefc290c29827cd7eab26bc5a4`. The reviewed version rules computed **2.3.0** for all five. A patch increment was refused before pack. This observation does not reserve a version. The package graph contains 37 packages and eleven restore graphs. The external package delta from the frozen fixture is EventStore.Contracts 7.4.0 to 7.6.0. IntegrationTests separately exercises the Gateway and Server graph. The named unit inventory remains **919** with SHA-256 `ee53a23208f663e16e7ca8066c7bc8e9a05c40f1612a811c11dff8375eb9e27c`. Three long display labels each occur twice. The 919 case IDs are distinct. These names represent 916 distinct label strings.

| Offline control | SHA-256 |
| --- | --- |
| [Seven-file staging inventory](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/works.sha256) | `216ed1f265ff5baee365fc939e9bdd195d562b0347c7599106339fa191d61dc2` |
| [Seven-file patch](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/works.patch) | `fe9f81d0f0c9abc7bdb712e4935e3fcb33bf161c98c24bf716ee7167c25bc969` |
| Staging manifest raw bytes | `0b26bb496b74edc78c0dd5d9078df7122440576fbd3dfc22a07be8c847e282d2` |
| Canonical inputs | `02884350020746890fb106796e0ee47a4c9ce9e42b7b9b20c2d210edad5491ff` |
| Diagnostic pending request | `e5bce136783ea7817d8fd55f6e3fd87136c23834c394414234108d35ad37b8d1` |
| Composite entry `python3 -IB` | `e7af2a3d01633f439f1f23b6b7caaab065e4a475614b57332632dbf95e168de5` |
| Diagnostic verifier | `abdba538c443351c57b4fa37118ebc85fbbf1e9f22584221f59ec73acb95ab4b` |
| [First nine-test create comparison](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/create-summary.json) | `c4081bec2b8276829f56e97ab7108bf6311dc5e1a947fc4dd64ea56f53c62816` |
| [Original report](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/create/report.json) | `6434e74732bc3de1de32f90452971509ca66c63514d6c499bc64b018dbc81a33` |
| [Original ten archive digests](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/create/release-artifacts.sha256) | `1ea3712be82df26f0a249203e5666d2f554e2486151e5a8c468be5aa415f6e3d` |
| Original ZIP | `c4f68cc8fc6eaf41dee3248fb9a5a7257930f867d046f20f04229aef69562bda` |
| [Six matching stages](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/create/comparison.json) | `8141154df17d14022b4ec4686c27ad5c832ba30e90ed4160c6737cf808e06359` |

All nine create methods passed with zero skips. Trace and independent ledger comparison verified exactly five pack processes and five separate package-only consumers. Collection, build, draft, outcome, authentication and recording publication used identical bytes in this attempt. The new 13.26 render requires a distinct pending request and a fresh isolated rehearsal. Never combine either rehearsal with the 99.x diagnostic packages or the earlier frozen control.

## Verified selection and scope

The original driver expected the Builds **6.23.2** commit as a direct reference. [The corrected verifier](../../../../../../works-registry-13-25/scripts/verify-registry-g5.py) checks the actual Works gitlink against the **6.23.4** tag, tree `739612595e3d2158ce0cfbecb26785d8a0162b89`. That catalog supplies EventStore 7.6.0 and YamlDotNet 18.1.2. The published CLI stays at 6.23.2. The EventStore producer's catalog and tool remain distinct. The correction preserves the historical selection and refuses any other direct reference.

[Replaying the complete patch](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/trees.log) on the original Works product gave tree `de657966368524f85acb05e7757f24461e3a7ecf` with all twelve changed files. [Full patch](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/works.diff) SHA-256 `c1c6ceeeb01a9348c8cddb478dd25dcac0f6ec79e88bbb23f9afc4ef1ddf6629`. The seven staging files alone give tree `2406bc0f6fef285c7c6d42f2dca4077792dbcfa8`. The four verifier inputs give tree `43845ac2fad30a605d842d900aa53d337798878c`. The fifth G5 file launches that private fixture. All three are local tree measurements. Only product tree `068823f24e49c648a771da47c007c745aa5d5c83` supplied the code and tests for the five packages. Neither a coordinator nor a diagnostic tree may substitute for it.

## Verification & AC proof

| Check | Evidence and observed result |
| --- | --- |
| E13-REQ-01 · producer | [Fresh package-only checks](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/eventstore.log) matched the 95-package closure and all 159 tests across six classes with zero skips. They rejected the older Gateway, a Server labelled 7.6.0 from another producer, and different bytes claiming the right producer. [Signatures and lock checks](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/identities.log) and [the serializer analyzer](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/controls.log) matched the local archives. A repository signature and a lightweight local tag cannot establish trusted source CI. |
| E13-REQ-01 · graph | [Local identities and audited graphs](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/verified-inputs.json) match both props, both source markers, source-debug pairs, the unchanged Platform reference and four delivered CiCd blobs. The serializer 2.0.7 package producer is `1aec95842214d0e165ae403033305478de10c336`. Its debug gitlink differs in seven files, none under `src`. The selected IntegrationTests and Platform.Composition restores retained 174 and 136 other packages respectively, plus centrally managed YamlDotNet 18.1.2. |
| E13-REQ-02 · compatibility | [Fresh clean replay](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/g5-replay/report.json) SHA-256 `00d610b8ec06334c1794fa31682a9de5560e5396febbd0270724a811c7dbcef0`. Both reads matched their writes on eight measured assemblies per reader. The historical 7.0.1 reader loses authorization on the four shared shapes and lacks five commands and six events. The successor preserves historical bytes without inventing authority. Both starts cover all 20 intents, six protected legs, six fence refusals and six occurrence vectors. The 15 policy, 22 golden and four harness-refusal rows passed with zero skips. Six locally built Works DLL hashes differed across G5 runs. The signed DLLs and outcomes agreed. |
| E13-REQ-06 · refusals | [35 verifier controls](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/g5-replay.log) retain the 19 ported and 12 restored tests. [Four additions](../../../../../../../../.local/state/epic13.L2V86rSb/g525/lineage.json) cover source pairs and markers, overrides, product versus verifier identity and Gateway or Server swaps. [Seven fresh negative reports](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/refusals/results.sha256) reproduced the real 18.1.1 NU1903 refusal and rejected a missing audit cache, lower SDK, local candidate, changed golden shape, protected input and catalog. Both loaded Client substitutions refused. |
| E13-REQ-01 · packages | [Reconciled staging and creation](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/reconciled.json) matched five consumers, ten archives, eleven restore graphs and 919 passing named cases with zero skips. The [60 discovered methods](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/staging-final3/suite.txt) include 15 staging methods. All 58 previous methods remain. Two additions cover a same-label runtime swap and stale action, verifier or request. Both diagnostic coordinator attempts used 99.0.1. Their ten hashes all changed on rebuild. They remain separate from the original 2.3.0 creation. |
| E13-REQ-06 · custody | [Three guards and an independent 2.3.0 pack refusal](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/controls.log) confirm a second pack cannot replace the original. The [create comparison](../../../../../../../../.local/state/epic13.L2V86rSb/packages25/create/comparison.json) uses distinct canonical inputs `4fa338be9ac8b871a4d9f2073db47fd336c66306c8d2886ca1fb4135bb577913`, request `d064a0b6c645722281a4e9cdb559f93dfc1703674cb74fa4158ee10b07f7469f` and verifier `5b97ba5f37580d9f712497102dd5f091abbf2790aa383a30bb3c0830e90cf2a6`. These simulated bindings carry no release authority. |
| E13-REQ-02 · joined modes | [Verified joined inventory](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/audit/joined-check.json) and [full report](../../../../../../../../.local/state/epic13.L2V86rSb/joined25/trial/joined.json) SHA-256 `349af3d177ee674c34874ebe77a667959a19d63d1f3de12cfac7f575e7c445fa`. The original 2.3.0 ledger matched both modes, the standalone writer, the two imports, five startup tests, one binding test and one prebuild check. Each mode passed nine Identity cases including four caller additions, with 20 identical intents and 54 observations per simulated start. Zero skips. Seven builds audited 45 graphs with no NU19xx findings. Writer and startup recorded CS0618 and the standalone build recorded MINVER1001. |

[Per-package evidence](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/audit/five-packages.json) records the original primary, symbol, DLL, probe and assets hashes for Contracts, Projections, Reactor, Server and Testing. It binds the six recording stages to attempt `68621361-ad9b-4974-bdef-391ba49cdf35`. Three signed-content and ledger controls, seven selection changes and six cross-check mutations refused. No original archive bytes were retained outside scratch.

## Reproduction and limits

Use [the resume evidence directory](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/) on the verification host. From Platform, run the following to verify the retained results with local objects and caches. Every disposable verification uses `run-with-temp`. Rebuilding creates distinct evidence.

```bash
R="$HOME/.local/state/registry-13-25-resume.wE4wDvOS"
out="$(mktemp -d "$HOME/.local/state/registry-13-25-check.XXXXXXXX")"
bash "$R/recheck.sh" "$out/results"
(cd "$out/results" && sha256sum --quiet -c "$R/audit/results.sha256")
```

[Repeat the isolated jobs](../../../../../../../../.local/state/registry-13-25-resume.wE4wDvOS/implementation.md#reproduction) with the reviewed audit and revocation caches. Ruff, Bash syntax and whitespace passed. ShellCheck was unavailable. Earlier incomplete staging and joined attempts receive no credit. The joined adapter distinguishes real NU19xx diagnostics from compiler switches and resolves the offline validator's local import. It verifies both the raw archive and NuGet content hash. No shipping code or audit setting was changed to obtain a pass.

**Handoff withheld.** Works must exclude historical readers before any new writer. EventStore owns the outstanding trusted producer, G1 and AD-26 evidence above. Builds must supply an enforcing release and hosted custody. The accepted delivery still selects automatic parity. Any future render or product change requires fresh binding and evidence. Keep 13.18 blocked, 13.13 waiting, 13.1 open, 13.2 held and Step 5b NO-GO. No release, live qualification, race, recovery XML or owner decision. This work stops at 13.25.
