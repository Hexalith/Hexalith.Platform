# Hexalith.Platform

## Candidate-only tuple preparation

Builds is pinned by released version: the current pin is in
[`eng/builds-tuple.json`](eng/builds-tuple.json), [`.config/dotnet-tools.json`](.config/dotnet-tools.json),
[`hexalith-platform.json`](hexalith-platform.json), [`eng/builds-tool.lock.json`](eng/builds-tool.lock.json)
and the `references/Hexalith.Builds` gitlink. How preparation fails closed on them
and how to adopt a release are described in
[adopting a Builds release](eng/tuple-source-preparation.md#adopting-a-builds-release).

PRs, main pushes and explicit candidate dispatches resolve and execute only that
candidate. Source release requires `resolve-sources`, `tuple` and `tuple-verdict`,
plus the unchanged catalog gates. Both source resolution and current execution
must succeed. A failed, cancelled, skipped or missing prerequisite makes the
combined verdict fail. Prepare the current source binding only when owner
gitlinks or package provenance change; documentation-only changes need no
additional ref. See [candidate preparation](eng/tuple-source-preparation.md).

The current Parties declaration uses `platform-package` for the Release built
from the mapped owner. Its dependency images are resolved from the verified
catalog to immutable digests, with expected and loaded container identities
recorded by the run. The lifecycle owner and attachment keep their own
declared profiles. See [package catalog qualification](docs/package-catalog-qualification.md)
for execution and evidence details.

The current tuple requires the exact `current`, `base` and `extensions`
xUnit execution counts in `REQUIRED_TOTALS` of [`eng/run_tuple_ci.py`](eng/run_tuple_ci.py), each
with exact group counts and zero skips. The extension lane also starts the
signed fixture host with a disposable Dapr sidecar.

Owner packages (EventStore, Tenants, Memories, Parties and McpCli) are admitted
through the generated, CI-enforced `eng/owner-packages.lock.json` of
`{id, version, contentHash}` entries. Composition and the routing catalog reader
check each archive against its `contentHash` and each loaded DLL against its
lock-verified archive member, and record both identities. Adopting an owner
release is a committed version bump, then `python3 eng/owner_packages_lock.py`
(it reads the gitlinks from `HEAD`) and a commit of the regenerated lock; see
[adopting an owner release](eng/tuple-source-preparation.md#adopting-an-owner-release).

The current collector targets .NET 11 with the SDK and owner versions resolved
from the pinned Builds catalog and verified against the owner lock. Historical
package fixtures retain their original provenance. The `eventstore-extension-package`
profile runs the signed Platform fixture in its finite EventStore, Tenants and
Memories cohort. See the [fixture publisher and qualification guide](eng/test-extension-release/README.md).

## Historical preparation records

The records below are historical. They describe their original subjects and past
requirements, including the schema 1 binding fields, hash-pair admission,
per-release catalog tables and owner package byte tables that Story 2.14 retired. Their L/M, 349/412 and
reader-companion obligations are retired by Story 2.13; archived qualification
and broker tags remain evidence.

### Historical signed Builds6.0.3 tuple

The producer was genuine [Builds v6.0.3](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v6.0.3)
at `99f7c86072ca7b35e3fbbaee4606a559a847805a`, published by successful normal
[release43628367692](https://github.com/Hexalith/Hexalith.Builds/actions/runs/43628367692).
The exact tool pin and range floor are `6.0.3`, with upper bound `7.0.0-0`,
roll-forward disabled and `candidateAcceptance` false. Catalog Git blob
`1968f12adb9151062915ab32cb76c5b9dbbc2a36` has raw LF SHA-256
`01219d064fc1c375879312f543aa649c6aaef344be054cf4c80571825ca59b41`.

Only this exact producer source/catalog/publication admits the new binding.
The finite named SDK4.2 Platform and Parties contexts retain Tenants7.0.7,
Memories3.0.27, Parties3.1.1 and McpCli2.0.1. Unknown generic contexts observe
Tenants8.0.0 with the existing SDK5.1/Memories4 defaults. The explicit current
SDK4.2 collector still selects the complete 4.2/7.0.7/3.0.27/3.1.1/2.0.1 family.
Public package/declaration/image provenance and exact6.0.0/1/2 controls retain
their own identities. Crossed producer sources and ranges remain refused.

That historical preparation required immutable companions and exact-source tuple/catalog
qualification. Its 478/97/9 and 412/349 execution profiles, six catalog rows and
normal source publisher formed the gates for that source; companion execution was
retired by Story 2.13.
Publication and these component observations grant no candidate or native acceptance.

### Previous signed Builds5.2.2 consumer-context preparation

The producer was genuine [Builds v5.2.2](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v5.2.2)
at `02ed624aa19781cac75d2c9112940e9bd830441a`, from successful normal
[release43455256492](https://github.com/Hexalith/Hexalith.Builds/actions/runs/43455256492).
The exact tool pin and range floor are `5.2.2`, with upper bound `6.0.0-0`,
roll-forward disabled and `candidateAcceptance` false. Catalog Git blob
`5e75107dc795be7176ee5cd9b88cada0545ae326` has raw SHA-256
`bb94e8d4bf659c84cc73357ac2d337aab4036550668150730e003d1abbd27986`.
The typed shared consumer context selects the authenticated finite Platform
view for declarations and MCP package pins. SDK4.2.0/OpenAPI2 and every
historical tool cohort remain unchanged.

The [published pair receipt](docs/implementation/builds522-validation-pair.json)
records both official NuGet signatures, SHA-512 hashes, source identities
and exact original publisher payload comparisons. The Module archive SHA-256
is `8ab5a70ad3989d8b58da0fa2097d9d1792220a879030db4fcbe0060d42325acf`.
The additional complete validation pair is AppHost
`e1557fbb763fc388d0e911c839505ae1205a92d02f564ddbb2b4516bddccc709` and Tooling
`1af7014c36c50bbb021f5c29b6360c9cbeefb91669b556d2c0c604c8f8d738ec`.
All twenty historical pairs remain present; every crossed pair is refused.

Published identity is distinct from exact-source hosted qualification.
The unchanged tuple/catalog gates and normal qualified source publisher
remain required. This grants no candidate, lifecycle, image, native or
Story acceptance. The previous sections retain their historical facts.

### Previous signed Builds5.2.1 NET11 preparation

The producer was genuine [Builds v5.2.1](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v5.2.1)
at `0e7424fdce6373920fb2019d1ad2a74d8fe5295c`, from successful normal
[release43417380822](https://github.com/Hexalith/Hexalith.Builds/actions/runs/43417380822).
The exact module-tool pin is `5.2.1`, its range is `[5.2.1, 6.0.0-0)`,
roll-forward is disabled and `candidateAcceptance` remains false. Catalog blob
`313a6a8fe6acff74f799fc9e381cc3a608ec61cc` has SHA-256
`9e5d1fafaf46d051b68da2090399733d9470873082d20f6444493e3594b0cab3`.
The finite named Platform views retain SDK4.2.0 and OpenAPI2, with the existing
SDK5 default for unqualified consumers.

The signed Module archive SHA-256 is
`3f86fc9ccabdd36639a32520f83dcb4c82b3ba0af0c458b0c39c199235c37313`.
Its complete validation pair is AppHost
`a229438e01238f7e0ff2063eefb9595f37b072c893f3f3d138a348c1b970305f` and Tooling
`2c1fd7d2647e1460a438119e39d8e137f98d48857a6bdc028ab69925e5b09088`.
The [measurement receipt](docs/implementation/builds521-validation-pair.json)
records both repository-signed NuGet bodies, SHA-512 observations, source
identities and exact original publisher payload comparisons. Historical pairs
remain admitted only as complete pairs; crossed pairs remain refused.

See [current tuple preparation](docs/current-tuple-preparation.md) for the full
handoff and qualification boundary. This prepares authenticated identities;
unchanged exact-source tuple/catalog qualification and the normal source
publisher remain required. It grants no native, lifecycle, image, candidate or
Story acceptance. Previous sections retain their own historical facts and counts.

### Previous signed Builds4.45.0 and public Parties3.1.0 tuple

This source prepares the exact published [Builds v4.45.0](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.45.0)
at `27145e52ffab5623198ba5efdab5cdb71aa42d28` (story 3.2 EventStore extension declarations), from normal
[publisher42501966448](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42501966448)
after exact-source [mainCI42496435539](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42496435539).
Its publication, exact module-tool pin and supported range floor are `4.45.0`;
the upper bound remains `5.0.0-0` and tool roll-forward remains disabled.
The signed module archive SHA-256 is
`dd99ad612367d6b0ffba69e24f93f16dcae649fb8edeb213f226f6c8864bc498`.
The complete validation pair is AppHost
`0afbfd9bfe10a6d28cce6b09e375e1cfbbd581bcc6d501157eccacd3e3cc2954` and Tooling
`0c8c00e5563730f953f24b19b777dedd1887f4d186e92347145e55783d4d4981`.
Catalog blob `b45555806e78ea6ce66ad6a8f0fcc5f7c70b691d` and its raw SHA-256
`c66fb47d42633dd51bdfa6f31216ee22412e0137a664bf472edf72ac103ad5d1`
are unchanged from 4.44.13. The actual inventory SHA-256 is
`a428251a7546bb483ef5cdf8295adbd76df9b9e12bc487b0d391ac853f8ec08e`
([official release asset](https://github.com/Hexalith/Hexalith.Builds/releases/download/v4.45.0/g4-tool-package-inventory.json)).
The module tool now reports 11 adoption requirements, adding `eventstore-image` and
`eventstore-extensions`, and validates `runtime.eventStoreExtensions` (HXP025-HXP028).

SDK4.1.0, public Parties3.1.0 and the measured public package/image/declaration
identities remain unchanged. Package-mode EventStore extensions still wait for an
EventStore release carrying the extension API. This prerequisite source preparation
grants no new Platform publication, caller/native qualification or candidate acceptance.
The previous producer sections below retain their own historical facts.

### Previous signed Builds4.44.13 and public Parties3.1.0 tuple

This source prepares the exact published [Builds v4.44.13](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.13)
at `3c8096180ecf2aa539ac454815efbfceb8a92822`, from normal
[publisher42438005017](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42438005017)
after exact-source [mainCI42436815567](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42436815567).
Its publication, exact module-tool pin and supported range floor are `4.44.13`;
the upper bound remains `5.0.0-0` and tool roll-forward remains disabled.
The signed module archive SHA-256 is
`036d32fb2c7ea961d4ec055ad59a70f2cdd6377ab034d67f2b82e01e16b62bec`.
The already admitted complete validation pair is AppHost
`5d3ed600a11c921ad1ca8d98e90430c000681ab2b9d41dfb7d5df3a0dae6f252` and Tooling
`39583273ccfbf9fac6b921e1996c109cc66b0d5336ff59fc7ac70923edcf0d2d`.
Catalog blob `b45555806e78ea6ce66ad6a8f0fcc5f7c70b691d` and its raw SHA-256
`c66fb47d42633dd51bdfa6f31216ee22412e0137a664bf472edf72ac103ad5d1`
are unchanged. The actual inventory SHA-256 is
`887866d05fda3b6283dd3ea34b3e605f7f403c8df504eefdd095b3cc62f56717`;
its [official release asset](https://github.com/Hexalith/Hexalith.Builds/releases/download/v4.44.13/g4-tool-package-inventory.json)
retains catalog-origin ancestor `8984471f75657cd24236cf2d04f470f8e2545ace`.

SDK4.1.0, public Parties3.1.0 and the measured public package/image/declaration
identities remain unchanged. Private source preparation and public reader,
image and runtime roles remain separate. The then-current profile required412
cases and its historical profile contained349 original controls. That preparation
required genuine same-code current/legacy qualification, five SDK gates, native
execution and verified cleanup. This prerequisite source preparation grants
no new Platform publication, caller/native qualification or candidate acceptance.
The previous producer sections below retain their own historical facts.

### Previous signed Builds4.44.12 and public Parties3.1.0 tuple

The selected producer is genuine [Builds v4.44.12](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.12)
at `b4703ec2247321f867f14cd9caca43fa00190feb`, published by normal
[release42362019086](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42362019086)
after exact-source [CI42360911358](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42360911358).
The exact tool pin and range floor are `4.44.12`, retaining the existing upper bound.
Signed archive SHA-256 is `739526e59205844fb4b4d9c5abcabec95acb6af7d458d7eb662dfcbe71f19b8b`;
the complete admitted validation pair is AppHost
`ac1b7477337c3921a77e1ca527cf3d76c7feeb2f5c8019bd14c1da9222581d8e` and Tooling
`1bd228fc084776f48ad9faff8ac0c614e0c6dc0c2f03f309d325e0e90cbc1870`.
Catalog blob `b45555806e78ea6ce66ad6a8f0fcc5f7c70b691d` has raw Git SHA-256
`c66fb47d42633dd51bdfa6f31216ee22412e0137a664bf472edf72ac103ad5d1`; inventory SHA-256 is
`4deeb13bdff8605f4778a60deeb5a6a8d5cfdf412cdbaa2948e32bc7f241ebef`.
Its audit retains actual catalog-origin ancestor `8984471f75657cd24236cf2d04f470f8e2545ace`.

The complete ordinary public cohort selects genuine [Parties3.1.0](https://github.com/Hexalith/Hexalith.Parties/releases/tag/v3.1.0)
from `50904cc4ba53c9b0b2c082d5872a0d276be8f5c3`, SDK4.1.0, Tenants7.0.5,
Memories3.0.25 and McpCli2.0.1. It requires all twelve measured signed NuGet reader bodies,
released declaration `d9c193b0e7b61601b8fcceb906b5dafe4769a1b9d7538a6ce164b4aa0840b348`,
and the seven exact measured images. Parties image index is
`48d0e8db506e4ce574e8c7bd97e528a302d3fbf97754b007176904cbc1f3abfb`.
The package Contracts reader body `99230b764de6769a803702170c174f9dbef9b0b5b0c2931b07e85045478cd654`
and actual OCI owner Contracts body `b2ddfb18a7719b171ab9cf8b846675c4556d4d683ba0b5ebe8a503a6ae73d2f6`
retain distinct roles. The real image body is a static negative reader fixture, never a package substitute.
The M25 model uses its actual sidecar endpoint provider. Historical public cohorts and all private-purpose
source/key/receipt/sealing checks remain; a private owner accepts only exact3.0.0 or3.1.0 catalog versions.
The generic SDK/Tenants pair selector still refuses7.0.5, and private purposes grant no public or candidate authority.

The historical required union was412 cases, retaining315 incoming cases and adding the measured public
reader/version/ordinary-entry/signed-validation/catalog/model controls. Its legacy profile contained349
cases. That source required same-code qualification, five SDK gates, hosted source CI, native execution
and cleanup; source preparation alone granted no acceptance.

### Previous signed Builds4.44.11 and Tenants7.0.5 tuple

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

Those source inventories registered315 then-current cases and349 legacy
controls. That preparation required final same-code L/M proof, exact-source hosted
validation, native effects and complete cleanup.
Package measurement and component checks grant no public-consumer or candidate
acceptance. The prior producer preparation below retains its own original facts.

### Previous Builds 4.44.10 preparation

That private reference preparation bound genuine [Memories v3.0.25](https://github.com/Hexalith/Hexalith.Memories/releases/tag/v3.0.25)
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
At that time, publication did not replace fresh same-code current/legacy CI,
native runtime execution, persisted effects or exact cleanup. Public artifact
measurement and source equivalence alone grant no current runtime qualification.

Platform-owned Aspire host for Hexalith domain modules.

This repository is the **EXT-HOST-1** delivery target for Hexalith Agents: it owns
production-like composition of the Agents DomainService and FrontComposer UI with
EventStore, Conversations, Parties, Tenants, Provider and safety adapters, Dapr
Workflow, secrets, health, identity, telemetry, and evidence ingress.

Domain modules such as [Hexalith.Agents](https://github.com/Hexalith/Hexalith.Agents)
must **not** ship module-owned `AppHost`, `Aspire`, or `ServiceDefaults` projects.
Those hosting concerns live here.

## Status

| Milestone | State |
| --- | --- |
| Repository + empty Aspire AppHost scaffold | Current |
| Works development topology | Opt-in preview; AD-20 parity gate open |
| Agents DomainService / UI composition wiring | Planned (Agents Story 5.6) |
| Live Level 4/5 compatibility evidence | Planned (`Available` gate) |

## Requirements

- .NET SDK `11.0.100` (`latestPatch` roll-forward) and the .NET 10 ASP.NET Core runtime
- Aspire CLI `17.0.0` exactly for the current prepared tool. The module tool compares `aspire --version` with
  the catalog-selected `Aspire.AppHost.Sdk` and refuses any other version with
  `HXR015`.

## Module tool

From the Platform root, restore and check its exact local tool pin:

```bash
dotnet tool restore
dotnet tool run hexalith-module --version
```

Use the exact published tool pin and supported range from this selected
checkout's `.config/dotnet-tools.json`, `hexalith-platform.json` and
[`eng/builds-tuple.json`](eng/builds-tuple.json). The Builds gitlink and
[`eng/builds-tool.lock.json`](eng/builds-tool.lock.json) supply the producer
source and package integrity. A main-branch head or a compatible version range
alone supplies no publication or acceptance authority.

The historical same-code lane L used genuine Builds `4.44.3` at
`fc2122240a39f03628c04fa8433e5eece90b8b4c`, published by successful normal
[release 41998213500](https://github.com/Hexalith/Hexalith.Builds/actions/runs/41998213500).
Its original349 controls used SDK `4.1.0`, Tenants `7.0.2` and released Parties
`3.0.0`. The historical model M preparation used a separate measured source-owned Parties
purpose with released SDK `4.1.0`, Tenants `7.0.4` and Memories `3.0.25` and
271 primary cases. That preparation selected genuine [Builds v4.44.10](https://github.com/Hexalith/Hexalith.Builds/releases/tag/v4.44.10)
at `f4e908206f2d6481c0ced6b7d4e62e28dcf3b330`, published by successful normal
[release 42223647770](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42223647770)
after exact-source [CI 42221243284](https://github.com/Hexalith/Hexalith.Builds/actions/runs/42221243284).
Its historical pin and supported floor were `4.44.10`; its catalog Git blob is
`2eccd7598d0e243b308fa504ef6f23724125d542`, SHA-256
`91ad525c4eb88e21d5f168115c9ea2143f7996526032687ede99cfdc37647825`.
The tuple binds the observed signed archive, paired validation bodies and
inventory; this publication does not establish current model/native acceptance.

The previous Builds `4.44.6` producer and its complete signed pair remain
historical evidence in [the retained tuple record](docs/current-tuple-preparation.md#previous-published-builds-4446-tuple).

Current qualification executes the final candidate alone. Historical L/M
observations retain their original subjects. Private reader/reference cases,
native execution and cleanup remain separate obligations. Fresh exact-source
hosted qualification is required; publication and positive counts alone establish
no runtime or deployment acceptance.

The configured range `[pin, next major)` admits the pin and later versions of
its major generation, and refuses earlier versions and the next major. The
validation AppHost and Tooling must report the same `<version>+<commit>`
inside that range. Each accepted tool carries its own catalog; matching the range
alone does not establish integration qualification. The exact tool pin and Builds
gitlink must identify the same published release, and the package bytes must
match the tool lock, before acceptance.
See the [Story 2.10 CI and tool acceptance record](_bmad-output/implementation-artifacts/evidence/2-10/ci-and-tool-acceptance-6-24-3-20261226/README.md)
for the current Platform-accepted `6.24.3` runner lifecycle and hosted Parties CI evidence.
See the [Story 1.13 evidence](_bmad-output/implementation-artifacts/evidence/1-13/README.md)
for owner approval, gated publication and fresh released-tool acceptance. The
[Story 1.11 evidence](_bmad-output/implementation-artifacts/evidence/1-11/README.md)
records McpCli, EventStore and Memories verification with `4.34.0`; the
[Story 1.10 evidence](_bmad-output/implementation-artifacts/evidence/1-10/README.md)
records the earlier EventStore and Memories proof with `4.33.1`.

Versions below the prepared range, including `4.38.1`, are refused by its range
check once that Platform identity is recorded. Version `4.34.0` first built McpCli; `4.33.1` composed only
servers. The earlier `4.33.0` also had a mismatched packaged Tooling identity and build-machine paths.
From `4.31.0`, a tool outside the range is refused with `HXW010` in package mode
and warned in source mode. Older tools do not check the range, so run the pinned
tool through `dotnet tool run`.

The canonical [candidate evidence and attachment policy v1](docs/contracts/candidate-and-attachment-policy-v1.md)
fixes committed PR merge-result evidence, prohibits reuse across decisions and
sets finite attachment holds. This publishes Platform policy for downstream
descriptor and runner adoption; it does not establish implemented support or
change the accepted tool pin. Accepting attachments under it requires Builds
adoption; accepting evidence also requires a Platform-accepted, integration-qualified tool.

The versioned [test environment and terminal result contracts](docs/contracts/test-environment-v1.md)
publish strict, offline-readable schemas for runner endpoints, composition identity,
reserved candidate proof, attachment holds and the four terminal outcomes. Builds
ships the schemas and consumer reader; lifecycle and evidence adoption remain
downstream responsibilities.


## Staging policies

Platform's staging evidence policy v2 reserves a pending release decision at
successful production admission and defines the rollback rehearsal for a
candidate that adds no idempotent command. It inherits v1's 24-hour evidence
age, complete latest-attempt reruns, critical-flow review and 60-minute reset
notification. Builds and Platform must adopt the exact policy revision and
qualify their executors and evaluators before accepting v2 evidence. Each
result retains the policy version under which it was produced.
[Staging evidence policy v2](docs/contracts/staging-evidence-policy-v2.md) ·
[Frozen staging evidence policy v1](docs/contracts/staging-evidence-policy-v1.md)

Platform adopts the Builds-owned
[image and dependency vulnerability policy v1](docs/contracts/image-and-dependency-vulnerability-policy-v1.md)
for exact module and composed images. It fixes Trivy, blocking High/Critical
findings and recorded Administrator exceptions lasting at most 30 days.
Stories 5.5 and 5.11 own implementation and promotion acceptance; publication of
the policy does not establish current workflow enforcement.

## Shared-infrastructure currency policy

The policy requires a currency check at admission for each production release
promotion, at every monthly drill and weekly against active production and its
shared infrastructure. It allows zero support lag and gives 30 days to deploy
applicable security fixes. Under the policy, a failed admission check blocks
automatic promotion with no waiver. An Administrator-approved release attempt
can proceed after a recorded failure only if its approval names every failing
component. Stories 4.9, 9.2, 9.6 and 9.8 own the inventory, enforcement, rehearsal
and G3 evidence. Runtime enforcement and current compliance require separate
evidence.
[Shared-infrastructure currency policy v1](docs/contracts/shared-infrastructure-currency-policy-v1.md)

## Exact tuple CI preflight

[`eng/builds-tuple.json`](eng/builds-tuple.json) pins the Builds version and
release tag used by the workflow and artifact scripts. An invalid binding blocks
preflight before dependency initialization, archive download or Release
execution. The tool pin, range floor and binding version must agree; the release
tag must name the recorded gitlink; and the downloaded package must match
[`eng/builds-tool.lock.json`](eng/builds-tool.lock.json). The catalog is read
from the gitlink blob and checked against the actual Builds checkout, with Git's
normal CRLF checkout conversion preserved.

Local Debug defaults retain source references. For owner CI,
`HexalithBuildsPublishedToolRoot` binds Tooling and the EventStore seed to the
verified signed tool archive, including the host dependency manifest and MVC
Testing content root. CI rejects foreign project references and changed extracted
bytes, requires clean recorded source, builds Release and enforces the declared
suite counts. The earlier package preparation profile preserved the prior 201 E/T, reader and
channel cases, added 37 Parties proof cases, three actual mapped-owner cases,
21 full entry cases and nine full reader cases, for 271 historical required cases.
Local signed-tool component results and audit-only graph checks remain distinct
from the mandatory exact-HEAD hosted tuple and real native qualification.
Every group must execute its exact count with no errors, failures, skips or unrun
cases. Before and after those tests, the result records the actual test assembly,
five SDK/Tenants dependency hashes and operating-system/architecture
context; changed outputs fail the preflight. Those observations still require
comparison with the qualified public cohort.

The Tenants domain and API each bind their declared `Tenants:AppChannelToken`
to `APP_API_TOKEN` on the application and its own sidecar. The API's
`Tenants:ApiDaprToken` remains the separate `DAPR_API_TOKEN` credential. The SDK's
generated Development receiver requires the app-channel alias; the owner-specific
configuration key alone cannot start that receiver. The added controls complete
the authenticated SDK/Tenants model and its actual Dapr callbacks without starting
resources, retaining distinct credentials and the SDK's missing, wrong and
duplicate-token refusals.

The private package catalog reader uses the run's exact materialized Builds
catalog with effective-reference and restored-asset validation. Its child build
does not inherit the active SDK source mapping; ordinary source/package guards
remain enforced for consumer projects, and source-mode reader builds retain
their selected mapping. Catalog validation and compilation share the existing
five-minute reader budget and the run's startup deadline.

The manual `Platform tuple CI preflight` workflow accepts a full
recorded candidate SHA and initializes only this standalone owner's direct
dependencies. Artifacts include terminal failures. Do not initialize this umbrella
checkout's nested dependencies.

A passing preflight does not grant candidate acceptance. The authenticated
candidate-decision request, expected/loaded runtime identities, required live
services and distinct generated/direct-host qualification remain mandatory under
[candidate policy v1](docs/contracts/candidate-and-attachment-policy-v1.md).
Publication and consumer adoption need their own approvals.

## Parties reference domain

The qualified independent `Hexalith.Parties` checkout pins module tool `4.34.0`
against its own direct Platform gitlink `17179e5`, whose accepted range is
`[4.34.0, 5.0.0-0)`. That historical qualification does not change this checkout's
current minimum above. From that Parties checkout:

```bash
dotnet tool restore
dotnet tool run hexalith-module -- debug --manifest module/hexalith.module-manifest.v2.json
```

Parties declares EventStore, Tenants and Memories, giving seven ready servers
including `parties`; source and Debug bindings use only the tool-selected direct
references. Platform routes the singular `party` domain to `parties/process`,
binds the existing state/pubsub keys and renders the declarative tenant subscription.
Rich Parties search stays disabled. Legacy domain AppHost, Aspire, UI/MCP and sample
hosts remain frozen outside this qualification. Owner review and upstream
integration are complete; the [Story 1.12 evidence](_bmad-output/implementation-artifacts/evidence/1-12/README.md)
records that qualification and its exact revisions. Story 1.12 predates the
enrollment kit: Parties is not enrolled under `validate --adoption`. Its current
checkout still has programmatic subscription discovery, literal Dapr component
names, a missing hosting inventory and the older pin. Those changes belong to
Parties' owner-led enrollment; see the
[Story 1.13 findings](_bmad-output/implementation-artifacts/spec-1-13-publish-the-domain-module-enrollment-kit.md#review-findings).

## Domain-module enrollment

Use the [enrollment guide](docs/domain-module-enrollment.md) and
[starter templates](templates/domain-module-enrollment/) for owner-led declaration,
direct-only initialization, source mapping, Dapr conventions, hosting inventory
and human SM-2 evidence. The exact published tool selected by the checkout provides read-only
`validate --adoption` reports in human and JSON formats. Static reports leave
SM-2 for the module owner to demonstrate. See
[Story 1.13 evidence](_bmad-output/implementation-artifacts/evidence/1-13/README.md).

## Run the complete local Platform

From the Platform root, use the serverless Platform declaration to select
EventStore, Tenants, Parties, Folders, Projects, McpCli and Memories. Projects
also selects Conversations. Platform composes one EventStore gateway and
Builds builds the run-scoped McpCli for CLI and MCP stdio use.

```bash
dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json
dotnet tool run hexalith-module -- debug --manifest module/hexalith.module-manifest.v2.json
dotnet tool run hexalith-module -- down --run-id <run-id>
```

Use the run ID reported by Builds to tear down that environment and its McpCli
output. Read `HXI010` and `readiness.json` for the effective startup deadline,
elapsed time, and readiness result. Complete execution requires a Builds
release that supports this selector and compatible owner inputs. Add
`--mode package` to `run` after the authenticated owner packages, declarations
and executable images are available at the catalog pins and owner containers
can reach the generated realm issuer.

## Run and debug a technical module

EventStore, Memories and McpCli run and debug from this workspace, never from
their own repository. Each command takes the owner manifest in the module's
checkout under `references/`; the tool loads every owner manifest itself, so
never pass the copies in `src/Hexalith.Platform.Composition/Declarations/` (that
duplicates a module and fails with `HXP003`/`HXP020`).

| Module | Manifest | Platform runs |
| --- | --- | --- |
| EventStore | `references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json` | `eventstore` |
| Memories | `references/Hexalith.Memories/module/hexalith.module-manifest.v2.json` | `memories`, `memories-access-telemetry-clock`, `memories-access-telemetry`, `eventstore`, plus Redis Stack (`memories-vectors`) and FalkorDB (`memories-graph`); no Tenants |
| McpCli | `references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json` | `eventstore` (the gateway McpCli targets), plus a run-scoped Debug build of `references/Hexalith.McpCli`; McpCli declares no server or interface |

### Prerequisites

- The pinned tool (`dotnet tool restore`), the .NET SDK and Aspire CLI
  `17.0.0` listed above, and a running Docker engine. This candidate's integration
  qualification remains pending.
- The direct submodules `references/Hexalith.Builds`, `references/Hexalith.EventStore`,
  `references/Hexalith.Tenants` and `references/Hexalith.Memories`, initialized
  without `--recursive`. The tool reads all three declaration owners even for
  EventStore alone; the selected resources remain those in the table above.
  McpCli also needs `references/Hexalith.McpCli`, with its own nested
  `references/*` left uninitialized (`HXW003` refuses any initialized nested
  submodule).
  Each checkout's `HEAD` must equal the gitlink staged in this
  repository. After a local commit inside a submodule, stage it with
  `git add references/<Repository>` or the tool refuses the run.
- The local Aspire orchestration and dashboard packages at `17.0.0`. From this
  workspace, run `dotnet restore apphost.cs` once before the first `run` or `debug`.
  Tool restore alone does not install these SDK packages. If NuGet uses a custom
  `globalPackagesFolder`, set `NUGET_PACKAGES` to that absolute folder for both
  restore and `debug`; the tool otherwise checks `~/.nuget/packages` and reports
  `HXR016` when the required packages are missing.
- `HEXALITH_DAPR_HOME` is an absolute, isolated Dapr installation. The
  Builds catalog (`Props/Directory.Packages.props`) pins the CLI and runtime
  separately. The CLI belongs at `tools/dapr` and the runtime binaries at
  `.dapr/bin/{daprd,placement,scheduler}`. From the
  Platform root on Linux x64 (including WSL2), run the following in Bash.
  Other platforms need the matching release assets for their OS and architecture.

  ```bash
  project=src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj
  dapr_runtime=$(dotnet msbuild "$project" -nologo -getProperty:HexalithDaprRuntimeVersion) &&
  dapr_cli=$(dotnet msbuild "$project" -nologo -getProperty:HexalithDaprCliVersion) &&
  [[ "$dapr_runtime" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ && "$dapr_cli" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] &&
  export HEXALITH_DAPR_HOME="$HOME/.hexalith/dapr/$dapr_runtime" &&
  (
    set -euo pipefail
    downloads=$(mktemp -d)
    trap 'rm -rf "$downloads"' EXIT
    cd "$downloads"
    for asset in "cli/releases/download/v$dapr_cli/dapr_linux_amd64.tar.gz" \
        "dapr/releases/download/v$dapr_runtime/daprd_linux_amd64.tar.gz" \
        "dapr/releases/download/v$dapr_runtime/placement_linux_amd64.tar.gz" \
        "dapr/releases/download/v$dapr_runtime/scheduler_linux_amd64.tar.gz"; do
      curl -fsSLO "https://github.com/dapr/$asset"
      curl -fsSLO "https://github.com/dapr/$asset.sha256"
    done
    sha256sum -c ./*.sha256
    mkdir -p "$HEXALITH_DAPR_HOME/tools" "$HEXALITH_DAPR_HOME/.dapr/bin"
    tar -xzf dapr_linux_amd64.tar.gz -C "$HEXALITH_DAPR_HOME/tools" dapr
    for binary in daprd placement scheduler; do
      tar -xzf "${binary}_linux_amd64.tar.gz" -C "$HEXALITH_DAPR_HOME/.dapr/bin" "$binary"
    done
    DAPR_RUNTIME_PATH="$HEXALITH_DAPR_HOME" "$HEXALITH_DAPR_HOME/tools/dapr" --version
  )
  ```

### Commands

Run these commands from the Platform root in the same terminal. If you prepared
your isolated Dapr installation earlier, set `HEXALITH_DAPR_HOME` to its absolute
directory in this terminal first.

```bash
# EventStore alone
dotnet tool run hexalith-module -- debug --manifest references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json
dotnet tool run hexalith-module -- down --manifest references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json

# Memories with its EventStore dependency
dotnet tool run hexalith-module -- debug --manifest references/Hexalith.Memories/module/hexalith.module-manifest.v2.json
dotnet tool run hexalith-module -- down --manifest references/Hexalith.Memories/module/hexalith.module-manifest.v2.json

# McpCli with the EventStore gateway it targets
dotnet tool run hexalith-module -- debug --manifest references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json
dotnet tool run hexalith-module -- down --manifest references/Hexalith.McpCli/module/hexalith.module-manifest.v2.json
```

`debug` builds the active module and its root-declared dependencies from their
`references/` checkouts in Debug, waits for each server's declared `/ready`
endpoint (10-minute default deadline), and reports one process id per project.
`run` starts the same composition without reporting process ids. `down` stops
only the resources tagged with that run. Each signed runner plan and direct file
AppHost allocates its own Sentry, placement, scheduler and sidecar listeners;
persisted runner ports are honored. Each run owns its Redis, scheduler data,
Memories vector/graph data, issuer credentials, secrets and SQLite discovery registry
outside the checkout. Allocation probes release their sockets before startup;
a competing bind fails startup instead of selecting shared resources. A second
concurrent direct file-entry run needs `aspire run --isolated` (or
`aspire start --isolated`) because `apphost.run.json` fixes Aspire's own
dashboard, OTLP and resource-service ports.

Set `HEXALITH_DAPR_HOME` to an installation containing the catalog-pinned CLI at
`tools/dapr` and native runtime at `.dapr/bin/daprd` (plus placement/scheduler for
Builds prerequisite checks). Installed binaries and component templates can be
shared read-only. Ordinary file-entry and runner `debug`/`run` project launches
use the checkout's shared developer build outputs (`bin`, `obj` and configured
`artifacts` paths); concurrent builds can contend there. Runner test suites select
private project outputs under their run workspace. Build outputs are developer
inputs to composition; the runtime data and credentials listed above are run-owned.
The file entry also accepts the user's installed native runtime
when no home is selected. An unavailable selected runtime fails startup.
`Dapr:Mtls:CertificateDirectory` selects an external parent for a private child per
run; checkout paths, including symlinks into the checkout, are rejected.

Reference compositions start their own Redis, never consume dapr-init Redis or
acquire exported fixture locks, and instantiate no Keycloak. Legacy technical
own-repository fixtures are outside Platform integration evidence; descriptor
migration is Story 2.9. Works remains an opt-in development preview with its existing
qualification scope. See [concurrency verification](docs/platform-apphost-form.md)
for the gated two-session proof and its current evidence limits.

Fresh SDK package tests may explicitly add the genuine Tenants owner through
Builds `test --with-owner tenants`. Platform's
[finite package catalog profile](docs/package-catalog-qualification.md) requires
published EventStore 4.0.4 and Tenants 7.0.0 artifacts and an authenticated fresh owner
request. Default/domain closure is unchanged, Memories remains unqualified, and
component preparation supplies no package runtime or Works acceptance.

McpCli is a short-lived CLI, not a server. For the McpCli manifest, `run` and
`debug` also build `references/Hexalith.McpCli/src/Hexalith.McpCli`
in Debug into the run workspace, using the run's pinned Builds catalog. `test`
needs `--profile` naming a declared test; the McpCli declaration declares none,
so `test` refuses it (`HXC002`) and builds nothing. The
build never packs or publishes the tool and never writes the checkout's `bin`
or `obj`. When the environment is ready, an `HXI010` diagnostic with field
`mcpcli` names the built tool,
`${XDG_DATA_HOME:-$HOME/.local/share}/hexalith-builds/g4-workspaces/<runId>/tools/mcpcli/bin/Hexalith.McpCli/debug/Hexalith.McpCli.dll`,
and the checkout project it was built from; `down` deletes it with the run
workspace. A missing checkout or tool project fails with `HXW004`, and a failed
build with `HXR020`, before any resource starts. Both name McpCli and the
expected project path; no other copy, such as a sibling `../mcpcli` checkout,
is used. Package mode builds no McpCli; package-mode McpCli arrives in Epic 3.
The started EventStore gateway is the target of connected execution, which also
arrives in Epic 3; the debugger recipe below uses offline verbs only. The build
first shipped in `4.34.0`; use the current accepted range above. The earlier `4.33.1`
composes only servers and builds no McpCli; it is outside the range, so it is
warned (`HXW010`) in source mode and refused in package mode.

`debug` does not print the run id. It is the file name of the run state
`<runId>.json` under `${XDG_DATA_HOME:-$HOME/.local/share}/hexalith-builds/g4-runs/`
on Linux. Inspect the state files and select the one whose `projectProcessIds`
contains the launcher id reported by this `debug` invocation. Confirm its
`manifestHash` matches `sha256sum <manifest>` (ignoring hexadecimal letter case),
then use its `runId`. File modification time alone cannot identify your run.
When an earlier run used the same manifest, `down --manifest` refuses with
`HXR024`; pass the id as `down --manifest <manifest> --run-id <runId>`.
An explicit `--run-id` chooses that run directly; the tool does not cross-check
its manifest, so verify both fields before stopping it.

### Attach a debugger

The reported process id is the `dotnet run` launcher, not the application. The
application is the launcher's child process:

```bash
ps --ppid <launcher-pid> -o pid,args
```

Attach to the child whose command is the module's
`bin/Debug/net10.0/<Assembly>` executable, for example with VS Code
("Attach to a .NET process"). Breakpoints bind to the sources in
`references/<Repository>`. Stay attached until you finish, then stop the run
with `down`.

### Launch McpCli under a debugger

McpCli exits after each command, so launch the reported DLL under the debugger
instead of attaching. Offline discovery verbs (`modules`, `operations`,
`describe`) need no gateway URL. With [netcoredbg](https://github.com/Samsung/netcoredbg)
(MIT; verified with 3.2.0; download it outside the repository):

```bash
tool="<path reported by HXI010>"
netcoredbg --interpreter=cli -- dotnet "$tool" modules
# at the ncdb prompt:
#   break Hexalith.McpCli.Core.Catalog.CatalogService.ListModules
#   run
```

netcoredbg first reports the breakpoint as `--pending`, because the McpCli
assemblies are not loaded yet; it binds once `Hexalith.McpCli.Core` loads, and
`run` then stops in `ListModules`. A `file:line` breakpoint, such as the
absolute path of `CatalogService.cs` under `references/Hexalith.McpCli`, works
the same way.

In VS Code, use a `coreclr` launch configuration whose `program` is the
reported DLL and whose `args` are the McpCli arguments. Breakpoints bind to the
sources in `references/Hexalith.McpCli`. Until modules are enrolled, `modules`
returns `catalog_empty` with exit code `2`. The run-id directory in the
reported path is the `runId` for `down --run-id`.

### Own-repository AppHosts

A technical module's own AppHost, such as `src/Hexalith.Memories.AppHost` or
`src/Hexalith.EventStore.AppHost`, serves only that repository's own tests. A
run of it is never evidence that the module runs in the Platform composition;
only the commands above, from this workspace, are. McpCli has no AppHost: its
own `references/Hexalith.Platform` and any run from its repository root serve
only its own tests, and such a run is never Platform evidence.

## Verify Agents host contract (clean checkout)

From a clean clone of this repository:

```bash
./eng/verify-agents-host.sh
```

Default execution (`--mode Full` without `--profile`) verifies platform pins and
host-ownership boundaries (including the absence of Agents-owned hosting
projects), runs the `EXT-HOST-1` verifier suites (`Hexalith.Platform.Custody.Tests`,
EventStore `GovernanceScopeGuardTests`, and persisted composed-host
`Hexalith.Platform.Agents.Host.Tests`), and exits `1` with
`DependencyNotAvailable: EXT-HOST-1`, recording no live effect. It does **not**
run or expect a passing Release AppHost build, and it does not mark `EXT-HOST-1`
Available.

To run component and persisted composed-host qualification against a complete
deployment profile (use a fresh `--artifacts-path` after input changes):

```bash
./eng/verify-agents-host.sh --mode Full --profile /path/to/agents-deployment-profile.json --artifacts-path /tmp/hexalith-agents54-host-artifacts
```

Component qualification still exits `1` with `dependencyAvailable:false` while the
live `OQ-5.4-1` joint route remains gated.

To explicitly run the local Debug scaffold build (`apphost.cs`) and ownership
checks without marking `EXT-HOST-1` Available:

```bash
./eng/verify-agents-host.sh --mode LocalScaffold --artifacts-path /tmp/hexalith-agents54-host-artifacts
```

See [EXT-HOST-1 Agents composition](docs/ext-host-1-agents-composition.md) for
the full verification modes, private owning-process bindings, and qualification
boundaries.

## Local run

```bash
aspire run
```

The Works migration topology is available when the sibling `works` checkout is
present. Enable it explicitly for local development:

```bash
Platform__Works__Enabled=true aspire run
```

The Works topology is a development preview while the AD-20 R1–R11 parity and
rollback gate remains open. The existing Works AppHost remains the supported
rollback composition until that gate passes.

## Owner

Platform Maintainer (Hexalith).

The [package catalog qualification boundary](docs/package-catalog-qualification.md)
documents the separate finite ordinary Parties source proposal, measured public
and image roles, and pending genuine tuple/native qualification.

## Automatic source releases

After both main push qualifications succeed, [the source publisher](docs/source-releases.md)
uses standard Conventional Commits to calculate a source tag and GitHub release.
It publishes no packages or images and writes no version or changelog commit.
Tag creation still requires the repository's separate automation authorization;
this configuration does not change the existing tag rules.

The explicit source release plugin list does not load `@semantic-release/npm`. Its package override
replaces that unused default plugin with `@semantic-release/error`, removing the bundled npm
registry publisher. The notes generator uses `conventional-changelog-writer` 9.3.0 because the
current Conventional Commits preset 10.4.1 requires writer 9 or later; the release tests render
real feature, fix, and breaking-change notes with these versions.
