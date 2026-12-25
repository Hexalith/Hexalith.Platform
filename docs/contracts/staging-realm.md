# Staging realm preparation

For a shared reservation use the [closed bootstrap, verification and rollback
procedure](staging-realm-bootstrap.md). The human creates a disabled empty
realm. The staging-only manager can then apply the first release one approved
operation at a time with all applications disabled. The enabled fresh import
below cannot take over that handoff.

[PlatformStagingRealm](../../src/Hexalith.Platform.Composition/PlatformStagingRealm.cs)
prepares an initial Keycloak 26.6.4 realm and a create-only registration
request. The caller supplies an independently verified Builds release, the
selected module declarations, the exact HTTPS issuer, a canonical synthetic
tenant and one approved HTTPS callback for the synthetic UI. The test uses
`hexalith-staging` on loopback. No shared hostname, realm or callback is
assigned by this component.

## Inputs and ownership

- The release's `realmContractVersion` must match the schema identifier
  `hexalith.realm-contract.v1` from the embedded [shared contract](realm-contract-v1.md).
  The release digest identifies that publication. Use the same verified release
  and declaration set throughout the attempt.
- The issuer path must be `/realms/staging` or end in a realm name with
  `-staging` after lowercase alphanumeric labels. Each label starts with a
  letter. The issuer has no credentials, query, fragment or trailing slash.
  Check the approved origin independently before any hosted operation.
- Keep the tenant and callback fixed for the attempt. The caller must bind the
  declarations to the selected release and verify callback ownership. The
  renderer admits the gateway and selected application principals from the
  declaration set. Development-only binding grants require separate hosted
  enrollment and the renderer refuses them.
- Use the dedicated staging management identity on the private administration
  path. Never hand this identity to an application. The disposable fixture
  provisions its own service account with `view-realm` and `manage-clients`
  inside its realm only. It creates no master administrator.

## Initial generation and registration

1. Call `PlatformStagingRealm.Prepare`. Its `Bootstrap` property contains the
   initial realm settings, empty admission groups, exchange policies, workload
   clients and scope mappings. It has no application credentials. Confidential
   workload secrets use `HEXALITH_STAGING_SECRET_<CLIENT>` placeholders
   with uppercase client IDs and underscores replacing hyphens. The
   requester-audience provider must be present. Use this import **only for a
   fresh realm**. Never restore or replace an existing realm from it.
2. Under the staging lock, pass a dedicated authenticated `HttpClient` to
   `RegisterClientsAsync`. Disable redirects and retries. Set the base address
   to the approved private HTTPS origin plus `/admin/realms/<realm>/`.
   The method reads the selected realm. `RegistrationFor` compares the
   instance attributes, release and registration digests, TLS, event and
   session settings. The registration digest covers the initial import and
   client requests before secret resolution. It detects a change in the
   selected workload set or UI callback between preparation and registration.
   The caller still needs to check effective grants on the server.
   A mismatch stops registration. Each individual
   `POST clients` must return HTTP 201. The first refusal stops the operation.
   The earlier creations remain. Reconcile collisions and uncertain results
   through readback. This path supplies no overwrite, deletion or upgrade.
3. Inspect the clients and effective grants. McpCli retains agent PKCE with no
   synthetic flag. Separate synthetic UI, agent and service clients carry
   `eventstore:synthetic=true`, one surface and the instance tenant. They have
   no role grants, optional scopes, admin audience or token exchange. The UI
   uses the specified callback. The service uses client credentials.
   Enrollment, delivery and rotation of hosted secrets remain operator inputs.

The staging-only `platform.stagingTenantLifecycle` realm attribute declares
intent. EventStore owns enforcement of group membership, tenant creation,
actor continuity and cleanup. The synthetic marker alone grants no admission.
Keycloak event recording supplies the source for export. The independent
exporter, durable readback and maximum capture lag require separate evidence.

## Disposable verification

Run the following command at the repository root with the pinned SDK dependencies,
Docker and cached Keycloak 26.6.4 available. For both `2674` tests also
preload the [pinned 26.7.4 and PostgreSQL 15.15 images](../implementation/story-4-35-keycloak-26-7-4.md#exact-build-and-method)
by digest. The tests use loopback ports and remove their owned containers.
The clustered handoff uses two TLS nodes, one temporary database and a
dedicated Docker network. It creates no master principal.

```bash
run-with-temp bash -eu -c '
  export HEXALITH_PLATFORM_LIVE_SMOKE=1
  export HexalithBuildsRoot="$PWD/references/Hexalith.Builds"
  export HexalithBuildsPublishedToolRoot="$HOME/.nuget/packages/hexalith.builds.module.cli/6.23.2/tools/net11.0/any"
  n=Hexalith.Platform.Composition.Tests
  dotnet build "tests/$n/$n.csproj" -c Release --artifacts-path "$TMPDIR/out" -p:UseHexalithProjectReferences=false
  tests="$TMPDIR/out/bin/$n/release/$n.dll"
  dotnet "$tests" -class "$n.PlatformStagingRealmTests" -class "$n.StagingRealmManagementTests" \
    -class "$n.PlatformLocalRealmTests" -class "$n.PlatformProjectsNativeRealmTests" \
    -class "$n.PlatformOperatorRealmTests" -class "$n.PlatformRealmTransportTests"
  live="$n.PlatformLocalRealmLiveTests"
  dotnet "$tests" -method "$live.LiveClosedStagingHandoff2674Async"
  dotnet "$tests" -method "$live.LiveRequesterAudience2674Async" \
    -method "$live.LiveRealmEnforcesMcpCliGrantsAndExchangeBoundaries"
  dotnet "$tests" -method "$live.LiveClosedStagingHandoffAsync" \
    -method "$live.LiveStagingRegistrationUsesOnlyTheDisposableRealmAsync" \
    -method "$live.LiveFoldersProbePkceTokenPassesOnlyItsGatewayAdmissionAsync"
'
```

[Story 4.19](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-419-staging-realm)
remains open for shared-server authorization and isolation evidence, the
EventStore admission predicate and the
[isolated measurement and ratified export bound](../../infrastructure/identity-event-exporter/preflight/README.md).
