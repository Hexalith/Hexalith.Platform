# Story 4.36 · Local owner evidence, 25 December 2026

**Blocked on released owner builds, qualification and approval.** The two owner working trees now implement a direct, non-administrator staging flow. This record supplements the [release review](tickets/story-obtain-the-eventstore-staging-admission-predicate-result.md). The selected packages and Platform declarations remain unchanged. No check mappings, enrollment, grants or approvals follow from this run.

## Tested scope

| Owner working tree | Checkout HEAD at final joint test | Relevant code and evidence |
| --- | --- | --- |
| EventStore | `8bae48825d8fb219130011979df4394f839faabf` | `docs/security/staging-tenant-admission.md`, `RealmAdmission`, `RealmAdmissionProjection`, `RealmAdmissionMonitor`, the gateway controllers, `AggregateActor`, `EventPersister` and `RealmAdmissionTests` |
| Tenants | `f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6` | `module/hexalith.module-manifest.v2.json`, `TenantCatalogDeclarations`, `TenantAggregate`, projections, `RunTenantTests.cs` and `RunTenantTests.Gateway.cs` |

These are uncommitted changes in sibling repositories. A parallel EventStore provisioning fix advanced its checkout from `3678848dcc226053f0bf27465cb0466167d3abcc` during the work. The base commits alone do not reproduce the edits. The proposed Tenants manifest has SHA-256 `5343ced672855f9d075eb3ec1b18e0f335329ebda5414e1993a67048255038a3`. Offline `hexalith-module validate --manifest module/hexalith.module-manifest.v2.json` passed using the cached 6.23.2 CLI.

The joint Debug test used local project references. Its dependency file labels EventStore 7.6.0 and Tenants 8.2.4. These labels describe the build settings. The following SHA-256 values identify the **local test directory DLLs only**. Never transfer this evidence to the released packages with those version numbers.

| Local assembly | SHA-256 |
| --- | --- |
| Hexalith.EventStore.Gateway | `71a5ef9e46119ca802e5d29c2c97918c6ad299c954a6105459a62d88dccd7391` |
| Hexalith.EventStore.Server | `1783848773f9f38f8255bdcc04eccdf04e8a5ece9702d75b1c87872a76e502bb` |
| Hexalith.EventStore.Contracts | `02d999fa6a65566a21eb81861a3a096e76034ebbc5d8e1093474360a3933ffea` |
| Hexalith.EventStore.ServiceDefaults | `a57a645ac0ddd335c221e325bddd63e74fa8e9b33cfb1858ab996b277e81fa03` |
| Hexalith.Tenants.Contracts | `ffb27977ac02fe60ee8d799a77655c611a9b6b6d9303a8b5a0fc8e000d30380c` |
| Hexalith.Tenants.Server | `cc1e1df578f93e3095fd4efa444f9c3d6970fc946c23dbddc19a6c4d6e33e883` |
| Hexalith.Tenants.Server.Tests | `67823d109d1c33b67ad44a5599ef8fe8d9b4f2f7e429aa308df03f1e35ecdcc8` |

## Direct flow

Tenants proposes a separate `tenant-run-lifecycle` declaration on `tenant-api`. Neither existing creation command loses its administrator check. The fixed synthetic operator task remains separate. Enabling the new flow requires a staging host, a verified realm binding, `platform.stagingTenantLifecycle` set to the string `true`, the exact three operations and one run target distinct from the fixed tenant.

The gateway requires all three operations in one committed schema-three catalog. The incomplete-catalog fixture omits cleanup and refuses creation before dispatch. The gateway requires an authenticated `synthetic-service` subject, the matching service surface, audience `hexalith-eventstore`, the exact string claim `eventstore:synthetic=true`, one fixed tenant grant and current `hexalith-synthetic-admission` membership. Ordinary users require `hexalith-admission` in the configured realm. Test permissions came from fixtures. The existing grant-free staging client template supplies no lifecycle permission by itself.

| Local case | Observed outcome |
| --- | --- |
| A creates with `tenants:create-run` and boolean `isSynthetic: true` | Gateway maps `platform:tenants` to the historical storage partition. Tenants accepts an empty verified prefix and emits a marked `TenantCreated` naming A and a reader assignment to A. The local writer records the verified service origin. The run is absent from the ordinary membership index. |
| A calls `get-tenant` | The generated host filter admits the exact detail request for forwarding. The gateway checks the native creation batch, current membership and permission. Tenants returns detail to its reader. The gateway sets `no-store`. |
| B attempts read and cleanup | B has the same synthetic group and permissions. The gateway refuses both. No cleanup command is dispatched. A can still read. Tenants also rejects cleanup with a foreign subject. |
| Revocation inside the aggregate actor | The actor fixture refused an unenrolled source before invoking the domain. With enrollment, the fixture revoked the grant during domain execution. The actor refused the append, left the stream at sequence zero and published no event. |
| Revoke A while cleanup is pending | The pending grant fails its current-authority check. A new submission is refused. Re-granting membership does not revive the old submission. |
| A submits fresh `disable-run-tenant` with `tenants:cleanup-run` | Tenants removes the reader and disables the record. Projection readback shows no members and disabled status. A loses read access. History is retained. |
| Missing proof, target or marker mismatch, duplicate marker, wrong operation, missing grant, stale or gapped feed | Owner tests refuse the affected operation. The monitor rejects a foreign realm snapshot and invalidates membership on disconnect. Restore requires a new live snapshot. |
| Production profile | Gateway configuration rejects the staging clause, including a disabled value. With the clause absent the controller refuses marked creation before actor access or dispatch. These are isolated component cases. |

## Reproduction and limits

From the Tenants checkout with EventStore at `../eventstore`, the following commands exercised three local tests on .NET SDK 11.0.101. An explicit common EventStore build version avoids mixing assembly versions from the two repositories' different catalogs.

```bash
run-with-temp bash -eu -c '
  export DOTNET_PROCESSOR_COUNT=4
  dotnet build tests/Hexalith.Tenants.Server.Tests/Hexalith.Tenants.Server.Tests.csproj \
    -c Debug -m:2 -p:HexalithEventStoreFromSource=true \
    -p:HexalithEventStoreRoot="$(realpath ../eventstore)" \
    -p:HexalithEventStoreVersion=7.6.0 -p:EnablePrivateOwnerSourceReadProof=true \
    --artifacts-path "$TMPDIR/linked"
  dotnet "$TMPDIR/linked/bin/Hexalith.Tenants.Server.Tests/debug/Hexalith.Tenants.Server.Tests.dll" \
    -class Hexalith.Tenants.Server.Tests.Aggregates.RunTenantTests
'
```

The test uses the JWT validation callback with fixture identities, the compiled catalog, controller actions, in-memory actor storage, the event writer, SDK command-source verification, the aggregate and actual query/projection handlers. Delivery, workload claims, complete-source inputs and realm admin events are simulated. The fixture does not establish a real issuer signature, live Keycloak delivery, durable actor commit, distributed revocation or hosted isolation. The generated API also built against the local EventStore source. Aspire preflight did not establish runtime evidence because of an EventStore CLI dependency error and local certificate trust in Tenants.

## Other local checks

| Scope | Results |
| --- | --- |
| Tenants server, Release with the pinned SDK | 2,024 passed. The coverage report showed full branch coverage for `TenantAggregate`. |
| Tenants contracts, Release | 877 of 878 passed together. Offline release recovery exceeded the 15-minute limit. All 12 tests in the focused recovery, catalog and naming rerun passed, including that case. |
| Tenants generated REST API, Debug with EventStore source | Build succeeded with no warnings. The joint test exercised the generated-host filter for detail forwarding, roster refusal and ambiguous creation markers. |
| EventStore admission and startup registration, Release | 27 passed, including denial before invocation, grant loss during processing, disconnect, restore and production profile checks. |
| EventStore controllers, authentication and authorization, Release | 1,526 passed. This includes the 16 realm cases also counted in the focused admission run. |
| EventStore contracts, Release | 1,928 passed together. Two failures passed on rerun. Linking the restored assets into the expected path in the disposable checkout cleared all 116 projection adapter tests. Disabling the MSBuild server cleared the timeout in the package authority check across 74 projects. Two release-only tests for trusted effects and reminders skipped because no package inventory was supplied. |
| EventStore generator and ServiceDefaults, Release | 355 generator tests and 210 ServiceDefaults tests passed. |
| EventStore generated scope checks and event writer, Release | 115 tests passed. |
| Platform reference checks | `run-with-temp python3 -B -m unittest discover -s checks/reference -p 'test_*.py'` passed 27 tests. This leaves the [existing coverage refusal](tickets/story-obtain-the-eventstore-staging-admission-predicate-result.md#437-publication-checks) in place. |

## Remaining decisions

- **4.36** requires matching published gateway, SDK and Tenants revisions, archive digests, independently qualified receipts, trusted realm and declaration binding, exact command-source enrollment, and Tenants review of the flow and mapping. The old SDK denies the new service operations. A trusted observer must supply current admin events and an approved freshness bound. The local grant check requires a shared projection instance. Cross-replica delivery and asynchronous cross-module actor continuity remain unsupported.
- **[4.37](tickets/story-clear-the-tenants-checks-for-retained-publication.md)** still requires approval of how the proposed flow maps to `tenant-management`, separate positive administrator coverage and a permitted fixed-tenant read. The three registry mappings remain empty. Publication stays blocked.
- **[4.38](tickets/story-register-release-clients-and-prove-staging-realm-isolation.md)** still requires the matched signed release, authorized enrollment and hosted isolation evidence. Keep enrollment on hold.
