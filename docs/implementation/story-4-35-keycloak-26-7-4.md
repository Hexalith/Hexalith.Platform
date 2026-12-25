# Administrator decision packet · Story 4.35 · 25 December 2026

**NO-GO for shared creation.** The Administrator approved the name and creation.
The exact image supports the staging-only handoff. A literal requirement for
zero changes in master cannot hold for fresh creation on this build. The
automatic changes include effective management rights. They need explicit
coverage in the shared change decision. This packet conveys no authority.

**Next action now** — The Administrator should supply the existing, dated
[4.34 inventory](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator)
privately. A console showing `master` and `tache` does not prove complete
visibility of disabled realms. If records fall short, authorize only a
time-bounded private read by the named human, covering complete unfiltered
inventory and one authenticated exact-name lookup. Require validated TLS,
phishing-resistant MFA and a protected receipt destination first. Do not
expand that read to inspect master. Obtain other evidence from existing owner
records or a separately scoped decision.

## Exact build and method

The [historical pin](../../infrastructure/identity-event-source/README.md)
matches the SHA-256 of the raw [official image](https://www.keycloak.org/server/containers)
index for `quay.io/keycloak/keycloak:26.7.4`. Docker pulled by digest.
The image label and network-isolated `kc.sh --version` both reported 26.7.4
with JVM 21.0.12.1. These checks establish content identity against the pin.
They do not attest a publisher signature or the running shared replicas.

| Object | SHA-256 |
| --- | --- |
| Keycloak OCI index | `82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` |
| Linux amd64 manifest | `3d911baa186f352563854039b95f21a7e2c01c76b527fdc64f24a0885b927bdf` |
| keycloak-services 26.7.4 JAR | `034a26cd489ed7977d4842dffb9de9fadba9525b72b3e912476df0034b2658f0` |
| keycloak-server-spi-private 26.7.4 JAR | `71176eea2938b45bd737fa864de4cc5b56a7228eb0359654c2c418624805b609` |
| PostgreSQL image, one disposable instance reporting 150015 | `86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a` |
| Existing Platform requester-audience JAR, built for 26.6.4 | `85d82d9e26a0bb5ac785e896153ff964c249ebb4e9944556a806419ff849172d` |

### Changes caused by the server

The [Keycloak administration guide](https://www.keycloak.org/docs/latest/server_admin/index.html#_master_realm_access_control)
describes the model. The determinations below use `javap -p -c -v` on
the actual JARs under `/opt/keycloak/lib/lib/main` in the pinned image.
In the Admin REST path, `RealmsAdminResource.importRealm` calls
`DefaultExportImportManager.importRealm`. The representation event reaches
`RealmManagerProviderFactory` and `RealmManager.importRealm`. The normal
`createRealm` path also calls management setup.

| Classification | Exact effect on a fresh non-master realm |
| --- | --- |
| Required management link | `KeycloakModelUtils.getMasterRealmAdminManagementClientId` appends `-realm`. `RealmManager.setupMasterAdminManagement` looks up `hexalith-staging-realm` in the configured administration realm, here master. A matching client is reused and linked. Refuse any such residue, even with no visible realm. Reuse does not establish safe ownership or complete roles. |
| Automatic creation | If absent, `createMasterAdminManagement` obtains the existing master `admin` role, sets its description to `${role_admin}`, creates a bearer-only management client named `hexalith-staging Realm`, and links the staging realm to it. Check the current description first. A custom value would change. This path does not create a new master user, `admin` or `create-realm` role. |
| Automatic rights | Keycloak creates the 20 client roles below with descriptions, adds each to the master `admin` composite and sets the query composites. `ImpersonationConstants.setupMasterRealmRole` separately adds `impersonation` to that client and composite. The staging-local `realm-management` client and its `realm-admin` composite are distinct. Neither composite is assigned to the staging manager. |
| Conditional direct grant | After import, `RealmsAdminResource.grantPermissionsToRealmCreator` returns immediately for effective `admin`. Otherwise it directly grants the creator **all 20** `AdminRoles.ALL_REALM_ROLES` on the master-side client. The separate `impersonation` role is outside that array. This automatic extra user mapping is avoidable and prohibited here. |
| Audit | The REST path signals a successful REALM CREATE event in the authenticating realm and returns 201. Recording, representation detail, listeners, retention and export depend on installed policies. Startup import cannot prove that receipt. |

The 20 roles comprise `create-client`, `view-*` and `manage-*` for each of
`realm`, `users`, `clients`, `events`, `identity-providers`, `authorization`,
`organizations`, plus `query-users`, `query-clients`, `query-realms`,
`query-groups` and `query-organizations`. The four additional composite edges
are `view-clients → query-clients`, `view-users → query-users`,
`view-users → query-groups` and `view-organizations → query-organizations`.

Every effective master admin, including indirect holders, gains management
of the new realm through this composite. No reciprocal authority flows from
the staging manager to master or another realm. Disabled state, omitting
clients and disabling application registration cannot suppress the setup.
`postponeMasterClientSetup` concerns importing the administration realm itself
and still runs setup later. The administration realm name is server
configuration. No supported per-realm switch in this path opts out.
Never pre-create, edit or remove master objects to work around these effects.

## What the disposable rehearsal proves

[Run the tests](../contracts/staging-realm.md#disposable-verification) with
the images above. Neither test uses a master principal. The cluster
uses generated credentials, loopback TLS and an ephemeral PostgreSQL
database. Keycloak runs in production mode with the existing
requester-audience JAR on both nodes.
Only the first imports fixtures. The second joins the two-member cache
view and serves a different private port for the same issuer.

| Evidence | Observed boundary |
| --- | --- |
| [Cluster fixture](../../tests/Hexalith.Platform.Composition.Tests/PlatformStagingClusterLiveTests.cs) | Read-only database metadata for the empty disabled control and the enabled handoff showed the master link, bearer-only client without service account, 21 roles and 21 admin composite edges each. No master API was called. |
| [Handoff](../../tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs) | A disabled realm refused its own manager with 403. The enabled seed authenticated the single scoped manager. Both nodes agreed on identity and protected settings. Five built-ins and all five applications refused login. Registration was off, the registration request failed, both admission groups were empty without mappings, and no humans or brokers were present. |
| Incremental application | Synthetic verified release and permits. A stale epoch failed before dispatch. One approved step at a time applied settings, policy, groups, scopes, disabled clients, roles and mappings. A dropped client creation acknowledgement required readback and a new writer. Five creates total. The legacy registrar still refuses this seed. |
| REST enrollment control | In a separate enabled, disposable realm a realm-local custodian posted the actual ManagerClient and both mapping arrays. Each direct and effective client-role set contained only `manage-clients`, `manage-realm`, `manage-users` and `view-identity-providers`. The user also had its realm default role with `offline_access` and `uma_authorization`. Neither reached the manager token. The control manager received 403 reading the other staging realm. The built-in rights allowed the custodian to create clients, grant roles and regenerate secrets. Independent restrictions on those rights remain mandatory. |
| Retirement control | Unfiltered inspection refused the extra custodian. Only for a test comparison, `EnrollmentView` excluded its client and service-account rows. The production reader matched the remaining settings before and after rotation on that reduced inventory. Both nodes rejected a disabled synthetic service with the credential read back by its disposable custodian. Both rejected the replaced manager secret and accepted the replacement. A previously issued token still read the realm after rotation, then failed with 401 after expiry. Only this control used a 20-second token lifetime. No hosted lifetime, issuer fencing or request drain follows from this test. |
| [Exchange control](../../tests/Hexalith.Platform.Composition.Tests/PlatformLocalRealmLiveTests.cs) | A separate single-node 26.7.4 development realm over loopback HTTP, with fixture service values and an additional workload-binding JAR, exercised permitted exchange and rejected missing requester audience including self-exchange, unauthorized target, extra scope and refresh exchange. The provider uses an internal Keycloak SPI. Requalify on changes. No application was enabled on the closed handoff. |

**Human-only gap.** The API is compatible at the inspected boundaries.
`RealmsAdminResource.getRealmAdmin` permits an administration-realm caller
to resolve the target without requiring target login. Realm management
permissions still apply. `RealmAdminResource.updateRealm` requires
`manage-realm` and calls the update path that sets a supplied enabled flag.
The actual human master session, POST and resulting grants, administrative
access while disabled, precise disabled-to-enabled transition and human
custody transport were not exercised. Require a separately authorized human
rehearsal on a version-matched disposable installation before shared use.
A startup import does not exercise the creator branch.

The fixture does not establish hosted isolation, PostgreSQL failover,
production comparison, route enforcement, recovery, issuer revocation,
independent event export, the 4.9 bound, EventStore admission or exact-source
CI qualification. The peer logged a JGroups TCP graceful-close error during
join before reporting a two-member view. The observed readbacks converged.
No availability or network resilience claim follows. Keep 4.14, 4.38, 4.19
and Tenants Backlog 8 gates separate.

## Decisions and prerequisites

1. **Identity and Keycloak owners** must bind the installation, both ready
   replica digests, database topology, private origin, trust and proposed
   issuer to current authenticated evidence. Confirm ownership, DNS, paths,
   public admin/master closure, current features and per-node loaded provider
   hashes. Verify `any-client`, `downscope-assertion-grant-enforcer` and
   `platform-require-requester-audience`. Image identity alone cannot do this.
   Missing providers, restart, route or database changes require separate
   shared authorization. No additional installation is authorized.
2. **Administrator and observer** must attest absence of residual client or
   grants, expected admin description, and all effective master admin holders,
   including groups, service accounts and inherited paths. No automation,
   fixture, executor or application may hold master or cross-realm authority.
   The existing named human needs effective `create-realm` in master
   (`MgmtPermissions.canCreateRealm`) **and** effective `admin` in the actual
   request. `AdminAuth.hasRealmRole` checks user role and requesting client
   scope for a client-backed session. A console label or `create-realm` alone
   is insufficient. Verify existing rights to see disabled realms, inspect and
   administer this target, map roles and perform approved custody actions.
   Confirm the session can see the newly generated rights before enrollment.
   Never add privileges, broaden client scope or issue a replacement login
   under this packet.
3. **Change owner** must explicitly cover the exact automatic master delta
   under the [AD-6 and release-tier controls](../../_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers).
   Treat the cross-realm change as shared. Require the named procedure,
   both environment locks, current complete signed recovery point and verified
   isolated restore, preservation evidence, audit availability, UTC window,
   current holder, epoch and effective fence before each write. Historical
   recovery proofs and the old read window have expired. Apply all applicable
   shared verification and failure controls. From G1 rehearse first in the
   monthly drill environment on prepared capacity. Repeat the NFR-3 negative
   tests and each environment’s working-release smokes on its own executor.
   No urgent-track exemption applies to this planned work. If the locks
   cannot be acquired, hold. The [4.7 store](../contracts/attempt-store-v1.md#transitions)
   needs a real retained release. A staging permit alone cannot cover master.
4. **Administrator and Identity** must approve exact bytes and observed
   deltas, isolated delivery and retirement, a non-bypassable management-only
   boundary on every path including internal callers and both replicas, and
   independent audit, review and containment owners. Deny the manager arbitrary
   calls, self-modification, secret endpoints, human creation, membership
   writes, initial access tokens, dynamic client registration or broker paths.
   If hosted enrollment, require 4.36 first. No standalone reservation
   without independent authority and serialization.

### Which attempts can cover the change?

- **Standalone shared reservation, only if classified and approved that way.**
  Require one signed infrastructure attempt per environment, each on its own
  executor, with the named workflow’s infrastructure maximum at entry and
  ten minutes from each working-release re-verification start for readiness.
  Hold both locks through change and verification. Only the human performs
  creation. The staging identity has no authority over the production lock.
  Complete both records and verify the handoff before a separate 4.38
  staging-only `realm-contract` attempt. That later attempt needs 4.12, 4.36,
  qualified 4.20 controls, a new staging epoch and its own ten-minute
  deadline from first mutation.
- **Combined change, HOLD.** If the human seed or manager enrollment itself
  also constitutes a realm-contract change, require all release prerequisites
  and stop for architecture-owner and Platform/Builds resolution.
  [AcquireAsync](../../src/Hexalith.Platform.AttemptStore/AttemptStore.Attempts.cs)
  refuses a second holder. [RecordTransitionValidator](../../references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/ReleaseRecords/RecordTransitionValidator.cs)
  preserves attempt kind. [ApplyNextAsync](../../src/Hexalith.Platform.Composition/StagingRealmManagement.cs)
  accepts only a staging `realm-contract` holder. Do not relabel an attempt,
  overlap staging holders, surrender a lock mid-change, reset a clock or
  treat one staging permit as both infrastructure records. No combined path
  is qualified.

**Architecture disposition.** AD-6 already allows a human Administrator and
requires separate application realms on the existing server. A new AD is
unnecessary to accept these generated effects under the existing shared
controls, with no new direct or automated authority. Explicit Administrator
classification and owner sign-off are still missing. A binding ban on any
master delta, a disputed change tier or a request to bypass either lock needs
architecture-owner resolution before proceeding. No exception is implied.

## Human action envelope after every gate passes

Use the [exact private procedure](../contracts/staging-realm-bootstrap.md#human-administrator-only)
with an independent observer. The following candidate SHA-256 values cover
UTF-8 `GetRawText()` without a BOM or newline for the proposed issuer
`https://auth-staging.hexalith.com/realms/hexalith-staging`. Re-render from
the approved assembly and compare before signing.

| Human action | Required observation |
| --- | --- |
| Fresh authenticated full inventory and exact lookup | Require confirmed absence. An owned seed gets readback only. Refuse any discrepancy, unknown ownership, incomplete view or residual master client. |
| Once only, POST /admin/realms with ClosedSeed | `2ad6ecf28a9e1cc8d6b422e56aa18fd48a38863dfad10eb6bba4913cf8e95c25`. Require 201, record server UUID, confirm disabled and application-empty. Compare the entire master delta, other realms and production policy before proceeding. |
| While disabled, POST /clients with ManagerClient | `cc863acbd54205e2e29c6cb3a2f1118cd277b72ddf7218b8d231f6f767dac471`. Require 201 and exact manager, service account and management container IDs. Take its generated credential into protected custody only. |
| Map the four reviewed roles once to each side | Re-read the exact container-bound roles, approve the resolved array by digest and require 204 on each client scope and service-account mapping POST. Compare direct and effective roles. |
| After independently proving closure, PUT only `{"enabled":true}` | Require 204. Keep all applications absent. The manager authenticates privately and reads the same UUID and empty handoff. Bind the readback digest and denials to the signed receipt. |
| Close delivery and retire | Human custodian regenerates only the manager credential, expects 200 and verifies both replicas, no overlap or reissue. Invalidate or outwait every issued token and drain in-flight requests before any successor. Reconcile protected settings. Stop here. |

All actions after creation target that same verified staging UUID. No edits to
master or `tache`, additional grants, providers, Microsoft, Google, Zot,
publisher, activation, real users, release application or deployment.
Require the independent witness to compare both replicas, issuer and UUIDs,
built-ins, admission, registration, effective grants, custody, other realm
digests and production policy with the approved before-state. Keep only
sanitized references, dates, status and digests in the receipt.

**Stop and contain** on a redirect, conflict, failed denial, unexpected delta,
timeout, stale epoch, lost response or mismatched UUID. Freeze writes,
preserve audit and fence, prevent reissue, retire, drain and reread. If
isolation is uncertain, only the human under fresh emergency authority may
disable the verified staging realm. Use private human readback while disabled.
No replay, deletion, rename, reimport or database rollback. Escalate drift for
separately approved forward correction. Shared verification failure triggers
the promotion stop and degraded-production procedure.
