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

This section records the pre-integration measurement. Use [Final integrated inputs](#final-integrated-inputs) and its joined recording for the policy review.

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

## Final integrated inputs

Use the following evidence for the 13.27 worksheets. Earlier observations above are independent controls. Product `e509ba0644442ad62c91f2a83b6e92668e896c3f` and the retained Platform test reference are unchanged. The final [12-file Works inventory](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners/works.sha256) has SHA-256 `14f314d3daddebd13e7d8b21c4ec6af8a5ab4c57c4125923b2d878d9e2e8c8fb`. [The patch](/home/administrator/.local/state/epic13.L2V86rSb/bound-owners/works.patch) hashes to `8fd0e1f047a9180daae5ae78559df2ca5a372dd944f9e7f2f6aff1642352d61c`. The full uncommitted Works tree is `775f812ce1c059ec4b87261af35dee53a8ad4f2d`. The [seven staging inputs](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/works.sha256) hash to `904cf9f7b74a9a78e0a1336852f736ff38593a63ad728b0d25b3c945ff7a4c05`. Select the sealed Builds worktree explicitly through `BUILDS_REPO`. Its 12-file preparation inventory hashes to `7e701729d18dff3d7658b4383bf62cf82a93762f7b16e8ad7a443eb9d97d2387`.

A separate review of the original 13.25 worktree had added stronger G5 controls. After inspecting the exact differences and reproducing the remaining gaps in the isolated successor, we retained the strict controls. G5 checks physical output identity and final input integrity before publishing a passing report last, without overwriting existing evidence. Historical NU1903 validation now rejects an unrelated warning with the same code. The wrapper is tested with substituted Gateway and Server DLLs. The signed package and serializer checks agree across runs. Only the six locally produced Works DLL hashes varied between the two reader pairs.

| Evidence for the final attempt | SHA-256 |
| --- | --- |
| [G5 input inventory](/home/administrator/.local/state/epic13.L2V86rSb/g525/integrate25/inputs.sha256) | `859e30239664647e488f0e0779472bd96173e9b5dab4157d81b46558880cca95` |
| [G5 unsigned report](/home/administrator/.local/state/epic13.L2V86rSb/g525/integrate25/report.json) | `3a2a38feb97d192d508b45611875c3b307306043508ebf01a37e2c4dbb750585` |
| [G5 repairs and controls](/home/administrator/.local/state/epic13.L2V86rSb/integrate25/SHA256SUMS) | `c7ed0f645ef94d9fa27bbb14c1be9bf0e77ac660d5bfe7db71cf69b85bd6e538` |
| [Creation report](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed/report.json) | `03d6b29a5754173c1826c9333acd91f9ded490a40d1232a5214aaaff7daa3254` |
| [Ledger of all five packages and five symbols](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed/release-artifacts.sha256) | `8953ae56fe9eec9ee72e925bd30803093659f87e478b313084909854fe8fe246` |
| [Original ZIP and six stages](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed/comparison.json) | `a8871d9c84c1b1c4f2833d8a3f880e2686eeeaac2c172aa460550989394f7e8d` |
| Inert ZIP digest | `4220b37f74bc3928c7257fe2ca34afa7b8c5e18622289034be0e0f50bc40f9ae` |
| Scratch Create selection | `608a3c28dbbad1463a03cf4990002052a7b83ad2f8823b3e0ac564b530b5877a` |

[Full G5 results and commands](/home/administrator/.local/state/epic13.L2V86rSb/integrate25/result.md) cover 35 Python tests, 15 policy, 22 golden and four controlled refusal cases without skips, nine launcher checks and seven negative CLI reports. The earlier exploratory scripts-only export missed required source and Git inputs. A full checkout supplied the measured evidence. The graph still requires reader exclusion.

The [additional joined controls](/home/administrator/.local/state/epic13.L2V86rSb/joined25-final/REPRODUCE.md) showed that a correctly labelled extracted serializer or YamlDotNet DLL could previously differ from its verified package. The final adapter binds the cache and copied binaries to the final G5 measurements before tests. Four graph, six command and five result challenges cover overlapping cases. They are separate from the product and Builds totals.

### Joined consumption on the selected attempt

| Evidence | SHA-256 |
| --- | --- |
| [60 staging methods](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/staged-reviewed/suite.txt) | `1b03049508e551602806b76fbe2fe200b1d4ceb1d23b9853732b565e593319cb` |
| [Two independent 99.0.1 diagnostics](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/staged-reviewed/results.sha256) | `438548d4eacaa3fda272046330ecfa61b760b5ac161fef4ab6bf8fe40d72940f` |
| [Final source and package observations](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed/joined.json) | `3c6dadb236be1faeffb3b338ec0dfb3186a7db56173ccfd0ab28845bfe998cb3` |
| [Exact nine-file set including the joined observations](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/sealed.sha256) | `450707cc59b417426ff59849e06da26d7b30e287347e24d1838763cff586fe18` |
| [Separate nine-method creation regression](/home/administrator/.local/state/epic13.L2V86rSb/last/packages25/full-review.sha256) | `2fc5484cbab1164e744f527eea64ea54f1385eed868a1de288d75813b398fbbf` |
| [Independent reconciliation](/home/administrator/.local/state/epic13.L2V86rSb/close/summary-final.log) | `b73bd84a58c42cf684d10e5d45ae7e17d6c6f0c935d7c8e6bae71015ed7ea2b0` |

The final selection retains the exact 919 passing IDs, 916 distinct labels and zero skips. There are 60 staging controls including the 15 staging methods, covering the original 58 plus runtime substitution and stale binding. The product test set has no delta. Five package consumers matched the archive and assembly version. All five primary and five symbol archives remained identical at collection, build, draft, outcome, authentication and recording publication. Each attempt packed each ID once. The regression ZIP `ba1704d35cd5a608a21e69ee94d2c40d701c1bdd62932ea4ead246d057888b2b` stays separate from the selected ZIP above.

The single selected attempt supplied the same feed to both joined modes. Five startup cases, one binding export, nine per mode and one prebuild gave 25 executions and 15 distinct cases, zero skips. Both starts in each mode reproduced the 54 observations and all 20 expected intent hashes. The catalog hash remained `2c11761e46d07895e25413535b6c25a1664b008b75c1dc7a4bfae2dfe223e9b9`. Seven builds and 45 graphs retained auditing for all dependencies at low severity and warnings as errors. All 14 cache snapshots matched the four original and five active advisory pages. Fourteen cache observations and 14 copied runtime DLLs matched the G5 archive checks. Counts across suites and repeated attempts are intentionally separate.

This supports assessment of EventStore 7.6.0 on the selected local inputs. Owner trust, adoption, reader exclusion, an immutable release action and verifier, the enforcing Builds release, accepted delivery, hosted qualification and production remain outstanding. See the [common blocker matrix](../epic-qualify-the-works-registry-result.md#blocker-matrix) and [offline replay](offline-replay.md). No version was authorized or reserved.
