---
title: "Closed staging realm bootstrap and release handoff"
ticket: 35
status: in-progress
interactive: false
review: high
baseline_revision: "97d8f6adec6d789b3dc56a8bdc3404d0854538fa"
---

# Story 4.35 · Offline implementation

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

## Verification & AC Proof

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

## Reproduction and limits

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

## Review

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

## Next decision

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
