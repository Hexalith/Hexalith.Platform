# Package catalog qualification

[Current tuple preparation](current-tuple-preparation.md) documents the
authenticated Platform checkout and Builds pin. The current inventories require
the exact counts in `REQUIRED_TOTALS` of [`eng/run_tuple_ci.py`](../eng/run_tuple_ci.py).

Parties declares one package profile per project. Run the integration suite
from the verified Platform checkout with the pinned module CLI:

```bash
dotnet hexalith-module test --mode package --profile platform-package \
  --manifest references/Hexalith.Parties/module/hexalith.module-manifest.v2.json
```

The runner authenticates the committed owner declaration, actual test entry,
source mapping, and Builds declaration closure. Platform prepares the mapped
Parties source in Release using the selected catalog's packages and seals the
resulting binaries and private reader inputs. The reader verifies the loaded
published dependencies against the owner package lock and the measured owner
bodies against the run-bound Release build.

## Owner package admission

The generated `eng/owner-packages.lock.json` is the single integrity source for
published owner packages. Each `{id, version, contentHash}` entry names one owner
package of Platform's package-mode surfaces at the version the pinned catalog
selects, with the base64 SHA-512 of its exact `.nupkg` bytes. Composition refuses
before any run effect, naming the package or assembly, when:

- no lock entry exists for a selected package;
- the lock entry names another version than the catalog selects;
- the archive in the package folder actually used differs from `contentHash`;
- a loaded DLL differs from its `lib/<tfm>/<name>.dll` archive member.

The routing catalog reader receives the lock path and its restored package
folders instead of a cohort name. Its receipt lists, for every owner body it
loaded, the lock id, version and `contentHash`, the archive member SHA-256 and
the loaded SHA-256 (AR-12). Composition re-derives each record from its archive
and member. The `platform-package` current-owner observation keeps `sdkBodies`
(the four mapped SDK digests) and records the expected/loaded pair of every mapped
owner body under `ownerPackages`. Run-built
Parties bodies keep their run-bound authority. To adopt an owner release, commit
the version bump (pins, gitlink and tool lock) first, then regenerate and commit
the lock; the generator reads the Builds and Parties gitlinks from `HEAD`:

```bash
python3 eng/owner_packages_lock.py           # after the committed bump; then commit the lock
python3 eng/owner_packages_lock.py --check   # CI: refuse a stale or tampered lock
```

See [adopting an owner release](../eng/tuple-source-preparation.md#adopting-an-owner-release).

Platform resolves each released dependency tag from its catalog-selected
repository before launch. It gives Aspire the immutable Linux/amd64 manifest
digest and checks the owned container's configured reference and loaded image
ID against that manifest and its configuration digest. The run-owned catalog directory retains
`released-images.json` and `current-owner-observation.json` for the integration
suite. These observations and the existing cleanup report describe the run's
baseline. Candidate acceptance still requires its independent policy and evidence.

Use `lifecycle-package` for an independently owned lifecycle run and
`attached-lifecycle-package` for its attachment project. EventStore package
tests retain their authenticated additive Tenants owner and declared topology.
Historical observations below retain their original release identities.

Docker with Buildx and the Aspire and Dapr versions pinned by Builds are needed
for live package execution.

## Historical signed producer and Tenants 7.0.5 tuple

The remainder records earlier tuple-specific preparation and measurements. Its
old pins, replay requirements and positive-control accounts are historical,
including the retired `PlatformPartiesPackageReaderTests` and
`eng/tuple-ci-suites.json`; they are not current preparation instructions.

The additive code selects genuine [Tenants 7.0.5](https://github.com/Hexalith/Hexalith.Tenants/releases/tag/v7.0.5)
at `d88aef6b52d7e8a2e2d81132b1d76b7e1d1f0f35`, published by normal
[release 42245346373](https://github.com/Hexalith/Hexalith.Tenants/actions/runs/42245346373)
after exact-source [CI 42239774184](https://github.com/Hexalith/Hexalith.Tenants/actions/runs/42239774184).
The declaration remains byte-identical. Current-Parties uses a new private
reference name with SDK `4.1.0`, Memories `3.0.25` and McpCli `2.0.1` unchanged.
Both private Tenants `7.0.4` maps and all historical public maps remain separate.

The distinct `private-eventstore-package-test-4.1.0-tenants-7.0.5` reader has
only six signed bodies. Runner admission requires the actual parent-key proof,
exact declared EventStore `platform-package` test, package mode, Development
Linux/x64, tenants-only expansion, two authenticated declarations and three
servers. Public version selection still refuses `4.1.0`/`7.0.5`; neither private
purpose authorizes a full public Parties consumer or a general launch.

The active producer is genuine [Builds v4.44.11](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.11)
at `567604b616613ba429be0609636d805db776a709`, published by successful normal
[release 42252030945](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42252030945)
after exact-source [CI 42249566014](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42249566014).
The exact tool pin and supported floor are `4.44.11`. The signed archive SHA-256 is
`3fa63148745f75ac80bbb60bbf602b39a73bbf1ade07ffe9911f73937e0cfb89`; the complete admitted validation pair is
AppHost `f4a9cb4c9cd81579ccdcec7e40d4254219d5afeb7f7c28dcc5d566164bd0df2d` and Tooling
`c1d319f7c5a5f33219bbe8437f95ff169318ef5265c5827591c547623171c8db`. Catalog blob is
`e47b3ff72c2d7adac0c100b38279ba069501cdc1`, catalog SHA-256
`4b65841e1a3152707edcb4c98f368462084ebdcfcf8bbc1af44dc12483f88bf8`; inventory SHA-256
`a55b4fdd755125589092ec0f8f04f8ba19d2f0281d3d7a5b8215ba701d79ebf2`.

The source inventories at that stage registered 315 current cases and 349 legacy
controls. Same-code L/M proof and exact-source hosted validation were requirements
of that historical replay workflow. The replay requirements have since been
retired; the recorded observations grant no current native or cleanup acceptance.
Package measurement and component checks grant no public-consumer or candidate
acceptance. The prior producer preparation below retains its own original facts.

The measured signed Tenants Contracts DLL SHA-256 is
`adedcc49d81f2ceb6855f365dddb05e8f1f550e303c5f0e92c4d3153ff672d45`;
Server is `e84f4b22485c5db4866636558488e387132369583483b0334839c1bcf66b95ad`.
The unchanged declaration SHA-256 is
`1588f3428ec29296c452fdd35bf95146142315aad3ad8ceb934e7a791f1fb522`.
Both private purposes bind these published image **index** digests, retaining
the existing table scope rather than substituting architecture-child identities:

| Server | Released tag | Index SHA-256 |
| --- | --- | --- |
| Tenants domain | `registry.hexalith.com/tenants:7.0.5` | `1ba6ff9dd0623817d667bd46229dd0ba34a23ffc51d48c889d3e67f474bec22a` |
| Tenants API | `registry.hexalith.com/tenants-api:7.0.5` | `f4707de77c595977d5b7913b4e6119aed407da3c72475ba13b46e9e302d1ef7b` |

The standalone private reader verifier executes the real reader source against
signed public packages. Its output and refusal cases establish reader behavior
only; the generated reader still needs the genuinely prepared producer checkout,
and EventStore's declared runner tests must observe native effects and cleanup.
The frozen `public-702-provenance.json` fixture authenticates the historical
`7.0.2`/Memory23 bytes independently of the current checkout. Existing historical
controls select `HistoricalPublic()`; current-only controls select `CurrentTest()`.
Neither synthetic fixture grants runner authority.

## Previous Builds 4.44.10 preparation

The current private reference preparation binds genuine [Memories v3.0.25](https://github.com/Hexalith/Hexalith.Memories/releases/tag/v3.0.25)
at `246157a7ff8e2dcd8d356c833a77a02514490d2f` ([release 42134622308](https://github.com/Hexalith/Hexalith.Memories/actions/runs/42134622308))
and genuine [McpCli v2.0.1](https://github.com/Hexalith/Hexalith.McpCli/releases/tag/v2.0.1)
at `aa2845edbea23444a1d362060b8d0f5dc05a132e`. Both Memories bootstrap images
actually contain the measured public SDK `4.1.0` bodies. The historical public
reader retains Memories `3.0.23` and McpCli `2.0.0` as explicit build inputs.
The earlier measured Memories `3.0.24` reference bodies/images remain preserved,
while the current private purpose refuses them. Genuine Builds `4.44.10` supplies
this reference selection and its measured paired validation bodies. The issuer
retains legacy grant aggregates and supplies the exact canonical tenant, domain
and permission sets requested by each caller; it adds no authority. Publication
alone grants no M25 runtime acceptance.
This publication does not replace fresh same-code current/legacy CI, unchanged
native runtime execution, persisted effects or exact cleanup. Public artifact
measurement and source equivalence alone grant no current runtime qualification.

The current private owner preparation uses `platform-current-package`, measured
Release bodies from active Parties source, and authenticated released SDK `4.1.0`,
Tenants `7.0.4` and Memories `3.0.25` references. Its exact Parties declaration is
`d9c193b0e7b61601b8fcceb906b5dafe4769a1b9d7538a6ce164b4aa0840b348`.
No public Parties/7.0.4 cohort is admitted by this preparation. M selects genuine
[Builds v4.44.10](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.10)
at `f4e908206f2d6481c0ced6b7d4e62e28dcf3b330`, from successful normal
[release 42223647770](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42223647770)
and exact-source [CI 42221243284](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42221243284).
Its current tool pin/floor are `4.44.10`; catalog blob
`2eccd7598d0e243b308fa504ef6f23724125d542` and SHA-256
`91ad525c4eb88e21d5f168115c9ea2143f7996526032687ede99cfdc37647825`
bind the released SDK4.1/T704 reference selection. Signed AppHost
`0795a6f45a68a78856670327f85549ef4173652780f31533d3342e2ea07529cf`
is admitted only together with actual adjacent Tooling
`c43e11474ce0d269e1492d0924d826538b3cb871869669ac23744a5f2f687632`;
the historical pair remains separately admitted and cross-pair mixtures refuse.
Historical public body/image authority maps remain finite and unchanged.

The current primary profile requires 271 cases, including real private-reader,
reference, declaration and running-owner refusal controls. The same-code legacy
source separately requires all original 349 cases on the genuine old tuple;
its nine historical public-reader cases do not earn current reader credit.
Shared implementation and documentation must match across the actual committed
sources, with only eight bounded metadata differences. Neither lane's counts,
source equivalence nor old catalog/image receipts replace current native persisted
effects, observed artifact identity or cleanup. Genuine new public Parties
package/image qualification is a separate post-publication obligation.

The previous Builds `4.44.6` producer and its complete signed pair remain
historical evidence in [the retained tuple record](current-tuple-preparation.md#previous-published-builds-4446-tuple).

## Historical SDK 4.1 / Tenants 7.0.2 public qualification


This proposal binds published [Builds 4.44.3](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.3)
at exact source `fc2122240a39f03628c04fa8433e5eece90b8b4c`, from successful
[release 41998213500](https://github.com/Hexalith/Hexalith.Builds/actions/runs/41998213500).
The signed archive, Tooling, catalog and inventory identities are recorded in
[`eng/builds-tuple.json`](../eng/builds-tuple.json); the exact local pin and
supported floor are `4.44.3`.

The new closed public-reader variants are
`eventstore-4.1.0-tenants-7.0.2` and
`parties-3.0.0-eventstore-4.1.0-tenants-7.0.2-memories-3.0.23`.
They require the actual signed SDK `4.1.0` and Tenants `7.0.2` bodies. Historical
SDK `4.0.4`/Tenants `7.0.0` authorities remain separate; mixed version pairs,
unknown authorities and changed bodies remain refused. M23, P3 and
Hexalith.McpCli `2.0.0` keep their authenticated owner bodies. External
ModelContextProtocol packages have separate identities and do not relabel that
proprietary owner; absent supporting assemblies confer no execution evidence.

Current release provenance binds EventStore source
`dbc6e7e08d605ba6c6c790e3e08a15dc8bbdec8a` and Tenants source
`143cec60a3f5bb1831fa57f35c510880ceb788d8`, with unchanged authenticated
owner declaration bytes. Current active Parties test source is
`bb2783120c0eed620e3d4f52a2ebaf6aa510126f`, with declaration `40cee6ce...`;
the released P3 backend and its `86002eeb...` declaration remain distinct.

The new Tenant image variant uses released `7.0.2` tags and these exact
Linux/amd64 manifests. The historical `7.0.0` map below is preserved.

| Server | Immutable manifest SHA-256 |
| --- | --- |
| Tenants domain | `adfcad2eea7c0b59e2936a62131c7925af518f1331a4e9fec0071da55874caed` |
| Tenants API | `2922e0b1eb7b115bac472479213ca46d84c26ac4917b1d53854034618179c2e4` |

All original 293 controls remain enrolled with 47 new public-body and predicate
controls plus two existing current-cohort image-refusal cases, for 342 required cases. The actual signed AppHost validation projection
suppresses only claim allocation; ordinary execution retains the full original
plan and claim binding. Boolean byte predicates treat typed authority refusal as
false; strict verification continues to throw before owner reflection/factories.

Source/component qualification, the exact-head hosted gates and real native,
cleanup and manual lifecycle qualification remain separate. No candidate, native
or whole-story acceptance follows from publication or preparation alone.

## Historical 4.44.2 / SDK 4.0.4 / Tenants 7.0.0 component record

The following records the previous qualified inputs and observations. Its older
source pins, case counts and present-tense proposal wording are historical.

A gateway-only SDK declaration has no compiled business owner. It cannot create a
valid empty routing catalog. A fresh SDK package qualification may explicitly add
the released Tenants owner with Builds `test --with-owner tenants`. The SDK's
production declaration and native test facts stay unchanged. Selection preserves
every declared dependency; it does not remove Memories from a default or domain
composition that already requires it.

The existing additive package profile remains:

- A Development run on Linux/x64, owned by a fresh EventStore package test.
- The canonical additional owner set is exactly `tenants`.
- The complete server closure is EventStore gateway, Tenants domain and Tenants API.
- The Builds catalog selects exactly EventStore `4.0.4` and Tenants `7.0.0`.
- Released declarations retain their existing authenticated source commits and
  snapshot hashes. Supplied declarations must still match a freshly authenticated
  closure and the measured published snapshot bytes.

The key-bearing runner entry point verifies the purpose-bound owner request and
creates a private in-memory proof. Ordinary `Compose` options cannot provide that
proof through serialized fields. Admission rechecks the actual source mapping,
Platform root, environment, declaration paths, selected suite and plan metadata
before image probes or resource allocation. Candidate reuse and attachments remain
unsupported for expanded-owner qualification.

The loaded SDK and Tenants Contracts files must match the measured signed public
packages. The reader verifies all four SDK dependencies plus Tenants Contracts and
Server before reading owner attributes or invoking adapter factories. Version
strings alone do not grant capability. Unknown profiles, foreign owners and changed
artifact bytes refuse before catalog output. These package DLLs remain distinct
from the image owner DLLs; image binaries are never installed into a NuGet cache.

Tenants images retain the released `7.0.0` tags and are pinned to these observed
Linux/amd64 manifests:

| Server | Immutable manifest digest |
| --- | --- |
| Tenants domain | `sha256:2f4ab155bc4d33e4b16f1bc8995c45de83503bd8ad99d2c7e46ebbef382b6c42` |
| Tenants API | `sha256:2969ad3f75b154566567dbd6a8f55dd8a64364cbec6fed96398e921379dde9b6` |

Both official image configurations identify source
`1b2c71b0e3cc5b16745f87aa7f1bc2c0ac8ffc27`. Their actual host assemblies contain
the required domain/generated REST catalog registration and receiver calls. The
image Contracts/Server DLLs have different bytes and MVIDs from the signed NuGet
DLLs. A bounded compiled-reader comparison produced identical canonical catalogs
for those two owner inputs; that observation is compatibility evidence, not a
claim that their binaries are identical or that every runtime request is proven.

The earlier Memories `3.0.18` output did not qualify the full Parties profile. Its measured domain
image omits EventStoreExtensions. That omission alone does not demonstrate a
missing runtime dependency: the actual domain capture uses compiled owner
contracts, installed receivers and empty intent admission; the public adapter
factories run in the catalog reader and gateway. The independently authenticated
`3.0.23` image/source measurements preserve this distinction. They establish no
real wire, bootstrap or health qualification.

This proposal adopts published [Builds 4.44.2](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.2)
at exact source `ae68c59bd2f4145a23ccf68c3711f98eaf62195f`, produced by normal
[release run 41798378661](https://github.com/Hexalith/Hexalith.Builds/actions/runs/41798378661).
The [recorded tuple](../eng/builds-tuple.json) binds the actual signed archive,
embedded Tooling, inventory and catalog; the local tool and supported floor are
both `4.44.2`. This catalog genuinely selects Memories `3.0.23` and FrontComposer
`4.7.6`, while SDK `4.0.4`, Tenants `7.0.0` and Parties `3.0.0` retain their
existing released provenance. Published package bodies remain separate from
image bodies and active test source.

The required source profile contains 271 cases: the existing 201 E/T, token,
source and analyzer cases, 37 Parties proof cases, three real mapped-owner cases,
and 30 full entry/reader cases. The latter 33 additions actually executed without
skips after coherent tuple adoption. Each full negative first proves its genuine
positive baseline. Fresh exact-committed-source execution of the complete profile,
the four-SDK matrix and real runtime qualification remain separate gates.
The test-output receipt binds actual output bytes to the executing OS and
architecture; local component results never replace hosted tuple qualification.

Component tests, signature checks, compiled-owner comparisons and reader refusal
controls are supporting evidence. Accepted package execution still requires the
normal published tool/source bindings and a real package run. The 600-second
startup bound, all health checks, writer-protocol cutover condition, source/byte
guards and exact-run cleanup remain mandatory. No package runtime or Works Story
4.9 acceptance follows from this preparation alone.


The finite ordinary Parties source proposal adds a separate full-cohort boundary.
It now adopts the genuine Builds `4.44.2` publication and exact Memories `3.0.23`
provenance. Its source/component controls preserve the existing E/T and token
boundary; source proof and probe doubles do not establish live compatibility.

The profile selects Development Linux/x64, a fresh ordinary Parties package test,
and only its actual `platform-package` or `lifecycle-package` suite. Parties
already declares EventStore, Tenants and Memories: the plan has no additive
QualificationOwners or binding. This keeps the existing ordinary same-job
attachment path available; the separate expanded-owner attachment refusal is
unchanged. Real attachment/lifecycle qualification remains pending.

The public key-bearing `ComposeRun` entry receives the parent's private signing
key after Builds checks its run plan and declaration. An ordinary plan has no
issuer MAC. A separate nonserialized in-memory proof binds that trusted handoff,
its complete options/plan/mapping, actual declaration and selected test files,
private materialized catalog inputs, model/seed files and clean source revisions.
It records the active Parties HEAD and refuses even a clean revision advance that
retains manifest/project bytes. Ordinary serialized `Compose` cannot supply the
proof. Parent admission checks the loaded SDK plus Tenants, Memories and Parties
Contracts before image probes; the child reader independently checks all twelve
public bodies before owner attributes or adapter factories.

The complete closure is gateway, Tenants domain/API, Memories server/domain/clock/
telemetry and Parties domain. No Mcp or extra/missing server is admitted. The
catalog must select SDK `4.0.4`, Tenants `7.0.0`, Memories `3.0.23` and Parties
`3.0.0`. The child cohort is
`parties-3.0.0-eventstore-4.0.4-tenants-7.0.0-memories-3.0.23`; the original E/T
cohort remains separate. Changed public bodies, unknown owners/cohorts, version
labels without measured bytes and default/unbound options confer no authority.

| Role | Measured identity |
| --- | --- |
| Active Parties test declaration | `40cee6ce4b82902d994b8c2a1baa0629dab33e8f2afc5c8687214fc1dab1641b` |
| Released Parties backend declaration, source `639d6e98b496429eb0490d1f8feeec97bd1a3280` | `86002eeb916c77bd753a3c618ce394125794baf421315604c9f551b762624504` |
| Memories declaration at source `82c0aa0a7046d7bd91569ac1c9a38a3ed0386d0f` | `56f6dc8134d3f7cea06910e923a4736a450e00241e8e4a565ac9226897881840` |

The two Parties declarations differ only by the additive lifecycle suite; their
production fields match. The released backend is never relabelled as containing
that suite. Memories declaration bytes are unchanged from M18; its provenance
must change only with the genuine published catalog.

| Full-profile server | Linux/amd64 manifest SHA-256 |
| --- | --- |
| Tenants domain | `2f4ab155bc4d33e4b16f1bc8995c45de83503bd8ad99d2c7e46ebbef382b6c42` |
| Tenants API | `2969ad3f75b154566567dbd6a8f55dd8a64364cbec6fed96398e921379dde9b6` |
| Memories server | `f8684c3d8a084a5bc357ec13e9c7c5294a350d73f570b585f5fb2bfde3d9904b` |
| Memories domain | `fb0190a1fc5ffdbdcf9cf5d4941ef81600bde23d38840058f695b52623870f5e` |
| Memories clock | `b64505ee27cfd455f7efe730831a72688ca92ef6b49fd904eb0e68abdd38e54f` |
| Memories telemetry | `ee01a024abb17a7d465ba8fe5fbb626114b7fb380fc521a5fa7531ca514d548a` |
| Parties domain | `25e4a03cfcc932f01fd9e66be647305c572a4c7d7e0a680db710cb9579bf783b` |

The unadmitted reader component compared public and measured image-owner variants
at 70 routes and 46 intent policies. Its fixed instance root is an observation,
not an unconditional runtime root. Image and public DLLs differ and remain in
separate custody. Backend SDK/client versions differ from the public reader;
actual Tenants API/domain, Memories server/domain/clock/telemetry, Parties and
gateway cutover/receiver/health and persistent native operations must still pass.
No service, native, lifecycle, parity, candidate or Story acceptance follows from
source/component preparation.


At that historical stage, full-entry and production-generated reader controls
were prepared in `PlatformPartiesPackageEntryTests` and the since-deleted
`PlatformPartiesPackageReaderTests`. They were unconditional positives for that
recorded tuple. Their fixture first required the actual
loaded public M23 Contracts body, then the collecting
Platform repository with its actual clean root-declared Parties and Builds
checkouts. Normal Platform-owned workspace resolution and catalog materialization
produce the mapping and accepted published catalog. This binds the active Parties
entry and committed gitlink separately from the outer Platform root; it requires
no invented consumer release tag or synthetic/legacy mapping fallback. The fixture changes no source pin, creates no Git metadata and starts
no service. Its probe responses are deterministic component doubles; they do not
claim fresh registry/image inspection.

Those cases were registered in the now-retired `eng/tuple-ci-suites.json` with
these historical observed counts: 21 entry, nine reader and three mapped-owner cases, retaining
all 238 previous cases. The original M18 prerequisite failures and the first
three reader-fixture failures remain historical evidence. Version/assets refusal
now mutates the reader's actual direct Memories.EventStore reference; all twelve
public bodies, including transitive Memories.Contracts, remain independently
verified. The ordinary duplicate control reintroduces a genuine Parties package
after normal source reconciliation and requires the unchanged HXW005 guard to
refuse it before unrelated active-source restore. No assertion or guard is waived.
Reader output retains the actual public-body, catalog and mapping identities.
At that stage the full source profile still awaited exact-head hosted execution.
Those component observations did not qualify native, attachment, lifecycle or
wire compatibility; current reader controls are linked at the top of this guide.

The prior direct Parties source `f1bf359383b225df14ac2b98bcc6f8a8479c9437`
selects the released backend declaration `86002eeb...`. This isolated draft now
selects the already reviewed and merged lifecycle test source
`f1f33f8de655d9aa9307bafba128b0c7ea5c2570`, whose actual declaration is
`40cee6ce...`. Compared to the prior pin, production `src/` and all non-test
manifest fields are unchanged; only the lifecycle suite and its source are added.
This source prerequisite does not relabel the published P3.0.0/backend639
artifacts or their released `86002eeb...` declaration. Canonical accepted pins and
the Parties caller proposal are untouched. The genuine M23 Builds publication
and this isolated tuple/provenance adoption are recorded; exact-head hosted gates,
normal Platform publication and real reference/lifecycle qualification remain pending.

## Works Registry offline rehearsal

Run [the Registry package rehearsal](../eng/rehearse_works_registry_packages.py)
in an isolated Linux checkout with SDK 11.0.100. Set `WORKS_REVIEW` to the
13.10 review checkout with its six-file delta on `f52027da`. Set
`EVENTSTORE_REPO`, `BUILDS_REPO` and `PARTIES_REPO` to absolute paths to local
repositories containing the selected commits. The [source helper](../eng/prepare_registry_rehearsal.sh)
checks the patch hash, reconstructs the disposable Works snapshot `dd9e4181`
and selects EventStore `25f11e44`, Builds `bdd9c38a` and Works' direct Parties
revision `48760d1d`. The rehearsal rejects other owner revisions and local
overlays. The report lists Platform's deployment gitlinks separately.
The local cache must include the locked Builds tool, SDK advisory summary,
NuGet audit pages and external dependencies. Disable network access for the
job and keep the original cache available for reads.

From the Platform copy inside `run-with-temp bash -eu`, use a fresh output directory and retain
the selection report outside the temporary workspace.

```bash
source eng/prepare_registry_rehearsal.sh
python3 -B eng/rehearse_works_registry_packages.py \
  --works-root "$WORKS_ROOT" --eventstore-root "$EVENTSTORE_ROOT" \
  --output "$TMPDIR/rehearsal"
python3 -B -m unittest discover -s eng -p 'test_rehearse_works_registry_packages.py'
cp "$TMPDIR/rehearsal/report.json" "$EVIDENCE/registry-rehearsal.json"
```

Run the three catalog checks with the same Builds export. Set
`HexalithCatalogOfflineEventStore=$EVENTSTORE_ROOT` and use the cache-only
`RestoreConfigFile`, `RestoreSources`, SDK home and `NUGET_HTTP_CACHE_PATH`
from Works' `scripts/verify-registry-g5.py` function `offline_restore` in a
separate job directory. Use a private package cache with the original signed
archives matching `eng/owner-packages.lock.json`. Check the SHA-512 before
using an archive from the local NuGet HTTP cache. Keep the shipping lock intact.

The owner CI entry is `python3 -B eng/run_tuple_ci.py --suite registry --evidence "$TMPDIR/rehearsal"`.
It runs the same command and requires the complete test selections. Existing
published tuple suites keep their independent counts and checks.

1. The rehearsal records base revisions and local changes, packs the selected
   EventStore manifest projects, then builds Works IntegrationTests with the
   local candidate switch. It packs the five Works packages from that build
   and independently builds the Works executable with the standalone
   [writer import](../src/Hexalith.Platform.EventStoreHost/WorksRegistryWriter.targets).
   That opt-in import selects all four packaged Works dependencies in place
   of their project references. The writer graph and binaries must match
   the verified archives.
2. Five actor startup cases run without a listener. A separate test emits the
   writer catalog and the launcher import. Source and package Identity tests
   submit the four permitted and sixteen excluded commands through authenticated
   MVC, poll corresponding status, read both streams and check private authority.
3. Before the package build, the rehearsal removes its producer exports. The
   Protection host keeps only the data plan checked against Platform's recorded
   EventStore revision. Both import paths require the selected Release packages,
   owner revision and UI symbols. The package reader checks an isolated lock
   against the restored archives and loaded assemblies. Both test selections
   must agree on all twenty command intents computed from the installed
   adapters and the catalog digest. An
   additional startup check calls registration and verification on each
   compiled host without invoking its entry point. It checks private authority,
   the writer's Server bytes and the actor's catalog observation.

Disposable versions and locks are nonqualifying. The standalone package binding
requires an explicit Works version. Release adoption, exact-source CI, provider
qualification, operator approval and writer clearance remain separate. This
command never starts the launcher or invokes the live diagnostic.
