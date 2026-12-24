---
title: "Generate the staging realm and register staging clients"
ticket: 19
status: blocked
interactive: true
review: "medium"
baseline_revision: "2e8a69271a1190081e199b29f4e524e7ba1e68be"
blocked_at: "2026-12-24"
blocked_reason: "Disposable Keycloak scope only. Shared realm provisioning and isolation evidence, the EventStore staging lifecycle predicate, isolated export measurement and Story 4.9's approved capture-lag bound remain open."
---

## Disposable staging realm, 2026-12-24

The user selected Keycloak 26.6.4 in a disposable container and the test realm
`hexalith-staging`. Shared Keycloak remains unchanged. The
[operator guide](../../../../../docs/contracts/staging-realm.md) describes the
two steps and their authority boundaries. The test owns the fresh realm
bootstrap. A staging service account registers McpCli and the three synthetic
clients. The initial import supplies the gateway, groups and policy.

## Verification & AC Proof

Paths in this table start at the Platform repository root. The fixture uses a
test publication verified by the Builds release codec and a temporary loopback
TLS endpoint. No retained release or production key is involved.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| “applied forward-only” | `src/Hexalith.Platform.Composition/PlatformStagingRealm.cs:33`, `:109` | `StagingBootstrapBindsTheReleaseAndKeepsDevelopmentOut`, `RegistrationRefusesAChangeInSelectedWorkloadPrincipals`, `StopsAtFirstRefusalAndNeverUpdatesAnExistingClient`, live staging test | The initial plan binds the contract version, release and selected configuration. Changed workload and callback inputs fail. Registration only creates clients. A duplicate stops with HTTP 409. Shared issuance, upgrades and activation under the staging lock remain NOT VERIFIED. |
| “distinct clients per surface” | `src/Hexalith.Platform.Composition/PlatformStagingRealm.cs:57`, `:95` | `RegistrationIsCreateOnlyAndKeepsSyntheticSurfacesDistinct`, live client readback | Gateway exchange enabled. Other clients have exchange and full scope disabled. The synthetic service token names one tenant, one service surface and only the gateway audience. No role or permission claim. |
| “staging-only tenant-lifecycle clause” | `src/Hexalith.Platform.Composition/PlatformStagingRealm.cs:62` | `RegistrationRefusesDrift`, live staging test | The staging contract attribute survives import and readback. EventStore enforcement remains NOT VERIFIED. The marker alone grants no admission. |
| “no write access beyond its realm” | `tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs:130` | `RejectsWrongManagementTargetBeforeDispatch`, live staging test | The test registrar has only realm-local `view-realm` and `manage-clients`. Wrong management targets fail before dispatch. Shared-server isolation remains NOT VERIFIED. |
| “no backup or restore access” | `tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs:134` | Inspect fixture role set and container inputs | The fixture supplies no backup, restore or database access. Effective hosted permissions remain NOT VERIFIED. |
| “exported off-cluster within the declared bound” | `src/Hexalith.Platform.Composition/PlatformLocalRealm.cs:457` | `verify_preflight.py`, live realm readback | Both event switches enabled. Bounded durable export remains NOT VERIFIED. Story 4.9 has no ratified maximum. |
| “isolated synthetic realm, exporter and independent durable sink” | `infrastructure/identity-event-exporter/preflight/README.md:7` | `verify_synthetic_evidence.py`, exporter replay and preflight checks | All 30 fixture cases matched. Replay reconciled seven observations. The independent measurement remains NOT VERIFIED. Twelve technical inputs, monitor appointment and separate authorization are pending. |

## Review

An independent medium two-pass review covered the shared renderer and contract,
the staging API, both new test files, local callers, declarations, release types,
callback validation and the operator guide. One confirmed issue let a changed
workload set reuse the same registration digest. The new EventStore and
Conversations case reproduced the failure. The digest now covers the entire
value-free initial import and registration list. Reordering the same declarations
still passes. No rejected findings.

Ruling: Use individual client creation after the fresh realm import - the
realm-scoped account received HTTP 403 for bulk import - a partial run needs
readback and reconciliation before further changes.

## Checks

The [reproduction commands](../../../../../docs/contracts/staging-realm.md#disposable-verification)
use `run-with-temp` and the pinned published Builds tool. The Release build ran
with `-p:NuGetAudit=false` and returned 0 errors and 11 existing deprecation warnings.
The .NET checks use the built xUnit executable with the following filters.

- `-class` for `PlatformStagingRealmTests`, `PlatformLocalRealmTests`,
  `PlatformOperatorRealmTests`, `PlatformProjectsNativeRealmTests` and
  `PlatformRealmTransportTests` passed 133 tests with zero skips.
- `run-with-temp python3 -B -m unittest discover -s infrastructure/identity-event-exporter -p 'test_*.py'`
  passed 61 tests. The [preflight checks](../../../../../infrastructure/identity-event-exporter/preflight/README.md#usage-and-verification)
  reproduced the exporter and observations byte for byte. The preflight verified
  ten pins and reported `WITHHELD_INCOMPLETE_EVIDENCE`. The 4.14 package check
  verified 20 inputs and eight synthetic cases. Stage 1 remains held.
- With `HEXALITH_PLATFORM_LIVE_SMOKE=1`, the `-method` filters for
  `LiveStagingRegistrationUsesOnlyTheDisposableRealmAsync`,
  `LiveRealmEnforcesMcpCliGrantsAndExchangeBoundaries` and
  `LiveFoldersProbePkceTokenPassesOnlyItsGatewayAdmissionAsync` passed three
  tests with zero skips on Keycloak 26.6.4. The staging run used HTTPS and
  verified the issuer, create-only registration, duplicate refusal and synthetic
  token claims. The final Docker inventory contained no test containers from
  these runs. The wrapper removed the temporary workspace.
