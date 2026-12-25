---
title: "Closed staging realm bootstrap and release handoff"
ticket: 35
status: built
interactive: false
review: high
baseline_revision: "97d8f6adec6d789b3dc56a8bdc3404d0854538fa"
followup_baseline_revision: "8243b370d1d5cc6a960d2d4183e91b1f4374b823"
---

# Story 4.35 · Offline implementation

## Keycloak 26.7.4 follow-up · 25 December 2026

**Implementation signed off · 25 December 2026.** The requester accepted
the Keycloak 26.7.4 follow-up and its 201 passing local tests. The reviewed
result has SHA-256 `6b5860036abc508ea7a7ed5585b26cc8435ff109c7ed42cfefbc9159d6004323`.
This sign-off covers the disposable qualification only. The human bootstrap,
shared change authorization and private 4.35 receipt remain outstanding.

**NO-GO for shared creation.** The [Administrator decision packet](../../../../../docs/implementation/story-4-35-keycloak-26-7-4.md)
records the exact image, inspected methods, automatic and prohibited changes,
procedure, verification and containment. No shared access or automated master
administration occurred. The existing manager can apply a first release
forward on this build. The human trust handoff and independent hosting
controls remain open. No 4.38 or 4.19 acceptance follows.

The official OCI index matched the recorded pin
`sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c`.
A fresh disabled seed creates a master management client and extends the
effective rights of existing master admins. The named human must already
have effective `create-realm` and `admin` in the requesting client to avoid
20 additional direct grants. A zero-delta requirement cannot be satisfied.
Obtain the current 4.34 authenticated inventory before any change decision.
AD-6 permits a human-only shared procedure with both locks. If a standalone
shared reservation lacks authority or the change also needs a simultaneous
staging realm-contract holder, stop for architecture-owner resolution.
The current store cannot represent two concurrent staging holders.

## Administrator validation · 25 December 2026

The Administrator confirmed the [4.34 inventory disposition](story-inventory-the-existing-keycloak-server-for-staging-result.md#administrator-validation--25-december-2026),
including visibility of disabled realms and absence of `hexalith-staging`.
The Administrator accepts Keycloak’s automatic creation of
`hexalith-staging-realm` in master and the corresponding extension of the
existing `admin` composite, including `impersonation`. Direct creator grants,
manual master edits and automated cross-realm authority remain outside scope.

The Administrator confirmed readiness of backup, restoration, locks and
isolation. Attach the current private records to the named change before
relying on them. The 25 December validation records acceptance of those
three points. It grants no live access and establishes no active lock,
execution window, hosted acceptance or human bootstrap receipt.
The [decision packet](../../../../../docs/implementation/story-4-35-keycloak-26-7-4.md)
still governs the human rehearsal, classification and execution gates.

## Verification & AC Proof

Paths use the same source and test roots as the original result. The linked
worktree at `d533a566` carries unchanged 4.35 code from `8243b370`.
Use the [disposable commands](../../../../../docs/contracts/staging-realm.md#disposable-verification)
to run all six classes and six live methods.

**Final run — 201 passed, zero failures, errors or skips.** The Release
build used SDK 11.0.100, published Builds 6.23.2, local packages,
`UseHexalithProjectReferences=false` and `NuGetAudit=false`. The final
incremental build reported four existing CS0618 warnings and no errors.
All 195 focused cases passed. Six live cases passed in three processes.
The two-node `LiveClosedStagingHandoff2674Async` took 179.349 s.
`LiveRequesterAudience2674Async` and the original exchange case took
121.902 s together. The original closed handoff, registration and Folders
PKCE cases took 196.569 s together. All fixtures used disposable data.

New tests reproduced six missed built-in client restrictions plus unexpected
token scope and refresh material before correction. The reader now rejects
flow, service-account and full-scope drift on the five disabled clients and
full scope on the management container. Authentication rejects a refresh
token or advertised scope in either the response or signed access token.
The approved role set, issuer, UUID, lock and fencing checks remain in force.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R15 — Creation path | StagingRealmManagement.cs:35,51 | LiveClosedStagingHandoff2674Async | Exact seed imported disabled. Separate enabled control accepted REST manager and role mapping requests. Human master POST and Identity owner approval for shared use NOT VERIFIED |
| R3 — Decision | story-4-35-keycloak-26-7-4.md:37 | Image manifest hash, version and javap on packaged classes | 20 management roles plus impersonation. Read-only disposable metadata matched both enabled and disabled fixtures. Shared change and recovery authority NOT VERIFIED |
| R3 — Serialization | StagingRealmManagement.cs:146 | RechecksApprovalAndFencingAtDispatch and clustered handoff | Stale epoch refused. No state advance. Hosted fence and both locks NOT VERIFIED |
| R15 — Bootstrap | PlatformStagingClusterLiveTests.cs:39,79 | LiveClosedStagingHandoff2674Async | Disabled manager received 403. Human administration while disabled and actual enable transition NOT VERIFIED |
| R15 — Closed state | StagingRealmManagement.Readback.cs:142 | RefusesChangedSeedBeforeMutation and clustered handoff | Five built-ins and five applications denied login. Registration off, admission empty. Valid disabled service credential refused on both replicas in separate control |
| R3 — Management | StagingRealmManagement.cs:113 and PlatformStagingClusterLiveTests.cs:159 | RefusesForeignManagementTokenBeforeAdminRead and REST control | Exactly four management roles. Realm defaults inherited outside token. Cross-realm read 403. Independent operation restrictions NOT VERIFIED |
| R3 — Collision | PlatformStagingRealmLiveTests.cs:154 | ReconcileBeforeContinuingAfterAmbiguousOrRefusedWrite and clustered handoff | Failed writer refused a fresh proposal. Peer reconciled lost POST. New writer issued only remaining steps |
| R15 — Receipt | PlatformStagingClusterLiveTests.cs:182 | LiveClosedStagingHandoff2674Async | Both nodes matched protected state. Rotation preserved reduced control digest. Old secret failed. Old bearer worked until expiry. Hosted custody, drain and other-realm digests NOT VERIFIED |
| C1 | PlatformLocalRealmLiveTests.cs:264 | LiveRequesterAudience2674Async | Existing declaration and provider passed positive and negative exchange cases in separate HTTP fixture |
| C2 | PlatformStagingClusterLiveTests.cs:15 | Clustered handoff | Two disposable TLS nodes, one PostgreSQL 15.15, synthetic approvals. No failover, hosted or exact-source CI claim |
| C3 | PlatformStagingClusterLiveTests.cs:126 | REST control and manager inspection | Extra custodian refused. Test-only reduced inventory used solely for comparison. No master principal or real identities |
| R15 — Authorized absent name | staging-realm-bootstrap.md:72 | Procedure and image inspection | Exact human-only procedure remains NOT VERIFIED |
| R3 — Known existing seed | StagingRealmManagement.Readback.cs:60 | RefusesChangedSeedBeforeMutation | Foreign identity and drift refused. Shared receipt NOT VERIFIED |
| R3 — Changed scope, stale lock or ambiguous response | PlatformStagingRealmLiveTests.cs:134,161 | Clustered handoff and stopped-writer regressions | Changed callback, stale permit and retry refused |

## Review

Four independent high reviews covered control flow, dependencies, tests
and contract compliance with fresh session-model reviewers. Corrections
covered the stored service credential, rotation timing, network cleanup,
REST-created manager comparison, peer reconciliation, stopped writers,
declaration reuse, evidence limits and incompatible attempt kinds.
A fifth fresh session-model reviewer found no further issues in the final
gap sweep. No findings were rejected. The requester signed off the local checkpoint.
The separately authorized human rehearsal and
infrastructure controls in the packet remain mandatory. A transient JGroups
graceful-close error occurred during peer join in rehearsal. Both members
converged. Resilience and failover remain NOT VERIFIED.

## Original 26.6.4 implementation record

The original findings and counts below apply to the earlier checkpoint.
The 26.7.4 decision packet supersedes its next steps.

**NO-GO for shared creation.** Administrator approval of the name and creation
is recorded in the request. No shared operation was attempted. This checkpoint
covers implementation, local verification and review only. The refined
[story](story-create-a-closed-staging-realm-on-shared-keycloak.md) assigns
the human action here and the hosted job to [4.38](story-register-release-clients-and-prove-staging-realm-isolation.md).
No additional ticket was required. Identity owner review, the Administrator
change packet and the human receipt are outstanding.

Use the [Administrator procedure, verification and rollback](../../../../../docs/contracts/staging-realm-bootstrap.md).
A disabled realm cannot issue its own manager token on the tested build.
A human first establishes an application-empty disabled seed with v1's minimal
subject scope, closes the built-ins, enrolls the manager, then enables only
the realm under independently enforced closure. The manager applies the
frozen plan one operation at a time. Every application stays disabled.

Ruling: Accept only the reviewed seed and an exact prefix of one first release
- the console defaults can add scopes and mappers - a different seed or later
release requires separate forward review.

### Verification & AC Proof · 26.6.4

Paths below refer to `src/Hexalith.Platform.Composition`,
`tests/Hexalith.Platform.Composition.Tests` and `docs/contracts`.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R15 — Creation path | StagingRealmManagement.cs:35,139 | LiveClosedStagingHandoffAsync | Scoped manager read an application-empty seed, applied settings, policy, groups, scopes, five disabled clients and role mappings without import or replacement. Owner sign-off NOT VERIFIED |
| R3 — Decision | staging-realm-bootstrap.md:9 | Review 4.34 and supplied creation evidence | No shared requests. Recovery, window, audit and hosted enforcement NOT VERIFIED |
| R3 — Serialization | StagingRealmManagement.cs:144 | RechecksApprovalAndFencingAtDispatch | Wrong release, host, holder, kind, definitions, epoch, timing, fence, digest and scope stopped before dispatch. Real authority-side fencing NOT VERIFIED |
| R15 — Bootstrap | StagingRealmManagement.cs:35,51 | SeedIsDisabledAndHasNoApplicationOrAdministrator | Disabled, TLS all, registration off. Human interactive creation and separate enrollment NOT VERIFIED |
| R15 — Closed state | StagingRealmManagement.Readback.cs:60,107,144 | LiveClosedStagingHandoffAsync | Disabled control refused manager with 403. Enabled seed admitted only manager. Login returned client-disabled errors. Inspected disabled service clients, registration off, empty groups and zero human users |
| R3 — Management | StagingRealmManagement.cs:95 | RefusesForeignManagementTokenBeforeAdminRead, RefusesChangedSeedBeforeMutation | Verified issuer, subject, authorized party, role and scope boundaries. Actual containment of coarse rights NOT VERIFIED |
| R3 — Collision | StagingRealmManagement.Readback.cs:50 | ReconcileBeforeContinuingAfterAmbiguousOrRefusedWrite, LiveClosedStagingHandoffAsync | Redirect, conflict and lost PUT stopped. Lost POST acknowledgement required readback and fresh session. Five client creates total |
| R15 — Receipt | StagingRealmManagement.Readback.cs:20 | ServerOrderingAndManagerRotationPreserveTheSettingsReceipt | Readback binds UUIDs and protected configuration. Rotation metadata and order do not affect it. Hosted before/after comparison NOT VERIFIED |
| C1 | PlatformStagingRealm.cs:33 | StagingBootstrapBindsTheReleaseAndKeepsDevelopmentOut | Existing renderer and verified Builds publication. No EventStore or Tenants domain logic |
| C2 | PlatformStagingRealmLiveTests.cs:22 | Inspect fixture inputs and run the rehearsal | Synthetic publication and attempt, loopback TLS, owned Keycloak 26.6.4 only |
| C3 | StagingRealmManagement.cs:80 | RefusesWrongOriginBeforeAuthentication, RefusesNonStagingOrNormalizedSeed | Noncanonical targets refused. No master automation or shared credentials |
| R15 — Authorized absent name | staging-realm-bootstrap.md:72 | Human procedure review | Manual one-time creation only. Hosted absence and first write NOT VERIFIED |
| R3 — Known existing seed | StagingRealmManagement.cs:139 | RefusesChangedSeedBeforeMutation, OldRegistrationStillRefusesBothDisabledCasesAndTheClosedHandoff | Read-only inspection rejects foreign state. Original receipt required |
| R3 — Changed scope, stale lock or ambiguous response | StagingRealmManagement.cs:144 | AcknowledgementCannotSkipAheadOfTheApprovedStep, LiveClosedStagingHandoffAsync | Exact progress required. Changed callback, membership, grants, gaps and re-enabled client refused |

### Reproduction and limits

- Reproduced on the baseline with the supplied check script selecting HEAD
  and the current manifest's Builds CLI 6.23.2. Four source/symbol checks,
  one enabled workload, four registrations, both disabled cases refused,
  zero server requests.
- Used `run-with-temp`, SDK 11.0.100, Release packages, cached-only restore,
  `UseHexalithProjectReferences=false` and `NuGetAudit=false`. Build returned
  zero errors and eleven existing CS0618 warnings. The
  [verification commands](../../../../../docs/contracts/staging-realm.md#disposable-verification)
  cover the staging cases. Also selected `PlatformLocalRealmTests`,
  `PlatformProjectsNativeRealmTests`, `PlatformOperatorRealmTests` and
  `PlatformRealmTransportTests`. All 183 tests passed without skips.
- Four disposable tests passed with no skips in 211.878 seconds. Ran
  `LiveClosedStagingHandoffAsync`,
  `LiveStagingRegistrationUsesOnlyTheDisposableRealmAsync`,
  `LiveRealmEnforcesMcpCliGrantsAndExchangeBoundaries` and
  `LiveFoldersProbePkceTokenPassesOnlyItsGatewayAdmissionAsync`.
- Disposable HTTPS fixture used the cached image at `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4`.
  It models the human handoff through startup fixtures and a synthetic
  per-operation permit. The service rejection used an invalid credential
  plus independent disabled-client readback. A valid application credential
  denial, both shared replicas, PostgreSQL, exact-source CI and hosted
  acceptance remain NOT VERIFIED.

### Review · 26.6.4

High review used four independent session-model reviewers for control flow,
cross-file interactions, test gaps and contract compliance. Confirmed and
corrected timing, exact one-step progress, identity continuity, hostname
binding, manager scope, group grants, deterministic digests and rotation,
and clarified custody. Keycloak can populate secret fields on client list
reads. The trusted reader drops those fields before hashing. The fixture
checks actual client-disabled responses with PKCE and exercises lost POST
reconciliation. A fifth independent reviewer checked the final changes.
The sweep identified the automatic administration-realm effects and the
start of the clock for a combined attempt. Both are now explicit in the
procedure. No rejected findings.

### Original next decision · historical

First verify [automatic master administration changes](../../../../../docs/contracts/staging-realm-bootstrap.md#server-generated-changes-in-master)
on the exact target build. Local `javap` inspection of Keycloak 26.6.4
confirmed that `RealmManager.setupMasterAdminManagement` can reuse or create
`hexalith-staging-realm` in master and extend the admin composite.
`RealmsAdminResource.grantPermissionsToRealmCreator` can also give direct
grants to a non-admin creator. Any such unapproved effect is a hard stop.
No shared master action was performed or authorized here.

Complete [4.34](story-inventory-the-existing-keycloak-server-for-staging-result.md)
with current authenticated visibility including disabled realms, the exact
issuer and private TLS path with phishing-resistant MFA, per-replica providers
and the owner-reviewed management boundary. Demonstrate the separate human
steps and denial evidence on a version-matched disposable target. Confirm
current recovery, change classification, lock, fence, audit, UTC window,
custody and containment before creation. If no independent reservation is
authorized, wait for the signed attempt. Hosted enrollment needs 4.36.
Release application needs 4.12, a verified job on the 4.20 executor and the
4.38 decision. 4.19 still requires admission and measured export against
the 4.9 bound. [Tenants Backlog 8](../staging-sequence.md#tenants-backlog-8-zot-identity)
remains held for separate identity and registry owner evidence. No Zot or
external provider registration, publisher access or deployment.
