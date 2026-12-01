# EXT-HOST-1 — Agents Audit Query Caller-Authority Enrollment (2026-12-01)

## Disposition

- **EXT-HOST-1 status:** `Committed` (`dependencyAvailable: false`). Live qualification remains closed pending an accepted replacement target, accepted deployment profile, trust anchors, and installed `192.168.1.30` / `OQ-5.4-1` owner inputs.
- **Scope of this delivery:** Enrolls domain `agent-interaction` and all nine Agents audit queries in `AgentsHostComposition` (`Configure<T>`, covering both Development and accepted-launch topologies) using Platform's existing EventStore caller-authority and workload-assertion configuration keys, removes duplicate `/alive` and `/ready` health-check route registrations in `PlatformAgentsHostComposition.UsePlatformAgentsHost()` so `UseEventStoreDomainService()` owns those anonymous probes without route ambiguity, proves end-to-end RS256 `eventstore:bound-query-authority-v1` direct and delegated caller binding plus fail-closed pre-read denials across the real EventStore gateway (`Hexalith.Platform.EventStoreHost`) and `Hexalith.Platform.Agents.Host` `/query`, and extends `eng/ext-host-1/verify_full.py` component qualification (`AGENTS_HOST_FILTER` / `AGENTS_HOST_CELLS`) while keeping live qualification fail-closed.

## Enrolled Domain and Query Types

- **Domain (`AgentsHostComposition.AuditQueryDomain`):** `agent-interaction`
- **Enrolled `QueryType` constants (`AgentsHostComposition.EnrolledAuditQueryTypes`, ordinal order `0..8`):**
  0. `get-agent-audit-availability`
  1. `get-agent-generation-evidence`
  2. `get-agent-interaction-context-evidence`
  3. `get-agent-interaction-gate-evidence`
  4. `get-agent-interaction-status`
  5. `get-agent-posting-evidence`
  6. `get-agent-proposal-approval-evidence`
  7. `get-agent-proposal-edit-evidence`
  8. `get-agent-proposal-regeneration-evidence`

### Standard EventStore Configuration Keys Wired

- **`eventstore`:**
  - `Authentication__QueryAuthority__RequiredQueries__agent-interaction__0..8`
  - `Authentication__QueryAuthority__GatewayWorkloadId=eventstore`
  - `Authentication__DaprInternal__Audience=eventstore`
  - `Authentication__Workload__Audience=eventstore`
  - `Authentication__WorkloadIssuer__Workload=eventstore`
  - `Authentication__WorkloadIssuer__ClientId=eventstore`
  - `Authentication__WorkloadIssuer__AudienceScopePrefix=eventstore-audience.`
  - `Authentication__WorkloadIssuer__OperationScopePrefix=eventstore-operation.`
  - `Authentication__WorkloadIssuer__EnableResourceBindingRequests=true`
- **`agents`:**
  - `EventStore__DomainService__AppId=agents`
  - `Authentication__Workload__Audience=agents`
  - `Authentication__Workload__AllowedCallers__0=eventstore`
  - `Authentication__QueryAuthority__GatewayWorkloadId=eventstore`
- **No fake credentials or trust anchors:** Neither `Authentication__WorkloadIssuer__ClientSecret` nor symmetric signing keys are injected.

## Exact Repository Revisions Observed

| Repository | HEAD Commit | Working-Tree State |
|---|---|---|
| `Hexalith.Platform` | `8dcd94f243f79049b9f5dafa930cde975f082db9` | Uncommitted edits for this change (no edits to `Hexalith.Platform.EventStoreHost.csproj`, `eng/module-intake.json`, or `Hexalith.Platform.slnx`) |
| `Hexalith.Platform/references/Hexalith.EventStore` | `d118c1f86b53b1bc723fcecb7107335b993f5951` | Clean |
| `../agents` (`Hexalith.Agents`) | `a0dd9075568f4cdedf78d7b3e1ccf2f85f230742` | **Uncommitted local changes present** (`AgentInteractionAuditQueryHandlerBase.cs`, all 9 audit query handlers, `HttpAgentAdministrationContextProvider.cs`, `IAgentAdministrationContextProvider.cs`, `AgentInteractionAuditQueryHandlerTests.cs`, `AuditQueryIsolationTests.cs`, and `spec-5-4-prove-trusted-principal-tenant-party-and-approver-readiness.md`); not modified by this Platform change |

## Verification Results

| Check | Result |
|---|---|
| `dotnet test --project tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj` (Debug) | **22/22 passed**, 0 failed, 0 skipped (16 existing including anonymous HTTP `GET /alive` `200` and `GET /ready` `503`/`200` probe checks + 6 new end-to-end caller-authority tests using `AgentsHostComposition`-derived config across all 9 queries direct + delegated, fallback `ITenantAccessReader` allow/deny + backend `null` denial, unenrolled gateway, workload-only/non-human origins across all 9 queries, legacy `OriginatingQuery=null` + tampered `OriginatingAssertion`, cross-tenant/subject/wire tampering including `CallerAuthority=null`/delegated tamper, and 3 binding-refused grant scenarios) |
| `dotnet test -c Release --project tests/Hexalith.Platform.Agents.Host.Tests/Hexalith.Platform.Agents.Host.Tests.csproj` (Release / package mode) | **22/22 passed**, 0 failed, 0 skipped (validates Release `<PackageReference>` edges against published EventStore packages) |
| `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class "Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests"` | **3/3 passed**, 0 failed, 0 skipped (Dev & accepted-launch topologies, plus negative checks on the other 5 resources and absent fake authority/secret keys) |
| `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class "Hexalith.Platform.Composition.Tests.AgentsHostCompositionTests"` | **24/24 passed**, 0 failed, 0 skipped |
| `tuple-ci` `current-model-boundary` 6-class group (`eng/tuple-ci-current-suites.json`) | **88/88 passed**, 0 failed, 0 skipped (`requiredCount` updated `87 -> 88`, `REQUIRED_TOTALS["current"]` `443 -> 444`) |
| `python3 -B -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v` | **23/23 passed** (including `test_verify_full.py` assertions pinning both `--filter-class` targets and all 6 new `AGENTS_HOST_CELLS`) |
| `python3 -B -m unittest discover -s eng -p 'test_tuple_*.py' -v` | **22/22 passed** |
| `python3 eng/verify-platform-pins.py` | **Exit 0** |
| `python3 eng/run_tuple_ci.py --audit-only --suite current --artifacts /tmp/ext-host-1-audit-builds-final --evidence /tmp/ext-host-1-audit-tuple-ci-final` | **Exit 0** (Note: omitting `--artifacts` fails closed in `prepare_builds_artifacts.py --require-recorded` while the Platform working tree has uncommitted edits; once committed on a clean tree, `--audit-only` without `--artifacts` runs directly) |

## Unchanged Live Qualification Gates

- `eng/verify-agents-host.sh --mode Full` continues to exit 1 with `DependencyNotAvailable: EXT-HOST-1` and `dependencyAvailable: false`, `liveEffects: 0`.
- Live availability still requires a Committed `EXT-PROTECTION-1` record, exact accepted replacement target/profile/plan, production trust anchors, installed `192.168.1.30` / `OQ-5.4-1` owner inputs, and register acceptance.
