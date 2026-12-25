# Closed staging realm on shared Keycloak

**HOLD for shared execution.** This is the operator procedure for a reviewed change.
It supplies no authority. The [staging sequence](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-419-staging-realm)
separates the 4.35 handoff, 4.38 signed application and 4.19 qualification.
The [enabled import and registrar](staging-realm.md#initial-generation-and-registration)
are for a different starting state. Never run either against a reservation.

For the separately authorized human rehearsal, use the
[disposable 4.35 lab and operator guide](../../eng/staging-realm-rehearsal/README.md)
and [blank witness record](../../eng/staging-realm-rehearsal/fiche.md).
The lab uses its own loopback issuer. Its request bodies, credentials and
receipts apply only to that exercise.

## Before the first write

1. Reconcile 4.34 for the exact installation, both replicas and database.
   Attest private HTTPS origin and trust, Administrator phishing-resistant MFA,
   public admin and master closure, provider versions and hashes, exchange
   features, audit destination and retention. Verify the requester-audience
   executor, downscope executor and `any-client` against the loaded build.
   An absent provider, routing change, restart or server change needs its own
   shared procedure, complete recovery point and both environment locks.
2. Identity and a second reviewer must map the private origin and the proposed
   public issuer `https://auth-staging.hexalith.com/realms/hexalith-staging`
   to the same installation. Check exclusive ownership, DNS, TLS and hostname
   behavior. Use only the private path to administer and obtain the manager
   token. No redirects, retries, public discovery as proof of absence, or new routes.
3. Attach the current signed recovery and restore proof, original change
   approval, named human, observer, custodian, containment owner, UTC window
   and expiry, authorized exact bytes and action list, protected audit
   reference and before-state digests for every other realm and production
   access policy. Confirm the change classification. A hosted enrollment
   needs 4.36 first. For the 26.7.4 generated master changes require
   [separate shared records and clocks](../implementation/story-4-35-keycloak-26-7-4.md#which-attempts-can-cover-the-change)
   under both locks. Complete and verify any authorized standalone shared
   reservation before a later staging-only 4.38 attempt. If reservation is
   itself a realm-contract change, require the release and job gates below
   and hold for architecture-owner resolution of the incompatible attempt
   kinds. Do not combine them under one staging permit. The 4.7 store
   cannot acquire without a retained release. Never invent environment
   bindings or substitute another lock.
4. Require the current holder, epoch, effective operation scope, recovery,
   audit availability, time remaining and active fence **before every write**,
   including each human change. A second actor must not be able to race the
   read and write. On takeover enforce the epoch at the authority or revoke
   the old credential, prevent reissue, invalidate or outwait outstanding
   tokens, drain the maximum in-flight duration and reread actual state.
   A shared secret retained by the old job cannot fence it.
5. Before enabling the realm require an existing enforced management-only
   boundary on every path including internal traffic. Deny anonymous and
   application client registration, initial access tokens, social login,
   federation, user creation and admission. Restrict manager authentication
   and administration to the approved executor, paths and exact operations.
   Confirm no alternate access through a replica. A missing ingress route
   alone proves none of this. Stop if the controls cannot be demonstrated.

### Server-generated changes in master

**NO-GO under a zero-change restriction.** The
[26.7.4 Administrator packet](../implementation/story-4-35-keycloak-26-7-4.md)
records the image, generated objects, exact role set and human decision.
A fresh creation, including a disabled seed, creates and links the bearer-only
`hexalith-staging-realm` client in master. Keycloak sets the master `admin`
description and adds 20 management roles plus `impersonation` to that
composite. Every effective master admin inherits authority over staging.
A residual client can be reused. Stop if it exists.

Require existing, independently verified `create-realm` and effective
`admin` for the named human in the requesting client. Otherwise Keycloak
can assign 20 roles directly to a non-admin creator. That grant is outside
scope. Confirm the pre-existing holders, role description, administration
client scope and expected delta before any creation. Require explicit
Administrator acceptance of the generated change under the shared procedure
and both locks, in addition to the applicable staging controls. No manual or
automated master edits. Never modify `tache`. Any additional effect stops work.

## Human Administrator only

Use the approved interactive private Keycloak Admin REST client. No script
receives a human token. The following C# expressions only render value-free
request bodies from the reviewed Platform assembly. Compare the rendered bytes
and digests with the approved packet before use.

```csharp
var issuer = new Uri("https://auth-staging.hexalith.com/realms/hexalith-staging");
var seed = StagingRealmManagement.ClosedSeed(issuer).GetRawText();
var manager = StagingRealmManagement.ManagerClient.GetRawText();
var roles = StagingRealmManagement.Roles;
```

1. On the private origin enumerate all realms with visibility of disabled
   realms and perform the authenticated exact-name lookup
   `GET /admin/realms/hexalith-staging`. Require confirmed absence
   (complete list and authoritative not-found). A filtered view, 403,
   ambiguous 404 or conflict stops the operation. For a known seed skip all
   creation and enrollment. Verify its original receipt and unchanged closed
   baseline. A partially completed human action requires separate recovery
   approval for only the missing steps.
2. On confirmed absence only, submit **once** `POST /admin/realms` with
   `seed`. Require 201. Reread the realm and record the server-assigned
   UUID. All further relative endpoints below use
   `/admin/realms/hexalith-staging`. Match this UUID before each action.
   Before enrollment the observer must compare the complete before-state
   with the actual change. Stop for any unexpected client, role, binding or
   change outside the approved scope, including a creator grant.
   This empty application realm starts disabled with registration off,
   TLS required for all requests, the exact frontend origin, and the minimal
   v1 subject scope. No users, groups, application clients, external
   identities or manager are supplied. Do not use the console's enabled default.
3. Check `GET /clients`, `/client-scopes`, `/default-default-client-scopes`,
   `/default-optional-client-scopes`, `/default-groups`, `/groups`,
   `/users/count`, `/identity-provider/instances` and storage components.
   Require disabled `account`, `account-console`, `admin-cli`, `broker` and
   `security-admin-console`. The built-in `realm-management` must be
   bearer-only with service accounts and full scope off. Check full scope,
   standard, implicit, direct and service account flows are off on the five
   disabled clients. No other clients. Require no
   default assignments except Keycloak's optional realm-level `offline_access`
   if present. No client here receives that scope. Check the exact
   `basic` subject mapper, no extra scopes, subjects, groups or providers.
   A stock console realm with extra default mappers is a different baseline.
   Never strip settings from it or import the seed over it.
4. While still disabled, verify manager absence and submit `POST /clients`
   once with `manager`. Require 201. Find its UUID using
   `GET /clients?clientId=platform-staging-manager` and the single enabled
   service account via `GET /users?username=service-account-platform-staging-manager&exact=true`.
   Record both UUIDs and the `realm-management` client UUID privately.
   Only the authorized human custodian may take the manager's generated
   secret via private `GET /clients/{manager UUID}/client-secret`, directly
   into approved custody while the realm is disabled. Issue it only to the
   current fenced job through a short-lived protected channel. Never put a
   secret into a template, audit record, shell, CI or application. Keep HTTP
   payload logging off. Stop if delivery, independent revocation or drain
   cannot be enforced.
5. Read `GET /clients/{realm-management UUID}/roles/{name}` for each of the
   four roles below. Verify non-composite client roles with that container
   ID. Check both **client-role** mapping sets below are empty, then submit
   that same array of role representations once to each endpoint with POST.
   Require 204 and read back each path and its `/composite` view. Require
   exactly those four roles in each set.
   - `/clients/{manager UUID}/scope-mappings/clients/{realm-management UUID}`
   - `/users/{service account UUID}/role-mappings/clients/{realm-management UUID}`

   Separately read `/users/{service account UUID}/role-mappings/realm` and
   its `/composite` view. Expect the realm-specific default role
   (`default-roles-hexalith-staging` on this target) and only the inherited
   `offline_access` and `uma_authorization`. Verify the container and
   default composite. No such scope or realm role may reach the token. No
   group, other client or admission grants. The independent observer must
   establish this exact direct and inherited baseline before accepting any
   receipt. For compatibility with earlier imports the automated reader
   limits the allowed defaults but accepts absent or partial defaults.
   Stop on any unexplained difference.
6. A disabled realm cannot issue even its own manager token in the disposable
   check. The human retains the existing private administrative session.
   After independently verifying closure and the fence, submit only
   `{"enabled":true}` via `PUT /admin/realms/hexalith-staging`. Require 204.
   The manager is now the sole token-capable client. All application clients
   remain absent or disabled. Verify again immediately. If this distinction
   cannot be enforced, leave the realm disabled and stop.
7. With the manager alone, call `ConnectAsync` and `InspectAsync(null, token)`
   below. Require the same UUIDs and an empty admission baseline. Compare the
   protected settings digest with independent readback. Record the receipt,
   close delivery and retire the job credential. Under a covered human
   custody action regenerate only that manager credential with
   `POST /clients/{manager UUID}/client-secret` directly into custody.
   Require 200, no usable old or overlapping secret, no old-job reissue,
   token invalidation or expiry and completed drain before a successor.
   Secret replacement alone left the previously issued bearer usable on
   26.7.4. Recheck the protected settings and record rotation separately.
   This ends 4.35. No release write follows from the handoff.

| Realm-management role | Required operations in this path |
| --- | --- |
| `manage-realm` | Read realm, update session and event settings and instance attributes, set the empty policy profile and policy collections |
| `manage-clients` | Read and create disabled clients, client roles, scopes and scope mappings |
| `manage-users` | Check subjects and memberships, create empty groups and bind workload service-account roles |
| `view-identity-providers` | Verify no broker exists |

Use no `realm-admin`, impersonation, application roles or cross-realm rights.
The coarse built-in write roles can do more than the operations in this table.
**The roles alone are insufficient isolation.** Require independent enforcement
of the reviewed request set, including denial of manager self-modification,
client-secret endpoints, membership writes, deletes and arbitrary realm updates.
Keycloak can include a `secret` field even in client inventory responses.
Keep raw responses inside the isolated management boundary. The reader
discards this field before comparisons and hashing. Do not retain raw bodies.
Prove the credential cannot be used outside it. Withhold enrollment if this
is unavailable. Record private evidence of issue, restricted delivery, lease,
rotation, revocation and drain. No management token goes to an application.

## Staging-only application under 4.38

Before issuing write authority require the 4.35 receipt, signed retained
4.12 publication, 4.36 EventStore evidence and independently qualified 4.20
executor controls. Bind the real declaration selection, schema, issuer, tenant,
callback, operations definitions, credentials by reference and registration
digest to the reviewed packet. Verify the dedicated Linux host, allowlisted
workflow, identity, enrollment and revocable per-job authority. No module or CI
code may run with it. Require a verified in-progress normal staging
`realm-contract` attempt, current committed holder and proven effective fence.
The signed hostnames must include the issuer host. At first dispatch commit
the signed mutation revision with first mutation time within the pre-mutation
window and rollout deadline exactly ten minutes later. Supply the reference
of that current revision. Never reuse an acquisition receipt for dispatch.
Preserve the working baseline and rollback set. This path handles a first
release only. It refuses to adopt other releases or overwrite earlier clients.

Use [StagingRealmManagement](../../src/Hexalith.Platform.Composition/StagingRealmManagement.cs)
with the private origin in canonical form `https://<approved-host>/`. Pass
the three server-assigned lowercase UUIDs from the original protected receipt.
The library uses the fixed private paths under
`/realms/hexalith-staging/protocol/openid-connect/` for `certs` and `token`,
verifies RS256, issuer, subject, authorized party, audience and role claims,
refuses refresh tokens and nonempty scope in the response or access token,
and targets only `/admin/realms/hexalith-staging`. TLS uses system trust.
Never derive the trusted target from discovery or from a redirect.

```csharp
var target = new StagingRealmTarget(issuer, privateOrigin, realmId, managerId, serviceAccountId);
using var session = await StagingRealmManagement.ConnectAsync(target, jobSecret, token);
// On an empty handoff only, before approving the first contract write
var baseline = await session.InspectAsync(null, token);
// On the initial or reconciled release-bound job
var plan = PlatformStagingRealm.Prepare(publication, declarations, issuer, tenant, callback);
var proposal = await session.InspectAsync(plan, token);
```

Compare the baseline settings digest with the protected receipt. It covers
UUIDs and observed rights, ignores caller-specific access hints, the manager
secret creation time and secret values, and sorts inventory sets and maps.
Compare custody and rotation evidence independently. On a partial
run omit the empty-baseline call and compare with the reconciled operation
ledger. Check all fields in the proposal, including target, settings and
registration digests, method, path and body digest. A null method ends
application. For **one independently approved** next operation use

```csharp
var after = await session.ApplyNextAsync(plan, approvedProposal,
    approvedAttemptReference, approvedOperationsDefinitionsDigest,
    authorizeCurrentOperation, token);
```

The qualified executor supplies `authorizeCurrentOperation`. It must verify
the approved proposal against the authenticated operation ledger, job,
all current environment bindings (including applied version, hostnames,
credential references and the actual operations definitions),
window, audit, change and custody evidence, [read the live staging head](attempt-store-v1.md#transitions)
with `AttemptStore.ReadAsync("staging", token)`, verify the current signed
holder and epoch, applicable stop decisions and effective fence, and return a
`StagingRealmPermit` limited to this proposal and the earliest expiry.
Refuse on any missing or stale input. Never echo an unreviewed proposal as
approval. The callback is a trust boundary. The library checks those bindings
but cannot supply an authority-side fence or authenticate an operator decision.
Record intent before dispatch and reconcile the response and fresh readback
before approving any subsequent step. No automatic replay. The
[disposable caller](../../tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs)
uses synthetic decisions and cannot authorize a hosted request.

The [reader](../../src/Hexalith.Platform.Composition/StagingRealmManagement.Readback.cs)
compares the observed prefix with the frozen plan before each write.
The first PUT changes only instance attributes and event and session settings,
preserving unrelated attributes. `platform.closedBootstrap` pins the UUID
and excludes the old registrar. The registration digest still covers the
value-free v1 release templates. The separately approved request digest
covers the actual closed representation. The reader then checks these
operations in order.

1. PUT the profile and policy only into empty custom collections. Require
   204 and exact readback. A nonempty different collection is a conflict.
2. POST the two empty groups and the missing audience and operation scopes.
   POST each selected workload, McpCli and the three synthetic clients
   individually **disabled**. Require 201 per create. Each has explicit
   default and optional scopes, empty web origins and full scope off.
   Keycloak generates confidential credentials. No placeholder is transmitted.
   The writer never calls application secret endpoints or distributes credentials.
   The custodian owns future
   rotation, enrollment and separate activation approval.
3. POST missing client roles (201), then only the specified service-account
   and scope role mappings (204). Verify the actual roles and container IDs.
   A missing service account is a conflict. Avoid Keycloak's potentially
   mutating service-account lookup. Never create a human or add membership.

## Witness checklist and containment

- [ ] Match installation, private path, realm UUID, issuer, client and account
      UUIDs, lease and effective roles before and after each phase. Record UTC,
      observer, proof references, operation and settings digests, lock, epoch,
      fence and response disposition. Retain private artifacts outside Git.
- [ ] Verify login and token refusal from approved internal and external
      paths including built-ins, no registration or broker, no humans,
      no default groups, zero members, role assignments and subgroups in both
      admission groups. Check `/groups/{UUID}/role-mappings` on each group.
      Verify the manager can authenticate and read the same UUID privately.
      Check each replica independently. Do not send live application secrets.
- [ ] Independently compare actual scopes, mappers, audiences, roles, exchange
      policy, events, refresh and lifecycle values. Compare other realm and
      production policy digests with the before-state. Verify effective denial
      outside staging and of server, database, backup and restore authority.
      Retain custody and revocation evidence without secrets, tokens or logs.
- [ ] Do not infer admission, exporter durability, a capture-lag bound,
      production equivalence or activation. Keep Zot, Microsoft and Google
      absent and the local publisher disabled. Pass only the verified target,
      issuer, closure and owner references to the separate
      [Tenants Backlog 8 review](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#tenants-backlog-8-zot-identity).

**Rollback means containment and forward correction.** On uncertainty,
conflict, drift, timeout, lost epoch or failed denial, stop writes immediately.
Keep the fence and protected audit trail. The containment owner revokes the
job at the issuer, prevents reissue, invalidates outstanding access and drains
in-flight work. If isolation is in doubt the human Administrator uses the
approved emergency procedure to disable only the verified staging UUID,
under fresh authority and fencing. Verify closure. The manager then cannot
authenticate. Use the private human read path. Compare actual state, receipts,
other realms and the last confirmed operation. Never retry a creation on a
timeout. Never delete, rename, reimport or roll back the database. A new
scoped decision can authorize only a verified missing step on the same
prefix or a separately reviewed forward repair. An unexplained ID, settings,
privilege or policy change remains an incident.
