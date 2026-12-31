# Story 3.19 · Builds and EventStore compatibility · 2026-12-31 UTC

**Hold adoption for separate approval. Recommend Builds v6.27.1 with EventStore v8.2.0 for the ordinary 3.20 baseline.** Keep Platform's current Builds and EventStore gitlinks for that proposal. The verified producer already matches the Builds gitlink. The released Contracts DLL matches the one bundled with that producer. The direct EventStore source tree matches v8.2.0 under `src/`. Both alternatives restored, but the older catalog would put 8.0.0 back beside that newer source.

[Full identities and exits](matrix.json) · [Fixed SM-3 record](../../story-3-12-platform/2026-12-31/README.md) · [Adoption procedure](../../../eng/tuple-source-preparation.md) · [Package qualification](../../../docs/package-catalog-qualification.md)

## Two Platform revisions

SM-3 used `39bd15134c42c078ceacfea55f05c0286c969fee`. The current committed Platform revision was `9c7418764052fb207cbd864d755de1b2ce7a6de8`. Only Epic 3 ticket files changed between them. The 18 direct gitlinks, selected artifacts and refusals agree. The comparison excludes working changes. The SM-3 check exited 0 with seven open rows and six distinct cleanup receipts.

| Independent command or input | SM-3 | Current |
| --- | --- | --- |
| HEAD, Builds tuple reader, release tag jq, tag peel, catalog show and property grep | each 0 | each 0 |
| EventStore owner lock jq and provenance jq | each 0 | each 0 |
| Tool restore and version | 0, 0 | 0, 0 |
| File AppHost pins | 0 | 0 |
| Current audit only | 1 at `published-artifacts` | 1 at `published-artifacts` |

Both audits observed clean sources. The binding, local manifest, range `[6.25.1, 7.0.0-0)`, signed tool lock and real executor agree on 6.25.1. The audit independently read the catalog from the recorded gitlink and refused the publication before graph evaluation.

> Builds release tag v6.25.1 names commit 29b3dcba9735912b0e321dc5b2287313eb6d490e, but the recorded Builds gitlink is 2d3665a65ca6647b57537dffa4351f0e4e8e659d.

The AppHost check covers SDK and hosting references. It passes with each catalog. It cannot establish the producer, lock or release identity. The direct Builds store lacks v6.27.1. The sibling Builds tag and the official peeled tag agree. A missing local ref alone gives no conflicting commit.

## Five independent roots

**Read the [late refresh](refresh.json) together with the [first matrix](matrix.json).** The table preserves the first committed comparison. Folders and Projects subsequently changed their gitlinks. The last two rows below are superseded for current use.

Each domain uses its own committed tree. The Platform column gives its direct Platform revision, followed by that revision's own Builds gitlink and tool manifest. Platform itself uses its root. The CLI column gives the local manifest version and measured executor suffix. Full SHAs, direct tag availability, catalog pins, tool SHA-512s, CiCd revisions, caller refs and direct Platform package provenance are in `roots` and `tools` in the matrix.

| Root · recorded → current | Platform / its Builds / its CLI | Direct Builds / EventStore | Local CLI + observed source | CI source |
| --- | --- | --- | --- | --- |
| Platform · 39bd1513 → 9c741876 | self / 2d3665a6 / 6.25.1 | 2d3665a6 / 23bcf15b | 6.25.1+29b3dcba | own tuple-ci.yml checks the release against the gitlink |
| Tenants · 50463663 → d1bb6180 | e8bc84d5 / 1d72b642 / 6.25.1 | 91b9cfda → 2d3665a6 / 73f7c664 | absent at both | v6.27.0 → v6.27.1 |
| Parties · eb242e26 unchanged | 592e7084 / 2d3665a6 / 6.25.1 | 2d3665a6 / 23bcf15b | 6.25.0+4abb3245 | v6.27.1 |
| Folders · f7237679 unchanged | e03089e8 / 29b3dcba / 6.25.1 | 1d72b642 / bc45a64f | 6.26.0+1d72b642 | v6.26.0 |
| Projects · 72e01186 unchanged | b27394c7 / 0818c1c0 / 6.24.5 | 4abb3245 / 2ecaf16c | 6.23.2+7077a301 | domain-ci.yml at 6ad5854a (v4.48.2 locally) |

Both five-root inventories each total 66 direct references. Unchanged domain revisions share one measurement. Tool restore returned 0 even without a Tenants tool manifest. Running the local command returned 1 there and 0 in the other roots. The direct Platform lock hashes matched their cached archives in all five cases. Substituting a direct Platform CLI would hide the missing Tenants executor. Only Parties selected a module manifest in the managed CI configuration. The Parties store also lacks v6.27.1, and Projects initially lacked v6.25.0 locally. Both tags resolve to the direct commits in the sibling Builds store. Caller references describe declared inputs, with no inference about which executable ran in CI.

Tenants still lacks the local CLI. Parties runs an older producer and falls below its Platform floor. Folders matches its direct Builds source but its direct Platform selects another source. Projects falls below its Platform floor, and selects different caller, workspace and Platform producers. Its 6.23.2 catalog targets Aspire 17.0.1. The 17.0.2 refusal and later 17.0.2.0 assembly conflict remain distinct from the missing sealed native preparation. Recheck each owner through its own delivery process.

### Later committed inputs on the same day

| Changed root | Direct Platform / Builds / EventStore | Restored CLI | CI source |
| --- | --- | --- | --- |
| Folders `e19078500f342b893fe94b545a8326c43d22995a` | 39bd1513 / 1d72b642 / 7f5f4b8b | 6.26.0+1d72b642 | v6.26.0 |
| Projects `fb13ea2fc881ba7cebad348a9030889afab7cba7` | 39bd1513 / 7aba23eb / 7f5f4b8b | 6.23.2+7077a301 | 6ad5854a |

Folders changed 12 gitlinks and Projects changed 14, including EventStore.PackageMode. Both now consume the exact misaligned SM-3 Platform revision, raising Projects' Platform tool floor to 6.25.1. Both select CiCd `33d284fc`. Folders' direct catalog selects EventStore 8.1.0. Projects' direct Builds commit `7aba23ebf89913d35fc4d7b4c376f09729fadac9` shares the 6.27.1 catalog blob but has no corresponding sibling release tag at inspection. It cannot inherit the 6.27.1 release. The active EventStore source tree in these roots differs from the 8.2.0 release even though their manifest hashes match. Neither owner receives Platform compatibility credit.

## Released alternatives

| Identity | Restore 6.25.1 catalog | Adopt 6.27.1 tool |
| --- | --- | --- |
| Official tag, release marker, NuGet source and measured CLI suffix | `29b3dcba9735912b0e321dc5b2287313eb6d490e` | `2d3665a65ca6647b57537dffa4351f0e4e8e659d` |
| GitHub release | [499522029](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.25.1) | [505166127](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.27.1) |
| Catalog Git blob | `48e9074a76c5c0851e37ca2e6c47f4442e18f74d` | `960020a7672ceb053a34822870e12ba2f045bad4` |
| Raw catalog SHA-256 | `43d6d079ef654ad9662e1533f68fa4bc282a759b06b79e9280cfb78d9deb5a81` | `8652e3c43cb43f32700df147c5ca513e8e7a424c121146aeda24ee5be9756b13` |
| Signed Module CLI SHA-256 | `cd36817032b87ece1ef2a9e0a4e27d410c275be50b5e73001b072f21ab8ea403` | `e00e6ca73ae28c03aecc13754016fe9eeb126838642e48e2939f1cfa7f890dea` |
| Platform agreement | manifest, binding, range floor, executor, tool lock, owner lock and snapshots. Requires moving Builds back. | gitlink and catalog. Inside the range but requires a new exact floor, binding, manifest, executor and locks. |
| EventStore tag and Contracts package source | 8.0.0 · `2ecaf16cdea445be8310d0a1666528f8ddfd50a5` | 8.2.0 · `73f7c664e8323be142acf45e5019de3c5e33e31b` |
| Contracts DLL SHA-256 in signed package and packaged CLI host | `b3c5ca7785d57a0051fd42d9997bb02d35134bab21c775c8e62cfba3130b3792` | `52eeec47c2e9ed00507660987951e27b595288efde9a96d4375d339ca4848610` |

The verifier used the existing cache and retrieved the uncached 6.27.1 archive from NuGet in scratch. For each alternative it checked the official tag and marker, catalog Git object, 44 unified MSBuild consumer views and four Release package surfaces (Composition, CatalogBuilder, EventStoreHost and the run-built Parties references). Each produced 24 owner packages. NuGet signature verification, exact registration SHA-512 and nuspec identities passed. The owner release tags, declaration Git bodies and Builds release index agreed. The matrix lists every archive by ID. The 6.25.1 column also describes the committed lock.

| Owner | 6.25.1 | 6.27.1 | Changed lock entries | Snapshot byte change |
| --- | --- | --- | ---: | --- |
| EventStore | 8.0.0 | 8.2.0 | 8 | no |
| Tenants | 8.2.6 | 8.3.0 | 3 | yes |
| Memories | 4.4.0 | 4.6.0 | 4 | no |
| Parties | 4.2.0 | 4.2.1 | 2 | no |
| Folders | 2.7.5 | 2.7.6 | 2 | no |
| McpCli | 6.0.5 | 6.0.6 | 1 | no |
| Projects | 2.2.0 | 2.2.0 | 0 | no |
| Conversations | 2.6.1 | 2.6.1 | 0 | no |

FrontComposer moves 6.6.1 → 6.6.2 and the published Works default moves 2.2.1 → 2.3.0 outside this 24-entry closure. Both catalogs select Aspire SDK and Hosting 17.0.2, Aspire Hosting Dapr 17.0.0-preview.1.261120-0454, Dapr CLI and client 1.19.1, runtime 1.19.3 and Commons.UniqueIds 3.0.10. Memories' functional-retention profile still requests runtime 1.18.1. The active McpCli override is now 3.0.10, matching the inspected EventStore and Parties Contracts minimum. The SM-1 failure involved 3.0.9. These package probes exclude a full McpCli restore and its live client.

## EventStore and source checks

**Package refusal.** All eight locked EventStore packages (Admin.Abstractions, Aspire, Client, Contracts, DomainService, Gateway, Server, ServiceDefaults) identify 8.0.0. The snapshot, provenance and v8.0.0 release agree at `2ecaf16c`. Both release manifests and the direct declaration hash to `cc81780f0d8343e67387ee916c824df08f9a7eb0c805cedb8accd9de6c26bb53`. Version and commit still disagree with the active catalog's 8.2.0 at `73f7c664`. This reproduces the identity condition behind the recorded package `HXP020`. Builds checks version, release commit and released hash together in `CompositionDeclarationClosure.AuthenticateRelease`.

**Source failure.** The recorded source `HXP020` requested EventStore.Contracts 8.2.0.0 and reported `0x80131053`. The loader did not identify the already-bound DLL. The archive comparison establishes available bodies only. Direct source `23bcf15b2730e408a3cf2667663bda2960015d31` has the same `src/` tree as v8.2.0, `dd0bacb063f7a184cbfa933084a40b2ff416a44a`. The only whole-tree difference is `scripts/tests/test_deployment_probes.py`. The older release's `src/` tree is `ec9977306287217322e3e30c9ff8205a65ae545a` (193 changed files). The direct revision remains distinct from both release commits.

The existing current-source reader stops first at EventStore. Comparing every recorded source entry with the reader's in-memory result shows four discrepancies. The provenance digest still matches the recorded binding.

| Owner | Bound revision → direct revision | Active declaration vs bound |
| --- | --- | --- |
| EventStore | b9ab1f7f → 23bcf15b | identical hash |
| Parties | a8688a6b → ede14d89 | identical hash |
| Tenants | f7c7b7e6 → 25ce2e27 | changed, matches 8.3.0 |
| Memories | a276183a → 29f3715e | changed, adds platform-candidate to 4.6.0 |

Keep the Memories source and release declarations separate. Test the reviewed bound-read configuration with the actual source before handoff. No secret values were supplied. No runner, services, lifecycle or candidate attempts were started here.

## Decision for 3.20

1. Request separate selection and delivery approval for the 6.27.1 column. Recheck exact official identities and direct sources at pickup. Stop on any changed or unavailable input. Platform should keep `references/Hexalith.Builds` at `2d3665a6` and `references/Hexalith.EventStore` at `23bcf15b`. Never replace an active-source identity with a release identity based on equal manifest bytes.
2. Commit the approved pin inputs first. Set `eng/builds-tuple.json` to 6.27.1 / v6.27.1, `.config/dotnet-tools.json` to 6.27.1 and `hexalith-platform.json` to `[6.27.1, 7.0.0-0)`. Regenerate and commit `eng/builds-tool.lock.json` via `eng/builds_tool_lock.py`. Verify the released SHA-512 in the matrix and the exact executor suffix.
3. Against that committed selection, run `eng/owner_packages_lock.py`. Review `eng/owner-packages.lock.json` (20 changed entries), all eight snapshots under `src/Hexalith.Platform.Composition/Declarations/` (only `tenants.json` should change bytes), `provenance.json` (six owner identities), and the provenance digest update. Stage generated inputs. Regenerate `eng/current-tuple-source.json` last from the staged tree with `eng/prepare_tuple_sources.py binding`, verifying the four active revisions separately. Review and commit the generated set. Any wider delta requires investigation.
4. Require the clean release checks in [3.20](../../../_bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-align-platform-with-released-builds-and-eventstore-packages.md), including source resolution, actual Contracts origin and loaded hash, package reader observations, substituted archive refusal, secure binding, exact-source host, tuple and catalog CI and released Platform identity. CiCd and owners must align managed references against that release and repeat the five-root comparison. No approval or delivery took place here.

**Candidate limit.** 6.25.1's validator ends in `tool-qualification-authentication-unavailable`. 6.27.1 includes the protected workflow and qualification resolver. Its enrollment is empty, as is Platform's active publication index. Neither release provides the three authenticated records for this decision. Keep the 3.29 freeze before a candidate release and 3.30 requalification of the actual executor before the single Memories decision. Keep Parties and Projects excluded and hosted EventStore diagnostics baseline-only. The 544 historical passes do not transfer. Stories 3.9, 3.10, 3.11, 3.12 and 3.18 remain blocked. EventStore, Memories, McpCli, Tenants, Parties, Folders and Projects all remain open.

## Replay from Platform

Use Linux with the published Git objects in this Platform repository, direct reference stores, four sibling domain repositories and sibling Builds store. This run used Git 2.53.0, Python 3.14.4, jq 1.8.1 and .NET 11.0.101. Keep the fixed evidence present. Use the existing tool archives in `~/.nuget/packages` and read access to NuGet and GitHub. Scratch includes private tool homes, feeds, restores and audit outputs. The first runs used all 18 direct checkouts. The repeat uses only the six direct checkouts needed by the readers and reads other declaration Git objects from direct stores. Domain tool probes use detached copies and read direct identities from Git objects. No fetch or checkout occurs in the originals.

```bash
run-with-temp bash -eu <<'CHECK'
unset GH_TOKEN GITHUB_TOKEN
export GH_CONFIG_DIR="$HOME/.config/gh"
d=evidence/story-3-19-platform/2026-12-31
python3 -B evidence/story-3-12-platform/2026-12-31/verify.py
test "$(gh api user --jq .login)" = jpiquot
python3 -B "$d/normalize.py" "$d/matrix.json" > "$TMPDIR/base" 2> "$TMPDIR/base.local"
for n in 1 2; do
  python3 -B "$d/replay.py" --recorded > "$TMPDIR/$n.json"
  python3 -B "$d/normalize.py" "$TMPDIR/$n.json" > "$TMPDIR/$n" 2> "$TMPDIR/$n.local"
  diff -u "$TMPDIR/base.local" "$TMPDIR/$n.local" || test "$?" = 1
  python3 -B "$d/check.py" "$TMPDIR/$n.json"
  python3 -B "$d/replay.py" --refresh > "$TMPDIR/refresh$n.json"
done
cmp "$TMPDIR/1" "$TMPDIR/2"
cmp "$TMPDIR/1" "$TMPDIR/base"
cmp "$TMPDIR/refresh1.json" "$TMPDIR/refresh2.json"
cmp "$TMPDIR/refresh1.json" "$d/refresh.json"
python3 -B "$d/check.py" --controls
rc=0
python3 -B "$d/check.py" --gate "$TMPDIR/1.json" > "$TMPDIR/refusals" || rc=$?
test "$rc" = 1
grep -Fx 'CLI source mismatch' "$TMPDIR/refusals"
grep -Fx 'EventStore snapshot mismatch' "$TMPDIR/refusals"
CHECK
```

[Replay](replay.py) runs the ticket commands and retains their exits independently. [Root collection](roots.py) uses the committed readers, and [release collection](releases.py) checks published artifacts. JSON excludes timings, scratch paths, account details and raw logs. Use `--recorded` for the two fixed selections and `--refresh` for later domain commits. Omit both options to collect a fresh full comparison at current HEADs. A moved Platform HEAD requires a new comparison. The first unnormalized repeat differed at Projects' local v6.25.0 tag. It became available at `4abb3245` during the work. [Normalization](normalize.py) logs each direct tag lookup and local tool cache hit separately, refuses a conflicting tag and retains every published identity and hash in the comparison. A disposable conflicting Projects tag was refused by name. A failed download or missing tag cannot establish a conflicting publication. Keep the original matrix.

The offline command `run-with-temp python3 -B evidence/story-3-19-platform/2026-12-31/check.py --controls` checks the retained observations against historical Git objects. The [pair checks](check.py) start with the actual 6.25.1 executor and 8.0.0 release snapshot. In disposable observations only, cross the commit while holding the CLI version, omit the CLI, cross the release metadata despite equal declaration bytes, substitute the Tenants digest and omit the digest. A successful evidence check confirms the expected failures. The separate `--gate` reports incompatible inputs and must exit 1.

## Verification record

The positive pair exited 0. The five independent negative controls each exited 1 with the expected name. The gate exited 1 and identified the CLI source, snapshot, release tag, tool manifest, range floor, tool lock, four source bindings, six provenance records and 20 package entries. Four additional disposable matrix changes (missing tool hash, missing Folders CI refs, crossed declaration digest, crossed executor) each exited 1 and identified the field.

The focused reader suite passed 98 tests. Run it from Platform with `run-with-temp bash -ec 'cd eng && python3 -B -m unittest test_builds_publication test_builds_tuple test_builds_tool_lock test_current_tuple_source test_owner_packages_lock test_bound_builds test_current_catalog_view'`. Early harness attempts used an unsupported restore flag and then missed a Python import. Both stopped short of a full comparison. The retained replay uses a private flat feed to warm the tool cache and runs the unmodified ticket restore and version commands.

### Git status before and after

On `main` at `9c741876`, `git status --porcelain=v1 -uall` listed 96 existing changes before and 105 during final verification. The only additions were the eight files in this directory and the adjacent Story 3.19 ticket result. No staging, commits, pin, lock, owner, settings or remote writes. All disposable Platform copies passed clean status checks before and after. The local Git warnings about incomplete commit-graph files did not prevent direct object reads.

| Status scope | Before SHA-256 | After SHA-256 |
| --- | --- | --- |
| Full Platform porcelain | `0d9bb7849c851c4caac7a2973fdfb42582939deb330f22e168ba4543a8aeb56a` | `76fb2baa8bf76eb1d79d8ceef484c82c5c39276f70b6b60eb6c9981e2844f107` |
| Excluding these nine additions | `0d9bb7849c851c4caac7a2973fdfb42582939deb330f22e168ba4543a8aeb56a` | `0d9bb7849c851c4caac7a2973fdfb42582939deb330f22e168ba4543a8aeb56a` |

The status digest covers paths and status codes. The three SM-3 file SHA-256s also matched before and after. In README, observations and verifier order they were `f86fe19240c7094f3426dca1a00c508fe5e7d1e16d4ed971a76cd2864287b142`, `61458284df0ddc5d9e840cf77375bf59cbd57e1f73663ba376e8cd3fdf3e28de` and `705cfcc698a2084b6fdb50b8111173aa3ce841443e6f5bae1ddf4e924f9b6bbd`. Concurrent sibling activity changed working inventories in Parties, Folders and Projects, advanced the Folders and Projects commits as recorded above and moved the standalone EventStore HEAD from `3cd588b5` to `7790b360` during observation. The active EventStore comparison uses Platform's recorded direct object throughout.

### Repeated comparison

Both independent full replays and the normalized first matrix matched byte for byte (SHA-256 `2e01fe8a1b0f8f8e119e60970a64241175024787ba16abf5e711aec96d779563`). The sole availability difference was the now-present Projects tag v6.25.0 at `4abb324547789db4f304f0a56fda67b3f90f1866`. The two refresh runs also matched byte for byte (SHA-256 `348ca9d653839b49b004a4069a786312a955caf9f0b0dae89294327d7317273e`). At final comparison, the three unchanged current rows plus the two refresh rows matched all five local committed HEADs.
