# Story 3.11 · SM-2 workspace evidence · 2026-12-31 UTC

**Open for all seven modules.** No minimum environment reached readiness through `hexalith-module debug`. The [observations](observations.json) retain the exact roots, pins, manifest hashes, validator findings, runner outcomes and debugger measurements. The [October proof](../../../_bmad-output/implementation-artifacts/evidence/sm-2/2026-10-20/README.md) used different revisions and tool 4.35.0. Its five runtime results do not carry forward.

## Minimum environments

Each domain used its own repository at the recorded HEAD, including that root’s direct Platform commit. The technical modules used only their direct checkouts under Platform `1f67b050`. The table counts enabled server app IDs in the **declared** dependency closure at each root. It excludes supporting infrastructure, tasks and the short-lived CLI.

| Active module | Root | Active servers | Declared dependencies | Total servers | SM-2 |
| --- | --- | --- | --- | ---: | --- |
| Tenants | Tenants | tenants, tenants-api | EventStore | 3 | Open · Memories missing from declaration |
| Parties | Parties | parties | EventStore, Tenants, Memories | 8 | Open · producer mismatch |
| Folders | Folders | folders, folders-workers | EventStore, Tenants, Memories | 9 | Open · missing binding |
| Projects | Projects | projects | EventStore, Tenants, Parties, Conversations, Folders, Memories | 13 | Open · Aspire conflict |
| EventStore | Platform | eventstore | None | 1 | Open · assembly conflict |
| Memories | Platform | memories, memories-access-telemetry-clock, memories-access-telemetry, memories-domain-service | EventStore | 5 | Open · assembly conflict |
| McpCli | Platform | None | EventStore | 1 | Open · gateway unavailable |

The Projects closure includes `conversation` and `conversations-api`. Each declared server uses HTTP `/ready`. Each closure containing Tenants declares `create-synthetic-tenant`. Memories also needs vector and graph resources. Actual selected servers, supporting resources, task completion, ready responses and loaded service identities remain unverified. The direct Memories gitlink in Tenants does not add it to the developer’s server list.

## Adoption and debug attempts

| Root | Restored CLI / direct Platform CLI | Failed adoption requirements and ordinary debug outcome |
| --- | --- | --- |
| Tenants | absent / 6.25.1 | No local tool manifest. Debug exited 1 before dispatch. Direct Platform’s validator flagged declaration, tool pin, hosting inventory, dependency selectors and Dapr usage. |
| Parties | 6.25.0 / 6.25.0 | Hosting inventory, dependency selectors and Dapr usage. Debug exited 2 with `HXW009`. Tooling `4abb3245` differs from the producer in `.github/hexalith-ci.json` (Builds v6.27.0). |
| Folders | 6.26.0 / 6.25.1 | Tool pin, dependency selectors and Dapr usage. Debug exited 3 with `HXP020`. The Memories server lacked the declared `Authentication:BoundStreamRead:PrivateKey` configuration binding. No value was supplied. |
| Projects | 6.23.2 / 6.24.5 | Tool pin, hosting inventory, dependency selectors, Dapr usage and an EventStore image declaration in a tracked evidence copy. Aspire 17.0.2 gave `HXR015` (exit 2). The required 17.0.1 CLI passed preflight, then `HXP020` reported an `Aspire.Hosting, Version=17.0.2.0` assembly conflict (exit 3). |
| Platform | 6.25.1 / 6.25.1 | All three owner manifests validated individually. Each debug command exited 3 with `HXP020` before resource startup. The loader reported a conflicting binding for `Hexalith.EventStore.Contracts, Version=8.2.0.0` (`0x80131053`). The edited McpCli retry failed at the same boundary. |

All four domain adoption checks exited 1 in both human and JSON modes. The scanner includes tracked evidence copies. Failure counts refer to scanner findings. No module-owner audit or registration acceptance was inferred. The Folders and Projects handoffs remain pending. Tenants and Parties lacked `module/platform-handoff.md`. The Platform tool’s restored package SHA-512 matched `eng/builds-tool.lock.json`. Its source revision `29b3dcba` differs from the direct Builds catalog `2d3665a6`. The catalog specifies EventStore 8.2.0 and the owner package lock lists 8.0.0. The loader error alone does not establish which assembly was already bound.

## Debugger evidence

| Module | Baseline → edit in `Program.cs` | Runtime observation |
| --- | --- | --- |
| Tenants | Unverified | Direct Platform tool refused local Builds configuration or tag inspection (`HXW009`). |
| Parties | Unverified | Source preparation also refused the producer mismatch (`HXW009`). |
| Folders | 4 → 5 | `SM2-Folders` |
| Projects | 12 → 13 | `SM2-Projects` |
| EventStore | 13 → 14 | `SM2-EventStore` |
| Memories | 19 → 20 | `SM2-Memories` |
| McpCli | 17 → 17 | Version output changed in the run-scoped executable. |

[Diagnostic excerpts](diagnostics.txt) retain the CLI refusals, preparation warnings, loaded modules, debugger thread IDs, source locations and observed output. Job paths use `<job>`. The original scratch directories were disposable.

The server probes used the ordinary executable projects in [PlatformServerBindings](../../../src/Hexalith.Platform.Composition/PlatformServerBindings.cs). They stopped at `WebApplication.CreateBuilder(args)` before any host started. For each edit, the marker printed before the breakpoint on the original statement one line lower. This demonstrates source selection in the isolated Debug process. **No server probe demonstrates a request through a ready composition.**

McpCli ran directly from each runner’s `tools/mcpcli/bin/Hexalith.McpCli/debug/Hexalith.McpCli.dll` while the model was building. The debugger stopped at `Program.cs:17` with symbols in both runs. Continuing `--version` printed `3.0.0+7409a8b5b95130b6cad9e9f80235da65495c8be8` and then the same text prefixed by `SM2-McpCli `. Both processes exited 0. The baseline PDB hash was not captured. The baseline McpCli source hash was reconstructed with `git cat-file --filters` at the pinned commit. Source hashes use checkout bytes, including CRLF where configured. The inserted server line ended in LF. Neither run established gateway readiness.

## Reproduction and cleanup

Codex ran on Ubuntu 26.04 x64 with .NET SDK 11.0.101, runtime 11.0.1, Docker 29.10.2, Aspire 17.0.2 except the Projects retry, isolated Dapr CLI 1.19.1 / runtime 1.19.3 and netcoredbg 3.2.0-1092 (archive SHA-256 `080eb3b2d2152465f599d3b33d1ee6e747794e11cc0a3773ec689f5e5f2c5afa`).

1. Create a clean workspace with `run-with-temp`. Set private XDG data, state and cache directories under `$TMPDIR`. Clone each root locally with `git -c submodule.recurse=false clone --shared --no-checkout` and check out the recorded commit detached. Exclude uncommitted changes from shared checkouts. Parties advanced during inspection, so the results use a fresh rerun at `0aaa4fed`.
2. Start with zero initialized references. Run `git -c submodule.recurse=false submodule init`, clone each direct gitlink from its local object store and check out its recorded SHA detached. Do not initialize children. Compare the root `.gitmodules` paths with index mode 160000, every HEAD with its gitlink and every child gitlink with absence of a `.git` marker. The direct digest hashes sorted UTF-8 lines `<path> <sha>\n`. The five roots matched before and after the probes with zero nested checkouts. Local Git emitted commit-graph warnings. No shared metadata was repaired.
3. Run `dotnet tool restore` and `dotnet tool run hexalith-module -- --version`. Set `m=module/hexalith.module-manifest.v2.json` for a domain, or prefix that path with `references/Hexalith.<Owner>/` for a technical module from Platform. Use `dotnet tool run hexalith-module --` for the commands below. For Tenants only, restore from its direct Platform directory and invoke that CLI DLL from the Tenants root for separate validation and preparation diagnostics. Keep the missing local pin visible.
4. Run `validate --manifest "$m" --adoption --output human` and repeat with `--output json` for domains. Omit `--adoption` for technical JSON validation. Launch `debug --manifest "$m"` with the local tool in the background. Keep the wrapper alive and observe `$XDG_DATA_HOME/hexalith-builds/g4-runs/<runId>.json` concurrently. Match the new run ID and manifest SHA-256. While the run is starting, capture `ContentHash` from `$XDG_DATA_HOME/hexalith-builds/g4-workspaces/<runId>/source-mapping/mapping.json`.
5. For McpCli, watch that run’s workspace for the Debug DLL, PDB and runtimeconfig. Launch `netcoredbg --interpreter=cli -- dotnet <dll> --version` as soon as all three exist. Set `break <absolute Program.cs>:17`, then `run` and `continue` after the hit. **Failure cleanup removes the mapping and executable before debug returns.** Repeat in a fresh copy at the same pins after changing `Console.Out.WriteLine(version);` to `Console.Out.WriteLine("SM2-McpCli " + version);`.
6. Wait for each debug process and read the terminal state before the wrapper exits. Early refusals have no recorded mapping or environment. All six allocated attempts used 600 seconds without override and reported complete failure cleanup. No ready run needed `down`. If a rerun becomes ready, complete the live checks and stop only the verified run with `down --run-id <owned-id>`.
7. For separate server diagnostics run `prepare-build --manifest "$m" --mode source --workspace "$TMPDIR/prep-<Owner>" --output json`. Pass the emitted environment unchanged into `dotnet build <project> -c Debug --artifacts-path "$TMPDIR/build-<Owner>" --disable-build-servers -m:2`. Launch netcoredbg as above and break on the builder line in the table. Quit at the hit. Insert `Console.WriteLine("SM2-<Owner>");` immediately before that statement, rebuild and repeat at the shifted line. Restore original source bytes. Disposable copies contained the debugger history and build outputs.

For closure, resolve each listed owner or tool failure, repeat at the selected pins and retain the [SM-2 checklist](../../../templates/domain-module-enrollment/sm-2-checklist.md). Require actual minimum readiness, loaded identities, a bound breakpoint and observable edit in the running module, source restoration and verified cleanup. Keep owner sign-off, Story 3.12 and candidate qualification separate.
