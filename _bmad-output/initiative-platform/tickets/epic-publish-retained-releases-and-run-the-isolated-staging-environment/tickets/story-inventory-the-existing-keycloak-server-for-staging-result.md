---
title: "Inventory the existing Keycloak server for staging"
ticket: 34
status: blocked
interactive: true
review: "medium"
baseline_revision: "ac6c4963ec58719bc881c17103aab8e525a6a247"
blocked_at: "2026-12-27"
blocked_reason: "Check 1 of 4. Administrator confirmed unchanged routing on 27 Dec since the 26 Dec closeout. Await independent review of the master issuer change and evidence period. TLS trust, MFA, exact-name lookup and owner evidence remain open. No live authorization."
---

# Story 4.34 · Shared Keycloak inventory

## Administrator validation · 25 December 2026

**Realm disposition — absent by Administrator attestation. Shared creation remains on hold.**
The Administrator confirmed full visibility, including disabled realms, and
the absence of `hexalith-staging`. The Administrator also accepted the
automatic master management client and extension of the existing `admin`
composite, and confirmed backup, restore, locking and isolation readiness.
The [4.35 record](story-create-a-closed-staging-realm-on-shared-keycloak-result.md#administrator-validation--25-december-2026)
defines the scope. No shared access or change occurred in this review.

| Existing evidence | Reconciliation |
| --- | --- |
| 24 Dec 22:35 UTC · private console receipt `286e72dffb3ca14a` | The view showed two realms, an empty search and no target. The Administrator supplied the visibility attestation on 25 Dec. The console receipt does not record an authenticated exact-name lookup. |
| 24 Dec 22:22–22:23 UTC · private Kubernetes receipt `ad9f8a5d9a5aff44` | The ledger records 13 approved reads. Both ready Keycloak replicas matched the 26.7.4 image tested in 4.35. Both ready database instances matched the PostgreSQL 15.15 image. The read window has expired. |
| 25 Dec · [4.35 qualification](story-create-a-closed-staging-realm-on-shared-keycloak-result.md#verification--ac-proof) · `45a3ad7860c26f3d` | 201 local tests passed. The closed handoff is implemented and reviewed. Loaded providers, private administration and event export on the shared installation still need current owner evidence. |

**Next step** — Link the dated, private inventory and change records. Include
the authenticated exact-name lookup, private TLS and MFA, current issuer
ownership, per-replica providers, event settings and applicable recovery,
lock, fencing and isolation evidence. Keep private details outside Git.
Check absence again just before any authorized creation. A prior confirmation
cannot exclude a later collision. The human rehearsal and execution decision
remain separate. No new read window or write authority follows.

## Historical inventory · 24 December 2026

The findings below describe the evidence available before the later console
and Kubernetes records, the 26.7.4 rehearsal and Administrator validation.

**NO-GO for [4.35 creation](story-create-a-closed-staging-realm-on-shared-keycloak.md). Realm disposition — unconfirmed.** On 24 December the shared service and both replicas reported the proposed realm missing during unauthenticated discovery. The records lack an authenticated name check, an approved private HTTPS origin, a loaded provider inventory and an executable handoff to a staging manager.

The requester chose existing records only. **This review made zero requests to the installation and zero infrastructure changes.** No sign-in, port-forward, DNS or registry probe, access issuance, simulation or test deployment. The [approved sequence](../staging-sequence.md#minimum-path-on-the-existing-server) at `ac6c4963` governs. The separate Zot comparison in `2c90d2d4` adds no provisioning authority.

## Administrator decision request

> **Now — return existing records or HOLD.** Please return the inventory below privately. Include reviewer, UTC observation time and validity, exact target reference, authority, permitted reads, read ledger, evidence references and drift since capture. Return the authenticated realm disposition (absent, owned with immutable ID and original receipt, conflicting or unconfirmed). Report gaps by owner. Keep endpoints for administration, internal IDs, credentials, user and session data, tokens, event bodies and raw logs out of Git.
>
> **After authenticated inventory — classify the proposed first write.** May the named human Administrator create exactly one closed `hexalith-staging` realm and its minimum staging-only management handoff under an existing, cited procedure? State whether that is hosted enrollment, a realm-contract mutation or a shared change. Apply every relevant gate below. If a standalone reservation lacks authority, serialization or a usable handoff, defer creation to the signed realm-contract attempt. If shared work is needed, hold for its own decision.
>
> **Separate execution decision — withheld.** Return APPROVE or HOLD against an exact [bootstrap packet](#closed-bootstrap-and-handoff) only after all applicable prerequisites pass. Bind the target, realm, issuer, human, observer, manager identity and effective permissions, credential custody and expiry, isolation mechanism, operation list and digest, UTC window, recovery reference and expiry, locks, fences, audit destination and containment owner. No application enrollment, admission, activation or server change is included.

If records fall short, a **new** [4.34 read decision](story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator) must first name the reader, existing private HTTPS path with phishing-resistant MFA, exact server, allowed fields, UTC start and end and private evidence destination. No standing permission, new access, public probes, provider-console or registry access, sign-in tests or writes. Supply the authenticated inventory to [4.35](story-create-a-closed-staging-realm-on-shared-keycloak.md) and [4.39](story-bind-the-exporter-and-independent-sink-for-measurement.md) only after reconciliation.

## What the records establish

| Evidence, UTC | Finding and remaining owner action |
| --- | --- |
| [4.1 native inventory, 30 Nov 19:58](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/live-inventory.json#L526) · [version mapping](../../../../../infrastructure/identity-event-source/README.md#row-2--source-identity-and-scope) | The records identify the shared Kubernetes Deployment and Service as `keycloak` in namespace `keycloak`. Both ready pods reported `quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c`, historically **26.7.4**. Exclude the separate secrets-test IdP with the same digest. Administrator to attest current deployment identity, build, image ID, replica health and loaded extensions on every replica. |
| [4.0 Keycloak restore, 29 Nov](../../../../implementation-artifacts/evidence/epic-4/4-0/20261129t163256z/keycloak-proof-summary.json#L88) · [4.1 database inventory](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/live-inventory.json#L2) | CloudNativePG `keycloak-postgres`, PostgreSQL **15.15**, 2/2 ready. Image digest `sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a`. DBA to attest current version, topology, failover, load and shared contention. The restore proof expired 30 Nov. |
| [4.2 private access](../../../../implementation-artifacts/evidence/epic-4/4-2/20261006t183639z-live-execution/admin-exposure-result.json#L45) · [1 Dec closure](../../../../implementation-artifacts/evidence/epic-4/4-2/20261201t1102z-g3d1-keycloak-edge-closure/external-probe-summary.json#L98) · [recovery](../../../../implementation-artifacts/evidence/epic-4/4-2/20261201t113720z-g3d2-keycloak-recovery/keycloak-recovery-summary.json#L31) | Sole Administrator used native Kubernetes access and an HTTP loopback forward to the Keycloak service. The 1 Dec post-cutover public-route check found 240/240 unrouted with a successful control, from a LAN hairpin. Isolated recovery returned 200 for token and realm read, 401 for a wrong secret. The transport waiver covers that recovery only. The [4.2 closeout](story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md#remaining-deferred-evidence) leaves independent network coverage open. No reuse of recovery or master clients. |
| [Signed Hop 2, 2 Dec](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md#L37) · [8 Dec preservation](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-preservation-closeout-20261208t104326z/result.json#L21) bound by [signed closeout](../../../../implementation-artifacts/evidence/epic-4/4-28/s428-closeout-20261208/decision.json#L53) | Private OIDC/admin returned 200 on 2 Dec, with one streaming standby at zero lag. On 8 Dec the database was ready, public `tache` discovery and JWKS returned 200 and master and its discovery returned 404. Administrator and network owner must re-attest current public admin/master closure, private origin, TLS chain and Administrator MFA. Rancher login and an HTTP forward do not establish this path. |
| 24 Dec 16:02–16:09 · private review `019b4e281bcb` | Authenticated evidence covers `tache` / `zot-private`. Microsoft and Google brokers were enabled there and no user federation provider was listed. These are realm settings. Server client-policy extensions, versions and effective exchange rules remain unknown. |
| 24 Dec 16:55–16:57 · discovery `0e55a920ba1e` and 16:58 handoff `478f7afcc093` | The service and each ready replica returned 404 “Realm does not exist” for staging discovery, 200 for `tache`. Neither public route covered staging. Direct private forwards bypassed ingress and were closed. Platform owns the request. This observation cannot exclude a closed realm or a subsequent collision. |

### Names for owner comparison

| Binding | Proposed value | Evidence still needed |
| --- | --- | --- |
| Realm and issuer | `hexalith-staging` · `https://auth-staging.hexalith.com/realms/hexalith-staging` | [Comparison approved](../staging-sequence.md#proposed-registrations-for-owner-review). Administrator and Platform Identity must confirm ownership and availability. DNS owner must verify naming, reservations, TLS and routing. Confirm exact discovery issuer when available. The historical `tache` issuer belongs to another realm. |
| Synthetic UI return | `https://checks-staging.hexalith.com/oidc/callback` | **New proposal only.** Platform checks owner must identify the actual receiver and prove exclusive staging control. DNS and Identity must confirm resolution, TLS, route and exact redirect allowlist. No wildcard, loopback, Zot or broker callback. |
| Fixed synthetic tenant | `hexalith-staging-synthetic` | **New proposal only.** Platform must confirm uniqueness against existing assignments and bind one ID in the descriptor and contract. Tenants must confirm no aggregate collision and owns later operator-only creation. EventStore owns attestation and admission. |

The two new values have no assignment in the reviewed tree. They fit the [callback](../../../../../src/Hexalith.Platform.Identity/WorksRegistryRedirect.cs) and [tenant](../../../../../references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Identity/TenantCanonicalizer.cs) syntax. This review reserved neither value. External reservations and collisions remain unconfirmed. Confirm or replace both before registration. An empty reservation needs no tenant aggregate, UI client or running callback.

### Compatibility decision

**Shared support NOT VERIFIED.** The [4.19 result](story-generate-the-staging-realm-and-register-staging-clients-result.md) used disposable 26.6.4 and mounted a [custom executor](../../../../../infrastructure/keycloak-local-realm/src/main/java/com/hexalith/security/RequesterAudiencePolicyFactory.java). The local `platform-requester-audience.jar` hashes to `85d82d9e26a0bb5ac785e896153ff964c249ebb4e9944556a806419ff849172d`. An image match alone cannot establish what each replica loaded.

- **Keycloak owner** — supply versioned provider inventory, artifact digests and enabled features for every replica. Confirm standard exchange support, `any-client` and both executors in [`platform-downscope-token-exchange`](../../../../../src/Hexalith.Platform.Composition/PlatformLocalRealm.cs#L435). Require `platform-require-requester-audience` even for self-exchange and `downscope-assertion-grant-enforcer` to prevent scope expansion. Confirm capability now and effective policy after application. An absent provider needs a separate shared change.
- **Identity** — [v1](../../../../../docs/contracts/realm-contract-v1.md#exchange-and-session-settings) enables exchange only for `eventstore`, with explicit role-scoped targets and operations, full scope off, no refresh exchange or public offline access. In 4.38 prove one permitted exchange and denial of a missing requester audience, unauthorized target, extra scope and refresh exchange under separate verification approval. No Development binding grants.
- **Identity and export owners** — return effective storage, user filters, admin detail, listeners, export destination, retention, expiry, checkpoint and independent readback evidence. For an absent realm distinguish server capability and defaults from future settings. The [comparator](../../../../../infrastructure/identity-event-exporter/evidence/staging-intended.json) names 26.6.4 but carries the historical 26.7.4 image digest. Its provider digest and retention are unset. Reconcile this with the 26.6.4 source fixture (`0aae0de7…`) for 4.39. The template enables user and admin recording with admin details. Off-cluster export remains unverified.

## Closed bootstrap and handoff

**Original implementation gap, resolved locally on 25 December.** At `ef7af29a`, [Prepare](../../../../../src/Hexalith.Platform.Composition/PlatformStagingRealm.cs#L33) renders an enabled, fresh-only import containing gateway and workload clients. The [fixture](../../../../../tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs#L130) injects its own registrar. [RegisterClientsAsync](../../../../../src/Hexalith.Platform.Composition/PlatformStagingRealm.cs#L109) needs HTTP 200 on the named realm and matching attributes, enabled state, TLS, event and session settings. It creates only McpCli and the three synthetic clients. It cannot establish the seed, verify its immutable ID, apply its policy or fence each write by itself.

Require these steps in the owner-reviewed procedure **before reserving a name**. Steps 2–5 describe future operations under separate approval.

1. **Platform and Identity prove the handoff.** Supply the exact executable, reviewed operation and permission matrix, and evidence that the staging manager can authenticate and configure the seed additively. A disabled realm may block its own manager. Require a proven management-only path that denies application login and token issuance from the first instant, including built-in clients and internal paths, even when enabled. An absent public route cannot establish internal denial. Have a second reviewer map the private TLS origin and issuer to the same installation. The private origin serves administration. The issuer identifies application tokens. Document the routing and trust for both. Pin the target server, token endpoint and admin origin. Reject redirects and automatic retries.
2. **Administrator and observer check the gate.** Verify current signed recovery and restore evidence for the scope, audit availability, window, change digest and effective fence. Bind the protected before-state, realm set and production access-policy digest. Before every covered write verify the current holder, epoch and scope. On takeover enforce the epoch at the authority or revoke prior authority, prevent reissue, drain the maximum in-flight duration and reread actual state.
3. **Human Administrator only.** Reconfirm the exact name through authorized private administration with visibility of disabled realms. On confirmed absence, use the reviewed private realm creation action once, only if it can enforce the closed state at creation. Never use the release import for this step. For a known seed, **no writes**. Match the original receipt, immutable ID, existing manager and entire protected baseline including the closed state. Skip enrollment and go directly to readback. Stop on conflict, incomplete visibility or any unexpected result. Keep self-registration off, both human and synthetic admission paths closed with zero members, and applications and real subjects out.
4. **Administrator enrolls the manager on the new seed only.** Enroll only the approved confidential management client in that realm. Enable its service account, disable interactive and direct grants and full scope. Map only reviewed `realm-management` permissions to both the service account and client scopes. Verify inherited rights. Exclude application, admission, master, cross-realm, server, database, backup and restore authority. The [fixture’s service account](../../../../../tests/Hexalith.Platform.Composition.Tests/PlatformStagingRealmLiveTests.cs#L134) has `view-realm` and `manage-clients`. The minimum hosted rights for policy, group and mapping operations remain unproven. Require custody, limited delivery, expiry, rotation, revocation and drain evidence. No master automation. Keep management credentials out of CI and applications.
5. **Verify the handoff and keep access closed.** Only the manager uses its approved client credentials at the private staging token endpoint (`/realms/hexalith-staging/protocol/openid-connect/token`). Verify the issuer and require private `GET /admin/realms/hexalith-staging` to return 200 with the same immutable ID. Record the settings digest, gate state, effective rights and denials, before/after comparison of other realms and production policy, ledger and custody references. Retire any temporary authority issued for the new handoff. On drift, refusal, lost response or stale epoch stop all writes, contain and reconcile by authenticated readback. Require new approval for forward correction. Never retry blindly, delete, reimport or rewind the shared database.

In [4.38](story-register-release-clients-and-prove-staging-realm-isolation.md), the staging manager alone applies the signed contract forward, preserving the working baseline and rollback set. Resolve secret references outside CI. Match the verified 4.12 publication, `hexalith.realm-contract.v1`, declarations, issuer, tenant, callback and release/registration digests, then verify actual workloads, roles, scopes, audiences, groups, lifecycle, events and sessions. Use one surface per client, McpCli with PKCE and three flagged synthetic clients limited to one tenant without admin rights. Use the approved private base ending in `/admin/realms/hexalith-staging/`, check each client before creation and require HTTP 201 per individual create. Earlier successes survive a refusal. Independently verify isolation. Keep application access closed outside separately approved checks.

## Which dependencies actually block creation?

[4.35](story-create-a-closed-staging-realm-on-shared-keycloak.md#requirements) retains **4.0, 4.7, 4.34 and 3.4**. The board records the recovery procedure, lock store and local contract as done. This inventory remains blocked. The [2 Dec recovery gate](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md#L17) expired 3 Dec. The [13 Dec foundation point](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json#L2) covered external etcd and expired 14 Dec. Neither clears this change.

| Story | Independent work | When it gates the operation |
| --- | --- | --- |
| 4.14 | Inventory and a separately permitted empty reservation need no staging namespace, Gateway, Dapr or application. | Wait for any required foundation input, including 4.15 custody or 4.18 HTTPS if used. Archive, provisioning, credential issuance, live qualification, all 17 access checks and Stage 1 remain held. |
| 4.9 | No lag number is intrinsic to a reservation. 4.39 uses the inventory for 4.30 review. Only a separately authorized 4.40 isolated measurement supplies evidence for the 4.9 lag decision. Neither creation nor registration is needed for it. | Wait if real profile, catalog, secret contract or recovery evidence needs it. A complete recovery point includes event lag within bound. Final 4.19 requires ratification and independent off-cluster evidence for both streams. Full 4.9 and 4.19 remain required for 4.22. |
| 4.12 | Owner evidence and bootstrap design can proceed now. Pursue 4.36 EventStore admission evidence in parallel. Require it before any hosted enrollment, including a seed classified as enrollment. 4.37 supplies the Tenants checks for publication. | Every realm-contract write needs the exact signed retained release, including a seed classified that way. 4.38 requires 4.35 and 4.36 too. |
| 4.20 | An independently authorized human bootstrap can precede the full sandbox if it requires no executor. | Any realm-contract job needs an independently qualified dedicated staging Linux host isolated from CI and other executors, allowlisted repository/workflow/ref/event, verified job identity, enrolled executor signer and revocable per-job authority. If unavailable early, wait for 4.20 including its 4.14 dependency. Full sandbox obligations stand. |

**Practical limit on early creation.** [4.7 AcquireAsync](../../../../../src/Hexalith.Platform.AttemptStore/AttemptStore.Attempts.cs#L8) verifies a signed attempt and matching retained release before acquiring the next epoch. There is no release-free acquire there. If required, use a staging `realm-contract` attempt with truthful [environment bindings](../../../../../references/Hexalith.Builds/ReleaseRecords.md#contracts-and-writers), including the applied realm version, active profile, catalog, secret contract and actual operations definitions. If the empty state cannot be represented, refer it to Platform and Builds before writing. No invented values, substitute lock or urgent exception.

**Shared changes stay separate.** A missing provider, restart, shared routing or server/database change needs a named shared owner and procedure, reviewed artifacts, complete recovery point, both environment locks, fencing and verification under [Release tiers](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#release-tiers). Realm approval cannot authorize them.

## Separate Zot readiness · 24 December 2026

**HOLD for Administrator review.** The [comparison set](../staging-sequence.md#proposed-registrations-for-owner-review) remains unverified. The authenticated Keycloak review did not establish lasting exclusion of the reserved publisher name. The 1B plan `02ea369fa4a9`, 2B review `019d3e237484` and 19:04 assessment `3f18f840dc37` supersede the earlier test permission.

- Platform Identity and DNS must attest the issuer, `zot-private-staging` and its exact return, unrelated control callback, exclusive scope, test identities and baseline. Supply any enforceable exact-name exclusion across direct, SSO and broker paths and its change reviewer.
- Microsoft and Google owners must attest separate registered applications, exact broker redirects, eligibility and custody. Simulated brokers and prelinked accounts cannot establish these bindings.
- Registry Operations must attest the isolated endpoint, separate storage, administration, secrets and sessions, no live returns or writes, and reconcile loaded legacy rights and effective publisher access. Both exclusivity verdicts remain unverified.
- Identity and Operations must name operator, reviewer, custodian and rollback owner and supply an approved recovery plan. Only complete evidence permits requesting separate test approval. Keep the publisher disabled. No sign-in, grants, build or deployment. This hold does not block the Keycloak inventory.

## Verification & AC Proof

Checked existing evidence with `run-with-temp python3 -B` using SHA-256 and `ssh-keygen -Y verify` against the [pinned Administrator identity](../../../../../eng/kubernetes-upgrade/verify_prerequisites.py#L29). All 31 entries in the four Hop 2 preparation, Hop 2 completion, preservation and closeout ledgers matched. All three signatures verified on the Hop 2 summary, preservation approval and final decision. The decision binds the preservation result and Hop 2 summary. The October administration receipt matched its [gate pin](../../../../../eng/staging-foundation/gates.assessed.json#L54). The ten private Tenants Backlog 8 files matched their inventory hashes. The six cited private SHA-256 prefixes match the staging sequence. Hash matches identify copies only.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 — Authority | 4.34:38 | Review requester decision and action log | Records only, zero target requests |
| R34 — Inventory | live-inventory.json:2,526,4698 | Compare pods, database and comparator digests | Historical 2+2 match. Current inventory and event pipeline NOT VERIFIED |
| R3 — Access | 4.2 plan:369,723 | Check closure, recovery, signed continuity | HTTP history only for private origin. Current HTTPS, MFA and closure NOT VERIFIED |
| R15 — Names | PlatformStagingRealm.cs:33 | Compare owner records and syntax, `git grep` at `2c90d2d4` | Hosted ownership NOT VERIFIED |
| R15 — Handoff | 4.35:31–35 | Compare discovery and owner handoff | Unconfirmed. No authenticated realm ID or absence |
| R15 — Zot readiness | staging-sequence.md:39–71 | Compare owner reviews | HOLD. Complete readiness NOT VERIFIED |
| R15 — Incomplete evidence | 4.34:44 | Check missing bindings by owner | Separate holds retained |
| R34 — Compatibility | PlatformLocalRealm.cs:435, PlatformStagingRealm.cs:109 | `git show ef7af29a`, inspect registrar callers | No executable seed update. Loaded providers and enforcement NOT VERIFIED |
| R3 — Stop | AttemptStore.Attempts.cs:8 | Inspect acquisition and change gates | NO-GO. No writes or live before/after comparison |
| C1 | Architecture:135,263 | Trace owners | Platform, Tenants and EventStore responsibilities preserved |
| C2 | staging-sequence.md:15–23 | Compare 4.19 and 4.39 scope | No hosted acceptance or measurement claimed |
| C3 | Architecture:139,313 | Review authority and holds | No access change. Effective hosted isolation NOT VERIFIED |

## Review

Independent medium two-pass review covered the receipt, source, release and lock contracts, owner handoffs and recorded deployment evidence. Both findings accepted. A known seed takes the read-only verification path and skips enrollment. The proposed tenant and callback have unknown reservation status outside the reviewed tree. No rejected findings. Current TLS origin comparison and hosted behavior remain NOT VERIFIED.
