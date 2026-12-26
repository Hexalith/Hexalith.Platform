# Story 2.10 hosted Parties CI evidence and Platform-accepted tool record (`6.24.3`)

Recorded on 2026-12-26 under the owner-approved Story 2.10 closure amendment (`renegotiation 4`). Full machine-readable metadata lives in [summary.json](summary.json).

## Hosted Parties CI evidence (shared CiCd workflow)

Audited directly from downloaded GitHub Actions `hexalith-ci-results` artifacts and job step records for `Hexalith/Hexalith.Parties`:

| Role | Run | Commit | Shared workflow | Tool (`contentIdentity`) | Profiles / outcome | Always-run finalizer (`cleanup-2.json`) | Leftovers | Artifact (`hexalith-ci-results`) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Passing (`main`) | [51998897303](https://github.com/Hexalith/Hexalith.Parties/actions/runs/51998897303) | `79106521` | `ci.yml@v6.24.3` (`f2b7186a`) | `6.24.3` (`sha256:756aac09…`) | `platform-package` `passed` (192.1s), `lifecycle-package` `passed` (153.2s), `attached-lifecycle-package` `passed` | `success` (`jobStatus=success`, `verified=true`, `remainingResources.isEmpty=true`) | `0` (`[]`) | `17933214431` (`sha256:5135b1f8…`) |
| Passing (`v2.32.0` adoption) | [51993378473](https://github.com/Hexalith/Hexalith.Parties/actions/runs/51993378473) | `4a0a52fd` | `ci.yml@v6.24.3` (`f2b7186a`) | `6.24.3` (`sha256:756aac09…`) | `platform-package` `passed` (171.3s), `lifecycle-package` `passed` (142.0s), `attached-lifecycle-package` `passed` | `success` (`jobStatus=success`, `verified=true`, `remainingResources.isEmpty=true`) | `0` (`[]`) | `17931077656` (`sha256:c8bec184…`) |
| Failure (Stage-4 attached `HXT008`) | [51805592357](https://github.com/Hexalith/Hexalith.Parties/actions/runs/51805592357) | `793b1b31` | `ci.yml@v6.23.4` (`82ffd849`) | `6.23.4` (`sha256:d1caf273…`) | `platform-package` `passed` (209.2s), `lifecycle-package` exit `6` / `HXT008` (`attached-lifecycle-package` `startup-failure`) | `success` (`jobStatus=failure`, `verified=true`, `remainingResources.isEmpty=true`) | `0` (`[]`) | `17858930437` (`sha256:2673205b…`) |
| Failure (Stage-4 `HXR021` timeout) | [51621807991](https://github.com/Hexalith/Hexalith.Parties/actions/runs/51621807991) | `fbc5c0c2` | `ci.yml@v6.23.2` (`7077a301`) | `6.23.2` (`sha256:40710001…`) | `platform-package` exit `3` / `HXR021` `startup-timeout` (`600.3s`, `not-overridden`, before readiness, resource label `apphost-start`) | `success` (`jobStatus=failure`, `verified=true`, `remainingResources.isEmpty=true`) | `0` (`[]`) | `17783999556` (`sha256:8d7d6bb4…`) |

The [Story 2.8 audits](../../2-8/README.md) cover the lifecycle matrix [42521615234](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42521615234) on Parties `566b9bfc`, then startup cancellation [42526256372](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42526256372) and execution cancellation [42528046681](https://github.com/Hexalith/Hexalith.Parties/actions/runs/42528046681) on `926c1c3f`. All three used Builds `4.44.13`. The [campaign amendment](../../2-8/focused-hosted-proof-20261108/campaign-input-change-1.json) explains why only the cancellation runs changed revision. These three audits record successful finalizers and empty inventories for all five matrix owners and each cancellation owner. They lack startup durations, timeout override states and observed Dapr identities.

For the four normal Parties CI runs above, the owner cleanup fields summarize the original artifact audit. The record preserves the artifact IDs and digests, but the individual cleanup receipt IDs were not retained independently. Attached profiles share their lifecycle owner's environment.

## Catalog, package lock and startup

The [local campaign](../local-6-10-0-20261201/README.md) passed all nine scenarios on Builds `6.10.0`. The retained owner plans identify Platform `5b2102ec` and Builds `aebabdad` throughout. For the local campaign and four normal CI runs, `summary.json` binds the Git bytes of Builds `Props/Directory.Packages.props` and Platform `eng/owner-packages.lock.json` at the recorded revisions. For the hosted timeout, these hashes identify the source inputs. The result still reports catalog and composition as `not-yet-populated`.

The `daprPrerequisiteVersions` fields follow from the runner's required checks before AppHost startup. Builds `CompositionPrerequisiteProbe` checks both `dapr --version` and `daprd --version` for exact matches. The local owners passed with CLI `1.19.1` and `daprd` `1.19.2`, including the timeout that paused the AppHost in `Starting` before readiness. The four normal CI runs used CLI `1.19.1` and `daprd` `1.19.3`. Run `51621807991` timed out before readiness. Builds `RunReadiness.cs` uses `apphost-start` as a fallback resource label, so the precise startup stage remains unverified. The records retain the prerequisite versions without raw probe output.

## Platform-accepted tool record (`6.24.3`)

Under Story 2.14's released-version pin rules, Platform records `Hexalith.Builds.Module.Cli` **`6.24.3`** as Platform-accepted:

- **Tool version & source:** `6.24.3+f2b7186a7c9e95a74236320d12aa7ef2db4b38e5` (`v6.24.3`, catalog commit `f2b7186a7c9e95a74236320d12aa7ef2db4b38e5`)
- **Supported version range:** `[6.24.3, 7.0.0-0)` (`hexalith-platform.json`)
- **NuGet package lock integrity:** `PYq651tSSev9c14BRPNA8McTse8OhsSiYn6xGYzi48QL/9rzi4XH/FfihjQji2rorxLhMjvIvQ8juZDhWyMOaw==` (`eng/builds-tool.lock.json`)
- **Executing tool manifest digest (hosted `51998897303` / `51993378473`):** `sha256:756aac090862417fa2a197a8dab27f094e3ac5c452ca16fe5e08a6b570414d0c`
  - `Hexalith.Builds.Module.Cli.dll`: `sha256:e7943a26cb708aff9ae606b63d1daaee8654fe4eb3f15f93a6f9629e7464fff9`
  - `Hexalith.Builds.Tooling.dll`: `sha256:1b2bd0793b692e4c8ea85f7bba92f32ce0036575c6d2e88ce59402c036c47599`
- **Pinned Dapr toolchain (`Builds v6.24.3`):** CLI `1.19.1` (`6e9a339d…`), runtime `1.19.3` (`daprd` `11b76f0f…`, observed `ver=1.19.3` in hosted job logs)
- **Platform pins verified:** `.config/dotnet-tools.json` (`6.24.3`), `eng/builds-tuple.json` (`v6.24.3`), `eng/builds-tool.lock.json`, `hexalith-platform.json`, `eng/owner-packages.lock.json` (`9c8b85bf…`), and `references/Hexalith.Builds` (`f2b7186a…`)
- **Parties `main` pins verified (`4a0a52fd` / `79106521`):** `.config/dotnet-tools.json` (`6.24.3`), `references/Hexalith.Builds` (`f2b7186a…`), and `references/Hexalith.Platform` (`239c87ad…`, `v2.32.0`). Platform's own `references/Hexalith.Parties` submodule stays at `v4.1.0` (`20531655…`) without moving gitlinks.

## Explicit boundaries

- The 9/9 local scenario run (`local-6-10-0-20261201/`) was not re-run on `6.24.3` under this owner-approved closure.
- Both audited Stage-4 failure cleanup runs (`51805592357`, `51621807991`) ran on `v6.23.4` / `v6.23.2` because all `v6.24.3` Parties failures stopped at Stage 2 before runner provisioning.
- CiCd Story `1.21` (`Migrate Parties`, including `1.313`, `1.314`, and `1.320`) remains tracked independently in `Hexalith.CiCd`.
- Per [candidate-and-attachment-policy-v1.md](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md), every future merge or release decision still requires its own fresh qualifying run.
