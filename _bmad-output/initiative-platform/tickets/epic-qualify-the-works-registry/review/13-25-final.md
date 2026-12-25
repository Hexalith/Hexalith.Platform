# Story 13.25 final review and handoff

The [13.25 receipt](../tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md) records the first test pair. This supplement tracks the isolated release-guard successor, independent of concurrent work on the earlier branch. Offline only. `qualifying=false`, `publication=withheld`, `allowedActions=[]`.

## Compatibility

[Detailed G5 results](/home/administrator/.local/state/epic13.L2V86rSb/g525/report.md) and [reproduction](/home/administrator/.local/state/epic13.L2V86rSb/g525/REPRODUCE.md) include source and closure checks. The following SHA-256 values identify the files under [g525](/home/administrator/.local/state/epic13.L2V86rSb/g525/).

```text
8ac754f4c2b507951888260308bdc5f46fd09cae3eb683ce902fce4871b8dae2  final/report.json
5824e3562155fd316e572599875d661bfef1eaac6734a447494273de84b5b29c  final/inputs.sha256
2e50649e925e92f32e38a18adf22bf7788923123d321a9449dc8ad52ff188c29  SHA256SUMS
4d5b651f623154ae9d89f21c3fc7f2da1d2066f8fc237eed1f8b69769840217d  works-g5.sha256
f53b00eac92f317efb008b1aec3a89011f6d162875541f916acee6d7dbea4322  works-g5.patch
d01ea7f61cb478c480b178977d0337c1e7f6aac0337a03adf929db7e75adc99f  graphs.json
cfa6fcfdece2901929fbb0d812b0f73c0b8b7cc81be2d013a70d66ea807ee21c  other-signatures.json
5f2171c834314ff3fc426d2e8ff48451f41f8922595e32ca1cad9de03bfe3254  old-control/reviewed.json
```

- The verifier uses a private snapshot distinct from the original product. All **35** Python controls passed, comprising 19 from the current port, 12 recovered checks and four additions. **15** policy, **22** golden and **4** harness-refusal rows passed without skips. The xUnit inventory can overlap package cases. The diagnostic and clean repeats count once.
- Two reader directions used eight measured DLLs per reader. Both starts covered all 20 intents, six protected legs, six fence refusals, six occurrence vectors and four historical shapes. The historical reader discarded authorization and lacked five commands and six events. Exclude it and verify rollback before a new writer. No writer clearance.
- The restore graphs include all nine IntegrationTests EventStore identities. Additional signature checks cover historical, serializer and tool inputs. Serializer 2.0.7 was produced by `1aec95842214d0e165ae403033305478de10c336`. Its debug revision has seven differing files and no source delta under `src/`. Separate builds produced different local Works binary hashes. Each reader verified the original bytes for its own run.
- The NU1903 control rejected 18.1.1. The selected catalog supplies 18.1.2. The CLI refused missing cache, two overrides, changed goldens, changed protected tests and changed Builds catalog. Both same-label Client substitutions failed. A first shared-memory attempt stopped at `source.dirty` during contention. A diagnostic retry was stopped. Both independent private namespace runs then passed.

## Staging

[All 60 staging and package methods](/home/administrator/.local/state/epic13.L2V86rSb/packages25/staging-final3/suite.txt) passed, SHA-256 `1b03049508e551602806b76fbe2fe200b1d4ceb1d23b9853732b565e593319cb`. All 58 previous names remain. The additions reject a same-label binary swap and old action, changed verifier or stale pending request. All ten archive digests changed across the distinct diagnostic attempts. Keep each attempt independent. [The reconciled summary](/home/administrator/.local/state/epic13.L2V86rSb/packages25/summary.json) hashes to `74681a3a02d0b15ef6d24a80ec6011654d13420ac802e8a6fedd4030949e9b35`. The two incomplete capacity-limited jobs are excluded. The optional ShellCheck executable was absent. Bash syntax and Ruff passed.

## Joined binding

[Independent joined trial](/home/administrator/.local/state/epic13.L2V86rSb/joined25-original/trial/joined.json) SHA-256 `349af3d177ee674c34874ebe77a667959a19d63d1f3de12cfac7f575e7c445fa` consumes the **13.25 original** report `6434e74732bc3de1de32f90452971509ca66c63514d6c499bc64b018dbc81a33` and ledger `1ea3712be82df26f0a249203e5666d2f554e2486151e5a8c468be5aa415f6e3d`. [The retained inputs](/home/administrator/.local/state/epic13.L2V86rSb/joined25-original/SHA256SUMS) hash to `a1ee1a6b3403c22022660318ae2abc8e0c585ef8fe1b338563bf04460976e2ac`. Cache snapshots were checked separately for this attempt. [The 45 graph measurements](/home/administrator/.local/state/epic13.L2V86rSb/joined25-original/trial/graphs.json) hash to `ea88ee0ae7fc922a50ddfcb208dbeaa3ef5e973cd373dbc309acb343eefb6d2e`.

- The retained 13.11 harness committed to unsigned archive hashes. Signed packages require both NuGet's content hash for the restore graph and the raw SHA-512 for the archive. The adapter verifies both for all nine EventStore libraries and checks the five Works packages against their own ledger. No source substitution in package mode. The Development provider and live caller stay out of scope.
- Five startup cases, one binding export, nine cases in each of two modes and one prebuild gave **25 executions of 15 distinct cases**, zero skips. Each mode contains the five original cases plus four caller checks. Both starts yielded 54 observations apiece per mode. The 20 intent digests matched 13.11. The catalog digest is `2c11761e46d07895e25413535b6c25a1664b008b75c1dc7a4bfae2dfe223e9b9`.
- Seven builds retained audit mode all, level low and warnings as errors in the measured restore graphs. No NU19xx diagnostic was accepted. Existing CS0618 and MINVER1001 messages remain visible. The first export missed the caller-validator directory. The corrected copy includes `infrastructure/works-registry`. An early 13.26 run stopped at the missing import and has no joined credit. Ten verifier checks and three mutation refusals are separate controls.

## Final successor

The review uses [Works feat/registry-13-25-final](../../../../../../works-registry-13-25-final/) on the same product. The earlier 13.25 evidence retains its own tree, raw verifier, diagnostics and archive ledger. The two sets must stay separate. The [12-path inventory](/home/administrator/.local/state/epic13.L2V86rSb/final-owners/works.sha256) hashes to `d24858d131c93f206152a38bc8afa17cd2b4c6328af15cff70f68bc6730717c4`. Its [patch](/home/administrator/.local/state/epic13.L2V86rSb/final-owners/works.patch) hashes to `369f449fcfb5e830f0583a717dece1d5eca1ed5525d39bfbd517ec60f55c8cd4`. The uncommitted source tree is `00fc404c844ab51588e46af36edbda43ea3eb082`. The seven-file staging subset has manifest hash `a555253556e0ad96440783bf41ac160021f0ea3ad369e97bd59cf72cbcc0ca9f`. The diagnostic verifier hashes to `3d544aa247da07ec02467f63592d8cf1eb85b4baa816c268393362b96fdd1148`. A separate Create fixture rebinds its input digest in scratch.

| Check | Result |
| --- | --- |
| Source and authority | The original rehearsal inherited the caller's Git working tree and index. The final rehearsal strips those overrides before any Git operation. A caller-owned canary and index remained unchanged throughout the full replay. |
| Compatibility | [Final report](/home/administrator/.local/state/epic13.L2V86rSb/g525/repair25/report.json) SHA-256 `a5bec77c90373ba51c0d9e3854e260b6ac9cb465a218ff3f9f7985e56a4e0c6d`. The verifier inputs retained SHA-256 `5824e3562155fd316e572599875d661bfef1eaac6734a447494273de84b5b29c`. All 35 verifier controls and 15 policy, 22 golden and four harness-refusal rows passed again with zero skips. Exclude old readers before enabling a new writer. |
| DLL identity | The prior verifier accepted three same-label runtime substitutions and a missing transitive entry. The final validator compares all Works runtime copies and the relevant external dependencies with their original archives. The eight passing package-input checks are part of staging. |
| Audit custody | The original adapter accepted a mutated cache before or after a build. Independent controls now prove refusal in both windows. Each build requires four source and five restore hashes on entry and exit. |

[Repair evidence](/home/administrator/.local/state/epic13.L2V86rSb/repairs25/SHA256SUMS) SHA-256 `6cab869159985093cb802b8b2ad603811e7707070234b90c80de22e1724c80f8` includes the [repeat instructions](/home/administrator/.local/state/epic13.L2V86rSb/repairs25/REPRODUCE.md). ShellCheck was unavailable. Ruff, shell parsing, Python compilation and diff hygiene passed.

## Intermediate reviewed recording

The pre-sweep control uses [this attempt](/home/administrator/.local/state/epic13.L2V86rSb/selection/packages25/reviewed/) for comparison only. No archive bytes, signature, operational identifier or authority were exported for reuse. The scratch exercise models the private handoff. The recording publisher never contacted a registry. Each of the five consumers ran from packages. Collection, build, draft, outcome, authentication and recording all matched the same ten archive hashes. The unit inventory contains 919 passing IDs, zero skips. The declared 2.3.0 remains an observation of the reachable tag history.

| Input or evidence | SHA-256 |
| --- | --- |
| [One pack per ID](/home/administrator/.local/state/epic13.L2V86rSb/selection/packages25/reviewed/packs.json) | `69b223f84cc73ae370305b0f7e52de63cfaac6ddf54c7bec16c1607765e10bea` |
| [Producer report](/home/administrator/.local/state/epic13.L2V86rSb/selection/packages25/reviewed/report.json) | `e41b19d7273781774b13da6ccaad6e263cad5230c6ef95fb8d1ab94698295b30` |
| [Ten archive digests](/home/administrator/.local/state/epic13.L2V86rSb/selection/packages25/reviewed/release-artifacts.sha256) | `15e0dc6ba00f793d169b4b96d2be2f32fcd5c4e5d2cf8348f092a7fc529790ec` |
| [Six matching stages](/home/administrator/.local/state/epic13.L2V86rSb/selection/packages25/reviewed/comparison.json) | `b7f6f69071688630c73ac45be7ad04794c4ba89b8cf1305156185db8355f477d` |
| Original inert ZIP | `3bf6de796f17aff11ec5643df6b50d0092264ca2d57e4037b9e2bef75a8a59f7` |
| Scratch Create inputs | `8191fd664b89749a5fec1493ccf596a9220abe55cccd3a8a6b0742e414b33579` |
| Scratch Create request | `53ebad9939a7d2d74505c5b91fbdbf073f3c46d1ddd1d54df3b4c1945c11bc40` |
| Rebound test verifier | `7b938fb8824554f87ebe46a95298f5ca9bf788c8534b4e5217cc231584b01970` |

The immutable action and verifier for a real operation still require a separately reviewed owner revision. The synthetic accepted delivery and test check identities cannot fill those gaps.
