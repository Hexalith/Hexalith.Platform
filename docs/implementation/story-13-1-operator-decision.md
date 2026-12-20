# Story 13.1 operator decision · proposal 1

**Approved for preparation only · 2026-12-20 · Live use blocked**

The requesting contributor replied “approve” to the preparation-only decision
request for proposal 1 at Platform commit `3059e07f59356a6a96f2b08ad8d17392f64fcc76`.
Recorded at `2026-12-20T11:51:22Z`. This approval covers all four design choices for
one disposable Development exercise of the [caller matrix](../../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md#verification).
It grants no authority to publish, provision, launch, dispatch or proceed to
13.2. The earlier offline approval covered different trees. No protected
run decision has been supplied.

| Decision | Approved design for preparation |
| --- | --- |
| 1 · Transport | One isolated Linux VM, local browser and dedicated ASP.NET confidential server. Use private DNS and trusted HTTPS for `https://registry-ui.works.test/login` and the sole callback `https://registry-ui.works.test/oidc/callback`. Add a private TLS listener at `https://registry-gateway.works.test/` on the dedicated gateway. Keep the issuer on the same host at `http://127.0.0.1:19090/realms/hexalith-local` subject to port reservation and exact discovery. |
| 2 · Authority | Use an independent authenticated operator session, one protected ordinary subject, one confidential `works-registry-ui` client per realm and the [exact realm mapping](../contracts/realm-contract-v1.md#development-works-registry-ui-template). Use a protected operator service for enrollment, current grants, session checks and cleanup. Select one run window of at most 60 minutes from explicit authorization, access lifetime at most 300 seconds, proactive refresh before expiry, zero refresh reuse and 30-second login and operation limits. |
| 3 · Matrix | Reserve unused tenant `sdk415-tree-q131-01`, depth 32, quota one, one Development writer. Use isolated disposable data for each of two successive starts with the same tenant, subject, confidential process and private file path. Use the existing Dapr abstractions with an isolated Redis state component subject to qualification. Verify every allow and deny case on both starts. |
| 4 · Cleanup | Invalidate old access and independently confirm revocation on every transition and exit. Give the run owner an independent cleanup job for cancellation, process loss and expiry. Require positive removal evidence before any reuse or handoff. |

## Exact proposed scope

For start 1 allow stream reads only at `work/q131-s1-task`, `work/q131-s1-parent`,
`work/q131-s1-child` and `work-tree/registry`. For start 2 substitute `s2`
for `s1` on those three work IDs. Use one fresh enrollment and realm instance
per start. Preserve the approved ordinary subject across recreation. A changed
subject, unavailable name, port conflict or pre-existing tenant requires a
revised selection before use.

Allow parentless `CreateWorkItem`, `AssignWorkItem`, `ClaimWorkItem` on
`work` and public `RequestChild` on `work-tree/registry`. Allow only
corresponding status polls and the specified aggregate pages. Require the
single audience `hexalith-eventstore` and exactly one signed
`eventstore:surface=ui`. No privileged or indirect caller, delegated UI
action, wildcard, other domain, tenant or operation. The independent
operator session confers no Works permissions.

## Protected record required before execution

Keep this page value-free for personal data and secrets. Populate the
following fields in the protected operator system. Automation should fill the
technical bindings from the [readiness checks](story-13-1-readiness.md).
Use immutable nonsecret references for review. A role holder may attest both
roles separately if actually authorized for each. Repository access alone
confers neither role.

| Required record | State | Fields to bind |
| --- | --- | --- |
| Design disposition | Approved for preparation only | Proposal 1, contributor reply and UTC recording time above. No execution window has started. |
| Final source agreement | Missing | Platform, Works and EventStore owner references, final commits and trees, coordinator, Builds and SDK versions, locks, catalog digest, guard manifest and exact-source CI evidence |
| Infrastructure evidence | Missing | Run ID, isolated host and store references, DNS and trust approval, port, issuer, two state scopes, Dapr results, G1, AD-26 and G5 evidence |
| Platform Identity decision | Missing | Approver reference, role, UTC decision time, validity interval, protected decision reference, run ID, client, callback, gateway, custody, scope, session, renewal and revocation policy |
| Realm operator decision | Missing | Approver reference, role, UTC decision time, validity interval, protected decision reference, same run ID, ordinary subject reference, tenant availability, exact streams, two starts, operator session provider and cleanup owner |
| Execution release | Withheld | Separate explicit permission and window for the specific actions, references to both decisions, authorized operator, cancellation contact and teardown deadline |
| Per-start binding | Unissued | Start number, protected enrollment and realm instance references, verified issuer and public key reference, policy digest, readiness time and effective expiry |
| Closure | Unverified | Per-start sanitized matrix and cleanup reports, independent verification time, verifier reference and outstanding exceptions |

Check both decisions and the execution release before provisioning. Verify the
per-start binding after readiness and before login. Enforce the earliest
expiry. Any missing, changed, revoked or expired prerequisite blocks access.
Cleanup authority must remain available after access expires. Never enter
subject identifiers, credentials, cookies, tokens, keys, raw receipts,
delegations, command bodies or events here.
