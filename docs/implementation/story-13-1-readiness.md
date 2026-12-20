# Story 13.1 · Live qualification readiness

**Preparation approved · Live qualification on hold as of 2026-12-20.**
The contributor approved [proposal 1](story-13-1-operator-decision.md) for
preparation only. The adapters below are disabled and tested offline.
Live qualification still needs protected providers, owner adoption, qualified
infrastructure, authorization and two observed starts. Keep the existing refusal
paths in place. No race, recovery XML, Story 13.2 deployment or acceptance
belongs to this procedure.

## 1. Reproduce the engineering inputs offline

The [historical selection](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md#selection-to-reproduce-before-engineering)
reproduced in isolation, including bundle digest, prerequisite, Platform and
Works trees, 18 direct checkouts and eight guard hashes. Platform planning
commits `28cdcff5`, `bd905827` and `5b19b2ea` preceded the implementation.
The earlier offline approval covered Platform `2b565af3`, Works `f35fffad`
and EventStore `2c381315` only. The reviewed successors below include the
subsequent authorization work, original untracked files and final repairs.

| Repository | Engineering revision | Change since the historical selection |
| --- | --- | --- |
| Platform | `963bdfdab34002768bacd1f9cbc2ed00ad99c6d0` | Default-off client and realm import, isolated selection, custody, browser callback, protected operator observations, token introspection, rotation and cleanup checks, generated owner binding, verifier and tests including CI selection |
| Works | `a1c880c9e57913fe6792e041f0d6c36a9072453e` | Owner command shape and address policy, early harness and signing refusals, tests |
| EventStore | `4d5a30f2fbb3546f0629cd249819ef69f6e2dcf0` | Dedicated human scheme, versioned ownership archive, corresponding submit and status responses, stream restrictions and tests |

Run this read-only check from a clean Platform checkout with the two named
sibling worktrees and the pinned Builds object in `../builds` or the direct
Builds submodule. It permits documentation after the Platform engineering
commit. It verifies the old pins intentionally retained for this review.
A different implementation requires a new comparison and guard review.

```bash
(
  set -eu
  p=963bdfdab34002768bacd1f9cbc2ed00ad99c6d0
  w=../works-registry-13-1
  e=../eventstore-registry-13-1
  for repo in . "$w" "$e"; do
    changes=$(git -C "$repo" status --porcelain --untracked-files=all)
    test -z "$changes"
  done
  git merge-base --is-ancestor "$p" HEAD
  git diff --exit-code "$p" HEAD -- . ':(exclude)docs/**' ':(exclude)_bmad-output/**'
  test "$(git -C "$w" rev-parse HEAD)" = a1c880c9e57913fe6792e041f0d6c36a9072453e
  test "$(git -C "$e" rev-parse HEAD)" = 4d5a30f2fbb3546f0629cd249819ef69f6e2dcf0
  test "$(git rev-parse HEAD:references/Hexalith.Works)" = c64fd8387379d8ab3fe06978d135f79d5032e7f5
  test "$(git rev-parse HEAD:references/Hexalith.EventStore)" = 713f7c77071133f39b4246d3fc15b7ec63d9880f
  test "$(git rev-parse HEAD:references/Hexalith.Builds)" = 13b0e048675ee8e3aa2a97eaa9e322d87bad680c
  test "$(git -C "$w" rev-parse HEAD:references/Hexalith.Platform)" = 5c9e5cabe0d923a0bc2187c0567e0effe203d9d7
  sha256sum --check <<'GUARDS'
f1fb4b67732c8c35cca9d65bb26f7dac357a712db2af10d1aac3d1d6a3795d8d  DaprComponents/accesscontrol.works.yaml
0ccda6c0106429e90ff486f05a47abe045d59dd4af84708f3c3f49f14eca0213  DaprComponents/retained/accesscontrol.works.yaml
035f9b9e2803c5b48a4786e79435cc63743012bd5b857270216479ac62366fe2  DaprComponents/pubsub.yaml
9cf991d94277e6aa3f4bf307ab89a781a9237c21757814ce9ff899ae6a17b9c5  DaprComponents/works/subscription.work.events.yaml
a493811a9b5592e1284cd3c500d8f367f75167cbad4d6f488d8e75fb7be4a77d  DaprComponents/works/subscription.work-tree.events.yaml
f32d4f03b79d6e922c1e29bd37158404f0ff765e057210bb0f5b82df13263755  eng/verify_works_host.py
f33265a1f6b6cbf0cad4ff2452bd600d39e7dfe394dd6d7b240401cb5ce2e064  src/Hexalith.Platform.EventStoreHost/WorksRegistry.props
8eca9857f73e841b0b3bb1654f37ce1fd15129813948c85dbdcbb20859882af7  src/Hexalith.Platform.Composition/WorksPreviewModel.cs
GUARDS
  run-with-temp bash -eu -c '
    builds=../builds
    if ! test -d "$builds"; then builds=references/Hexalith.Builds; fi
    revision=$(git rev-parse HEAD:references/Hexalith.Builds)
    git -C "$builds" show "$revision:Props/Directory.Packages.props" > "$TMPDIR/catalog.props"
    python3 -B eng/verify-platform-pins.py --catalog "$TMPDIR/catalog.props"
  '
)
```

The five Dapr files are unchanged. The last three hashes cover the reviewed
changes to the metadata-only verifier and child environment, source-conditional
owner binding, and isolated preview selection with its activation stop.
The [inert check](../works-host-parity.md#server-and-gateway-integration)
must still exit 1 without writing evidence. Never pass it real credentials.

## 2. Connect the protected providers with activation disabled

Use the existing run-owned Aspire composition, one dedicated Development
gateway and the [realm template](../contracts/realm-contract-v1.md#development-works-registry-ui-template).
Keep infrastructure adapters outside Platform composition. No new UI screens
or orchestration framework. Each row describes work still needed.

| Owner | Implementation action | Required result before enabling |
| --- | --- | --- |
| Platform and operator | Reserve an isolated Linux VM with .NET SDK 11.0.100, Aspire CLI 17.0.0, the selected Dapr runtime, Keycloak 26.6.4, synchronized clock, browser, trusted DNS and certificate facilities. Resolve both proposed DNS names privately to non-loopback addresses. Keep browser, confidential server and gateway in the same loopback network context as the published realm port. | Confirm exact issuer from discovery on both starts. Check certificate chain, hostnames, isolation and expiry. Refuse mismatches, redirection or proxy fallback. |
| Platform host | Add a dedicated HTTPS gateway listener to the HTTP-only preview. Keep internal traffic isolated and prevent human access over HTTP. Configure the exact callback host, authentication, authorization and antiforgery. Have the existing operator session authenticate independently, for example with an approved client certificate mapped to the operator. Supply a protected same-origin POST to `/login`. | Verify approved origin, operator role, POST and antiforgery together. Confirm the selected browser delivers the Secure, HttpOnly, SameSite=None host cookie and issuer `form_post` with `iss`, state and code to the exact callback. Verify S256, one use and a 30-second bound. Disable request, form, header, URL and trace capture across the path. |
| Realm operator | Implement a protected run service that reads the two decisions, verifies scope and expiry and resolves the ordinary subject. Restrict its administration capability to the disposable realm. Verify the read-only attribute prefix `KC_SPI_USER_PROFILE__DECLARATIVE_USER_PROFILE__READ_ONLY_ATTRIBUTES=hexalith-works-registry-*` and prevent user edits or inherited grants. Use the template's independent run secret through protected delivery. | Verify the actual client, audience, sole UI mapper, access-only grants and disabled flows. Check RS256, `azp=works-registry-ui`, no extra privileges and only absent, empty or `openid` scope. Require a fresh realm instance, key and secret and the same approved subject ID across recreation. A changed subject stops the run. |
| Identity and gateway | Connect [WorksRegistryRunAuthority](../../src/Hexalith.Platform.Identity/WorksRegistryRunAuthority.cs) to the protected decisions and ready realm. Pin the verified public key independently of incoming claims. Give the gateway exactly one interface instance before `WorksRegistryActorServices.Register`. Supply the same selection to [BindAsync](../../src/Hexalith.Platform.Identity/WorksRegistryServer.cs). | `IsCurrentAsync` must check current readiness, approvals, grants, subject and revocation for the exact enrollment and realm on every call. With a token ID require a direct active human session. Deny missing data, changed policy, expired decisions and service outages. Never give the gateway the client secret or realm administration authority. |
| Identity | Qualify the in-process session check below with the selected issuer and browser. Keep refresh material exclusively in server memory. Use a private Linux tmpfs directory owned by the server, mode 0700, and a single-link 0400 or 0600 regular access file, 1–32768 bytes. Exclude every source, build checkout and evidence root. | Check physical paths, current inode, same-directory atomic replacement and removal of retired links and staging files. Revalidate before refresh and each submission, poll and individual page. A replacement process must refuse a stale file. |
| Operator | Connect the cleanup adapter to the operator inventory and an independent expiry and crash cleanup job. Maintain a protected inventory of issued run resources before provisioning. | Verify revocation against the original session, including after a failed bind, timeout or partial transition. Return success only on positive confirmation. Preserve an independent record of completed teardown so a later callback for the retired realm can verify it. |
| Platform and Works | Add the standalone, server-side caller exercise to the existing host lifecycle with no call into the race or harness. Use fixed matrix operations and an authenticated, read-only observer for effect counters and stream heads. | Keep `WORKS_REGISTRY_TENANT` and `WORKS_REGISTRY_BEARER_FILE` as the only verifier caller inputs. Neither CLI nor test runner consumes bearer contents. Confirm zero launch on missing prerequisites. Require distinct evidence for a request rejected locally and one denied at the gateway. |

### Adapter integration

The following steps describe the implemented interfaces. No client, realm,
listener, operator account, trust material or cleanup job is created by the
adapters. The [approved design](story-13-1-operator-decision.md) cannot be
used as an input granting authority.

1. **Operator reader.** Resolve the signed Identity, realm operator and
   execution decisions outside the application. Check the actual approvers,
   validity intervals, candidate, enrollment, exact endpoints, approved IDs
   and provider configuration. Use the intersection of those windows for
   `WorksRegistryRun`. Supply the verified public RSA key as canonical base64
   SubjectPublicKeyInfo in `WorksRegistryStart`. Never generate missing
   decision IDs or infer readiness from the approval document.
2. **Confidential process.** Call `WorksRegistryRunAuthority.ForServer`
   with that selection and an authenticated `ReadRegistryStart` implementation.
   Each call must read the live grants, including inherited grants, and
   return a fresh `WorksRegistryObservation`. Resolve the selected session
   independently and report only a direct active ordinary session. Return
   no observation on missing evidence. Bind that authority once using
   `WorksRegistryServer.BindAsync`. Require direct TLS and the exact Origin
   header for login, with the separate operator and antiforgery checks.
3. **Gateway.** Supply the same protected start independently. Call
   `WorksRegistryRunAuthority.ForGateway` with an authenticated private
   connection to `ReadForGatewayAsync`. Register the result as the sole
   `IWorksRegistryAuthority` before actor registration. Restrict the channel
   to the two processes. The request carries enrollment ID, realm instance
   and token ID. Only a current decision returns the matching protected
   selection. Keep the selection off public routes and out of logs. No
   bearer, refresh token or client secret crosses this decision channel.
   The gateway checks the HTTPS host and TLS connection on the human
   bearer scheme. The workload scheme retains its own validation.
4. **Session.** The server checks signed claims and the direct session, then
   uses [Keycloak introspection](https://www.keycloak.org/securing-apps/oidc-layers)
   with the confidential client. Confirm that the selected issuer supplies
   `active`, `iss`, `sub`, `client_id`, `jti`, `sid` and `exp` matching the token.
   A missing field blocks use. Only successful atomic file publication
   makes the ID eligible. Each use rechecks the published ID, current
   decision, direct session and issuer response. Rotation withdraws the old
   ID before exchange. The server renews before a request in the final
   30 seconds of validity. After idle expiry, start a new approved login.
   A new realm requires a new key, secret, enrollment, instance and distinct
   work addresses under the same run decisions.
5. **Cleanup.** Register each `WorksRegistryResource` in the protected
   inventory before any provisioning. Give [WorksRegistryCleanup](../../src/Hexalith.Platform.Identity/WorksRegistryCleanup.cs)
   separate idempotent removal and independent observation callbacks.
   Supply `RevokeAndVerifyAsync` to server binding and restart. A matching
   inventory entry must exist before removal. Revocation needs positive
   session and grant confirmation. The operator calls `RemoveAndVerifyAsync`
   separately to check every removal field, including private files and
   isolated resources, even on process loss or expiry. Keep this capability
   outside the gateway. A missing or mismatched entry requires quarantine
   and operator reconciliation.

**Offline results.** The preparation run passed 408 distinct checks on
Linux with SDK 11.0.100. These include 120 joined Identity and gateway
cases, 12 Works policy, 90 realm, 24 access, 5 startup, 142 host and 15
Registry verifier cases. The 118 package-mode Identity cases also passed
and overlap the joined suite. The generated EventStoreHost source build
passed with zero errors and warnings. Test builds still report existing
Aspire deprecations. All provider calls, TLS features and gateway effects
were simulated in process. No protected transport or external operator
service has been qualified.

**Activation boundary.** Preserve the stops in `WorksPreviewModel.Compose`,
`PreparedRealm.AddResource`, `require_registry_access` and the Works harness.
Only a separately reviewed, explicitly authorized standalone route may
activate the providers. It must enforce Development, Registry admission,
the exact tenant and redirect, one writer, depth 32, quota one, no production
profile, synthetic identity, Platform Identity profile, Folders probe or
fixture signing. Keep McpCli and workload bindings unchanged.

## 3. Qualify owners and infrastructure before use

1. **Agree on source.** Record Platform, Works and EventStore review of the
   actual successor commits and all guard changes. Keep the deployed Works
   source separate from its coordinator's Platform reference. Select one
   published EventStore SDK containing the new interfaces and one compatible
   Works release. The generated source build used local owner projects.
   The current package path cannot enable the binding. Implement and test
   the released binding in both prebuild and launcher, including refusal of
   old packages or absent authority. Confirm the same owner revision in
   assembly metadata, the Platform gitlink and the selected catalog.
2. **Prepare the candidate.** After owner release authorization follow
   [tuple preparation](../../eng/tuple-source-preparation.md) and
   [catalog qualification](../package-catalog-qualification.md). Commit
   direct gitlinks and pins first, regenerate applicable Builds and owner
   locks, declarations and tuple binding in order. Run the three catalog
   builder verifiers, pin check and local tuple audit in disposable copies.
   Require [exact-source CI](../contracts/candidate-and-attachment-policy-v1.md)
   for the final candidate and the joined HTTP and startup suites for that
   selection. Check both process catalog digests and all 20 intents.
3. **Collect the [owner gates](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md#checks-before-live-work).**
   Before distributed integration require EventStore G1 and AD-26 proof
   covering purpose-bound dispatch, stable identity and digest vectors,
   atomic target events, metadata and receipts, exact replay, collision
   quarantine and retained-floor refusal. Include the owner's
   `TrustedEffectPersistenceTests` results. Before a new writer require
   Works G5 N↔N+1 for four historical shapes, eleven new types, validators,
   catalogs, frozen bytes, missing-fence refusal, six occurrence vectors,
   protected ingress and exclusion of old readers. Include
   `WorkTreeGoldenTests` and the cross-version report. Repeat affected
   checks on any source or provider change.
4. **Prove store behavior.** Use a dedicated run-owned `state.redis` v1
   component behind the existing Dapr binding. Record image and runtime
   digests, configuration digest, TTL and isolation policy. The
   [Dapr store matrix](https://docs.dapr.io/reference/components-reference/supported-state-stores/)
   lists transactions and TTL separately. Require a separately authorized
   component test on the exact configuration before any caller exercise.
   Verify all-or-nothing receipt and version writes under interruption,
   TTL on both keys, immediate strong reads of receipt, payload and status,
   atomic ordinary replacement and receipt deletion, and eventual removal
   of superseded versions. Exercise concurrent replacement, expired or
   missing receipts, unavailable storage and replay. Require zero unrelated
   payload and status reads. A dispatched command without confirmed
   ownership returns `accepted-status-unavailable`. Stop and reconcile
   with the owner without automatic retry.
5. **Authorize one window.** Bind evidence references, actual endpoints,
   access lifetime, isolated state scopes and observer to the protected
   record. Require both role decisions and separate execution permission.
   Any prerequisite requiring provisioning or live tests needs its own
   prior authorization. No such work is authorized here.

## 4. Execute the standalone caller matrix only after release

The following is the required sequence for the future adapter. There is no
working live command today. Keep a single confidential server across the two
starts. Use the same approved subject and tenant and a fresh authority for
each start. Each start gets an empty, isolated set of disposable stores and
messaging resources because one successful child can exhaust quota one.
Preserve the first scope offline until closure. This proposal requires Works
approval and conveys no retained-state evidence. If isolation is unavailable,
stop before dispatch. Never erase history or raise the quota to fit the test.

1. **Prepare start 1.** Check the release and cancellation route. Establish
   the approved run resources through the operator. Wait for discovery,
   signing key, exact enrollment and policy under a finite deadline. Verify
   the catalog, one writer and absence of competing writers. Bind the server
   once, arrange disposal on every exit and verify all provider refusals.
   The authorized human signs in through the approved browser. Await
   `WaitForLoginAsync` before requests.
2. **Run the positive cases on each start.** Use the [selected IDs](story-13-1-operator-decision.md#exact-proposed-scope).
   Create the task root, assign it and claim it with valid binding. Create
   a separate parentless parent, then issue one public `RequestChild` at
   `work-tree/registry` with that parent and a fresh child. Poll each
   returned execution ID to an expected terminal outcome within the window.
   Verify authorized pages, addresses, cursor progression and effects with
   independent observations. Call `RenewAsync` while the old session is
   current. Verify atomic replacement, zero refresh reuse and fresh reads
   for commands, polls and each page after renewal.
3. **Run every [negative case](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
   on each start.** Include all other catalog commands, parented creation,
   other tenant, domain, operation, stream, subject or enrollment, unrelated
   polls, mismatched token claims and origin, agent or chained service calls,
   expired or revoked authority, invalid files and abandoned callbacks.
   Use only approved controls. Do not issue elevated access or introduce a
   test issuer. Correlate each refusal with unchanged heads and zero
   unauthorized payload, status or stream reads, dispatches and appends.
   Verify the observer on positive controls first. A local refusal alone
   cannot demonstrate gateway denial. A failed operation clears the server
   session. Isolate destructive controls in separately approved repetitions
   with teardown and fresh login. Mark unexercised cases incomplete.
4. **Transition once.** Quiesce requests and the first writer. Revoke and
   independently verify the old grants and session before removing the old
   realm. Keep the stale file under the same confidential server's custody.
   Recreate the realm with a distinct instance, secret and key. Check new
   enrollment, policy and the second isolated scope. Call `RestartAsync`
   with the new selection. Its old-session callback must confirm the prior
   revocation against the original identifiers. Verify stale authority fails
   even at the same issuer URL, with no refresh reuse. Repeat the interactive
   login and readiness wait, observe replacement at the same path and
   repeat steps 2 and 3. Stop on any failed transition.
5. **Close on every exit.** Cancel further work, dispose the server under
   an independent cleanup deadline, revoke sessions and grants, verify
   inactivity, remove the disposable subject, client, secrets, realm,
   temporary trust material, access and staging files and isolated resources.
   Check for remaining links, sessions and processes independently. Repeat
   for cancellation, failed renewal and interrupted publication. On an
   unconfirmed cleanup, quarantine the run, invoke the independent cleanup
   job and withhold the handoff until verified. Never overwrite unknown files.

Record only run and start references, sanitized issuer and policy IDs, source
and component digests, case IDs, decisions, observed counts and head equality,
renewal and cleanup outcomes and UTC times. Exclude credentials, identity
values, request data, raw receipts, event bodies and private paths. Review
both reports against the story before a separate completion decision.
Story 13.1 stays open and Step 5b and Story 13.2 stay on hold.
