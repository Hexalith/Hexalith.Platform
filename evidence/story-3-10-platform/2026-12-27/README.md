# SM-1 local evidence, 27 December 2026

**Blocked.** No operation completed through McpCli. This record gives no local MVP or candidate acceptance. Both attempts use Platform `a8d8eb107ede5472d99c1eb2be3da136f6c16d92`. Later gitlink changes on the shared branch require a fresh run.

## Startup and cleanup

| Mode | Run | Duration | Deadline | Override | Result |
| --- | --- | ---: | ---: | --- | --- |
| [Source](source-run.json) | `0ee4e4d9effcfd62771ee7462afd35ba` | 600.3508527 s | 600 s | None | Exit 3, `HXR027`, writer cutover timed out |
| [Package diagnostic](package-run.json) | `3aa413339ed5c53225c1d7857c00a616` | 30.8769695 s | 600 s | None | Exit 3, `HXR020`, McpCli restore failed |

**Source.** The final failure report named 15 unready resources out of 33 tracked. Parties, Projects and Tenants had finished. At 09:51:33 UTC their three host observation files were missing from the eleven required by the gateway. The gateway returned HTTP 503 on `/ready`. Its route catalog and writer protocol were unhealthy. Both gateway extensions loaded. The evidence does not establish why the three hosts stopped. There was no passing synthetic tenant task result. The runner's summary sampled the 33 resources at 09:45:57 UTC. Use the later startup failure list for the timeout. The process sample groups observed assembly hashes by PID. Gateway PID 1088428 mapped several files from the reader directory as well as the gateway build directory. No runtime identity is inferred for an exited host.

**Package.** NuGet reported `NU1109` before AppHost startup. The [McpCli override](../../../references/Hexalith.McpCli/Directory.Build.props#L27) selects `Hexalith.Commons.UniqueIds` 3.0.9. The cached Parties.Contracts 4.1.0 and EventStore.Contracts 7.7.0 archives matched the [owner lock](../../../eng/owner-packages.lock.json) by SHA-512. Both declare a minimum of 3.0.10. No owner image ran in this attempt.

**Cleanup.** Both exact-ID teardown commands returned `HXI001` and exit 0. No run-labeled containers, volumes or workspace remained. After source teardown, the Aspire network shared by the seven run-labeled containers still existed. I checked it was empty, removed it by the recorded full ID and verified its absence.

## Reproduction

Use the [complete selector](../../../README.md#run-the-complete-local-platform) from a clean checkout with only direct references initialized. The runs used a disposable Linux workspace, private `XDG_DATA_HOME`, the pinned Builds tool, Dapr CLI 1.19.1 and runtime 1.19.3. Keep the runner's default deadline. Tear down each run by its own ID after collecting the observations.

```bash
dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode source --output json
dotnet tool run hexalith-module -- down --run-id <source-run-id> --output json
dotnet tool run hexalith-module -- run --manifest module/hexalith.module-manifest.v2.json --mode package --output json
dotnet tool run hexalith-module -- down --run-id <package-run-id> --output json
```

## Source catalog and invocation boundary

The [source record](source-run.json) separates the generated routing catalog, the assemblies loaded by the catalog reader, and the files observed in running processes. SHA-256 values for files in the tool output describe build products. Only assemblies enrolled in the generated McpCli manifest can supply local operation descriptors.

The generated routing catalog contained 166 operations. Filtering for public, agent-eligible entries left 66 routes. These counts describe the input to the gateway. They establish neither connected discovery nor successful invocation.

| Owner | Commands | Queries | CLI and stdio MCP diagnostic attempts |
| --- | ---: | ---: | --- |
| Tenants | 10 | 5 | `tenants.update-tenant`, `tenants.get-tenant` |
| Parties | 4 | 4 | `parties.update-party`, `parties.get-party` |
| Folders | 16 | 17 | `folders.create-folder`, `folders.get-folder-indexing-status` |
| Projects | 0 | 10 | `projects.list` |

Memories has only internal entries. Conversations supports Projects and has no public agent-eligible route. EventStore hosts the gateway and McpCli is the local client.

The runner built the Contracts projects from source. At the pinned revision the [McpCli manifest generator](../../../references/Hexalith.McpCli/src/Hexalith.McpCli/Build/ModuleAssemblyManifest.targets) selects flagged package references. It generated zero entries. [ManifestLoader](../../../references/Hexalith.McpCli/src/Hexalith.McpCli/Hosting/ManifestLoader.cs) loads only those entries. The [tool project](../../../references/Hexalith.McpCli/src/Hexalith.McpCli/Hexalith.McpCli.csproj) explicitly enrolls Projects, Parties and Tenants. Folders is absent.

With an empty private profile home, offline `modules`, `query tenants.get-tenant`, `send tenants.update-tenant` and `mcp --transport stdio` all exited 2 with `catalog_empty`. The connection probes bound the plan's loopback gateway, realm issuer, audience, tenant and `bearer-env` together. The default realm contained seven service accounts and no human caller. No bearer token was supplied. The [opt-in Folders caller](../../../docs/contracts/realm-contract-v1.md#run-scoped-folders-probe-caller) only has one Folders permission.

The recorded probes ran during startup, before the timeout. They used the plan’s McpCli DLL with `EVENTSTORE_GATEWAY`, `EVENTSTORE_ISSUER`, `EVENTSTORE_AUDIENCE`, `EVENTSTORE_TENANT` and `EVENTSTORE_TOKEN_SOURCE` from the same run. The tenant came from `plan.tenantNamespace`.

The CLI used `modules`, `send` and `query`. The stdio client initialized MCP, listed tools and called `list_modules`, `send_command` and `run_query`. Both surfaces returned `unauthorized` for discovery. All named calls returned `catalog_empty` at [local catalog access](../../../references/Hexalith.McpCli/src/Hexalith.McpCli.Core/Execution/OperationExecutor.cs#L66), before payload validation, connected operation matching or gateway submission. No request reached business execution.

| Required refusal | Observation | Verdict |
| --- | --- | --- |
| Ineligible | Both surfaces stopped at `catalog_empty` for UI-only `tenants.get-global-administrators` and confirmation-required `tenants.set-global-administrator`. | NOT VERIFIED |
| Disabled module | No enrolled operation could reach the served-module check. | NOT VERIFIED |
| Mismatched contract | No enrolled operation could reach digest comparison. | NOT VERIFIED |
| Unauthorized invocation | Missing credentials stopped discovery. The named calls never reached gateway authorization. | NOT VERIFIED |

**Probe limits.** The Tenants, Parties and Projects probes used payloads from the [McpCli vectors](../../../references/Hexalith.McpCli/tools/conformance-vectors/v1/current/modules), with the run tenant substituted for payload `TenantId`. They omitted the vector setup and envelope. The ineligible probes used empty objects. The Folders create probe supplied only a payload key and omitted the task extension. A valid retry needs a matching canonical uppercase ULID in the payload and CLI `--idempotency-key` or MCP `idempotencyKey`, plus an allowlisted `extensions.taskId`. See [command validation](../../../references/Hexalith.McpCli/src/Hexalith.McpCli.Core/Execution/OperationExecutor.cs#L166) and [CreateFolder](../../../references/Hexalith.Folders/src/Hexalith.Folders.Contracts/Commands/CreateFolder.cs#L9).

Resume with source-aware Contracts enrollment including Folders, an authorized local caller and owner-approved test data. Recheck the selected catalog, expected command effects and query results on both surfaces. Use controlled disabled and mismatched cases and verify each denial at the intended check. Keep these observations separate from a new run.
