---
title: 'Close public admin exposure and anonymous registry reads'
type: 'story'
epic: 4
story: 2
created: '2026-09-28'
status: 'done'
baseline_commit: '904e0f18736575d0605d08da6252b33bd0202224'
route: 'dispatch'
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md'
review_loop_iteration: 1
depends_on: []
---

# Story 4.2: Close public admin exposure and anonymous registry reads

As Administrator,
I want Keycloak and cluster administration plus registry reads removed from anonymous public access,
So that live administrative and artifact exposure does not persist while staging is built.

## Scope and current state

Read-only discovery at 2026-09-28T12:51:19Z observed:

- Public-class Keycloak ingresses on `auth.tache.ai`: `Ingress/keycloak-ingress` routes `/`, `Ingress/keycloak-admin-rate-limit` routes `/admin`, and `Ingress/keycloak-master-token-rate-limit` routes the master-realm token endpoint. Anonymous external probes reached the admin redirect and master realm.
- `Ingress/kubesphere-console` in `kubesphere-system` publishes `kube.hexalith.com` through `nginx-public`; an anonymous external probe reached `/login`.
- `Ingress/distribution-registry-ingress` publishes `registry.hexalith.com`. Anonymous `/v2/`, catalog and repository tag-list requests returned HTTP 200.

These are observed exposures, not completed acceptance. Do not remove an administrative route before a tested replacement Administrator path exists, and do not disable anonymous registry reads before every consumer proves authenticated pulls.

## Administrator decisions and dependencies

The Administrator must approve:

1. The private administration path and its operators (for example a named VPN/private network or restricted ingress), including break-glass access and monitoring. The path must cover Keycloak admin/master-realm administration and KubeSphere if the console remains installed.
2. Which Keycloak realm endpoints must remain public for non-administrative clients. Closing administration must not break approved public OIDC flows.
3. The inventory of in-cluster and external registry consumers, credential owner/rotation policy, and the cutover window.
4. The signed retained-digest source of truth and Zot garbage-collection policy. If retained digests cannot be enumerated and tested, garbage collection remains disabled.

## Ordered tasks

The approved sole-Administrator correction below supersedes the earlier two-operator requirement and all historical two-operator handoff statements. Previously collected attempts remain unchanged.

- [x] Record the sanitized ingress and external-probe baseline.
- [x] Create `evidence/epic-4/4-2/<attempt-id>/` in the access-controlled evidence store and record DNS, ingress resource UIDs/config digests, source address category, timestamps and operator without cookies, tokens or response bodies.
- [x] Immediately before each route, registry-auth or GC mutation, re-read the affected resource UID, resourceVersion, effective config digest, DNS answer and ingress/backend identity. Abort and produce a fresh inventory/approval if any value differs from the signed attempt baseline.
- [x] Build the approved Administrator path in parallel with public access. Prove the sole named Administrator (`jpiquot`) can reach Keycloak administration and the required cluster administration surface, and prove an unauthorized client on that path is refused. Independently qualify native cluster and Keycloak break-glass login/non-destructive reads using separately protected recovery access while ordinary credentials and public OIDC are unavailable to an isolated recovery test client/session; production accounts/public OIDC remain available to other clients. Repeat recovery checks after closure. No second operator or deputy is required under the approved correction below.
- [x] Restrict Keycloak administration:
  1. Preserve only Administrator-approved public realm/OIDC endpoints.
  2. Move or deny `/admin`, `/admin/*`, master-realm administration and master-realm token access on `nginx-public`; cover the catch-all `Ingress/keycloak-ingress`, not only the rate-limit ingresses.
  3. From the Administrator path, prove admin login and one non-destructive administration read. From an external public probe, require refusal or non-routing for every closed path.
  4. Re-run approved public client authentication smoke tests to prove non-administrative realms still work.
- [x] Restrict the cluster console:
  1. Confirm whether KubeSphere is retained. If retained, serve it only through the approved Administrator path; if removed under an approved operations change, retain equivalent command-line administration through that path.
  2. Require external probes of `kube.hexalith.com` and any replacement public hostname to fail closed while authorized administration remains usable.
- [x] Prepare authenticated Zot reads before changing policy:
  1. Establish a signed registry-change generation and either freeze changes to ingress/Zot configuration, workload image references, release/rollback sets, credentials, writers and replication until cutover completes or repeat the full inventory immediately before mutation.
  2. Enumerate every Kubernetes `imagePullSecret`/ServiceAccount consumer, node/runtime pull path, Forgejo workflow, deployment executor and human/operator reader; every publication/operations writer; and every replication/off-site robot that accesses `registry.hexalith.com`.
  3. Issue least-privilege credentials through the approved secret store, never Git. Prove readers cannot push/delete, writers can push only their approved repositories and cannot delete retained content, and replication identities can perform only the approved source/destination operations.
  4. For each reader and replication path, pull a known digest from a disposable client with an empty content store (or evict only that test digest from its disposable cache) and correlate the request with Zot audit logs showing the authenticated principal and manifest/blob transfer. A cached container start is not proof.
  5. Stop if any live, rollback, publication or replication consumer is absent, changes after the signed generation, or cannot perform its least-privilege operation.
- [x] Disable anonymous catalog, tag, manifest and blob reads in Zot while retaining the standards-compatible unauthenticated `/v2/` challenge behavior if required. Prove anonymous catalog/tag/manifest/blob requests are refused and every inventoried reader/writer/replicator still passes its uncached audited operation under the unchanged generation.
- [x] Protect retained digests from garbage collection:
  1. Starting from current live workload digests, every rollback-set digest and every signed retained-release record, traverse the full OCI reachability closure: image indexes/manifest lists, every platform child manifest, configs, layers, artifact manifests/referrers, signatures, attestations and retained Helm/chart artifacts. Sign the resulting object set and registry generation.
  2. Configure Zot retention/GC so every object in that closure is excluded from deletion.
  3. Run a dry-run or disposable-repository rehearsal that includes retained and explicitly disposable content.
  4. Acquire the approved registry-wide write/replication lock (or an equivalent atomic repository generation that prevents concurrent mutation), verify the live generation equals the signed generation, run GC, and release the lock only after verification. Abort on any concurrent write or generation change.
  5. From empty disposable content stores, pull every retained index/manifest and each reachable platform child/referrer; correlate authenticated audit events and record returned content digests before releasing the lock.
- [x] Sign `admin-exposure-result.json`, `registry-auth-result.json` and `registry-gc-result.json`; commit only sanitized summaries.

### Review Findings

Review date: 2026-10-07. Split 1 covers `eng/admin-exposure/prepare.py`, `eng/admin-exposure/test_prepare.py` and `eng/admin-exposure/README.md` from baseline `904e0f18736575d0605d08da6252b33bd0202224` to `9cb2dc13f8e993293810ccbd984772a1e2feb019`: 3 files, 2,447 additions. All four review layers completed; the Acceptance Auditor reported no additional local-contract violations. Live scripts, execution/preparation evidence and story/tracking changes remain in split 2. No production operation or implementation correction was performed.

The existing 87 local tests pass with zero skips; CLI help and the scoped diff check pass. Parent-run, real SSH-signed fixtures reproduce the conflicting destination-replicator grant, raw Secret data, numeric DNS answers and POST-only anonymous probes. Isolated source mutations independently confirm that all 87 tests remain green when the mandatory master-token path, human-reader coverage category or trust/verifier drift guard is removed.

Decision resolved: the Administrator selected option 1, mandatory explicit `method: GET` for signed anonymous catalog/tag/manifest/blob probes. The former LP-D1 is now LP-P8 below; historical evidence remains unchanged. There are no unresolved review decisions and eight pending patch findings.

Patch disposition: the Administrator selected option 2, leave all eight patches as action items. Split 1 review actions are complete: one decision resolved, zero patches applied, eight open action items, four deferred findings and three rejected reports. Story and sprint status are `in-progress` because the patches remain unresolved. Split 2 (live checks, execution/preparation evidence and story/tracking changes) remains unreviewed.

- [x] [Review][Patch] **LP-P1 — Reject conflicting reader/destination-replicator grants** [eng/admin-exposure/prepare.py:603] — **medium**, blind-hunter B3 + edge-case-hunter E3. The same principal, credential reference and overlapping repository scope can claim reader push denial and successful destination replication; a real signed bundle passes. Extend the existing contradictory-grant check to destination replicators and add signed regressions, preserving source replication and distinct scopes/credentials.
- [x] [Review][Patch] **LP-P2 — Refuse raw Kubernetes Secret payloads in signed evidence** [eng/admin-exposure/prepare.py:123] — **medium**, blind-hunter B4. A resource with `kind: Secret` and standard `data` keys passes both sensitive-field filtering and the full signed bundle check. Reject resource-specific `data`/`stringData` payloads, including nested native Secret representations, without banning ordinary nonsensitive metadata. Use synthetic values in the regression.
- [x] [Review][Patch] **LP-P3 — Keep private evidence outside every Git worktree** [eng/admin-exposure/prepare.py:67] — **medium**, blind-hunter B8. Preparation under a second owner-only Git checkout succeeds and `git status` exposes `custody/` as untracked. The current exclusion covers only `project_root`, despite the outside-Git custody requirement. Detect enclosing Git worktrees from filesystem metadata without adding network or production commands; preserve ordinary private temporary directories.
- [x] [Review][Patch] **LP-P4 — Specify mandatory Keycloak endpoints independently in tests** [eng/admin-exposure/test_prepare.py:138] — **medium**, verification-gap V1. Fixtures derive probes and closed paths from `prepare.ADMIN_PATHS`. Removing the public master token endpoint from that production constant leaves all 87 tests passing. Add independently specified signed coverage cases for each mandatory endpoint and GET/POST method.
- [x] [Review][Patch] **LP-P5 — Specify required registry inventory categories independently in tests** [eng/admin-exposure/test_prepare.py:204] — **medium**, verification-gap V2. Fixtures and the checker take their category set from the same production template. Removing `humanReaders` leaves all 87 tests passing. Use an independently specified complete category set and signed omission cases for every required category.
- [x] [Review][Patch] **LP-P6 — Exercise trust-root and verifier drift during signature checks** [eng/admin-exposure/prepare.py:771] — **medium**, verification-gap V3. Deleting the drift guard leaves all 87 tests passing. Add cases that change owner-only trusted inputs during real verification while signatures remain otherwise valid, assert the fixed failure, and preserve the reported original hashes.
- [x] [Review][Patch] **LP-P7 — Bind documented live port-forwards to the approved native context** [eng/admin-exposure/README.md:121] — **low**, blind-hunter B10. The two live commands omit the explicit context/kubeconfig required by the procedure and therefore target the current default cluster. Add the existing native-context and kubeconfig placeholders to both commands.
- [x] [Review][Patch] **LP-P8 — Require explicit GET in signed anonymous read probes** [eng/admin-exposure/prepare.py:623] — **medium**, edge-case-hunter E1; former LP-D1, resolved by Administrator option 1. Every anonymous probe can explicitly declare `method: POST` and the real signed registry-auth bundle still reports `pass`. Require `method: GET` for catalog/tag/manifest/blob probes, reject missing or non-GET methods, update the documented signed-record contract and synthetic fixtures, and add real signed negative regressions for every probe kind. This applies to newly checked signed records; preserve historical receipts and live measurements.

- [x] [Review][Defer] **LP-F1 — Verify known-content evidence behind anonymous targets** [eng/admin-exposure/prepare.py:629] — **maybe-false; medium if confirmed**, blind-hunter B2 + edge-case-hunter E2; carried from the existing 4.2 deferred entry. Synthetic targets outside representative consumer operations pass, but the contract permits protected authenticated collector evidence beyond those representative pulls. Inspect the authenticated records behind each `knownExistingContent`/`evidenceSha256` before asserting that an actual target is absent or untested.
- [x] [Review][Defer] **LP-F2 — Verify the protected GC rehearsal's exact input identities** [eng/admin-exposure/prepare.py:688] — **maybe-false; medium if confirmed**, blind-hunter B5; carried from the existing 4.2 deferred entry. Additional rehearsal hash fields are ignored because they are not in the current local schema; approval binds the protected rehearsal evidence bytes. Inspect those bytes for the actual production generation, configuration and closure before defining new fields.
- [x] [Review][Defer] **LP-F3 — Verify byte hashing in protected retained-fetch audit evidence** [eng/admin-exposure/prepare.py:562] — **maybe-false; medium if confirmed**, blind-hunter B6. The helper compares supplied requested/returned digests and cannot independently inspect transferred content. The signed audit reference may contain the required SHA-256 verification. Inspect those collector/audit records to determine whether actual manifest/blob bytes were hashed and matched before adding a redundant assertion field.
- [x] [Review][Defer] **LP-F4 — Verify controller dependency coverage in operational snapshots** [eng/admin-exposure/prepare.py:247] — **maybe-false; medium if confirmed**, blind-hunter B7. An Ingress/Service-only synthetic snapshot passes. The procedure separately requires all affected controller/configuration identities and effective-routing hashes; the helper does not discover their completeness. Inspect actual signed snapshots and the effective-configuration collector to establish an omitted mutable dependency before extending the baseline schema.

Individual triage evidence (before grouping):

| Source finding | Verdict | Route/evidence |
| --- | --- | --- |
| B1: writer transfer/digest fields | false | Rejected: audited writer publication and negative privilege proof are required; uncached transfer/digest fields are deliberately the reader/replicator contract. This is the previously refuted writer-field claim. |
| B2: anonymous target content linkage | maybe-false | LP-F1; protected authenticated target evidence is needed, beyond the representative consumer operation. |
| B3: reader/destination replication conflict | medium | LP-P1; parent reproduced a passing real signed bundle with contradictory grants. |
| B4: raw Secret.data | medium | LP-P2; parent reproduced standard Secret data passing filtering and the real signed check. |
| B5: rehearsal input hashes | maybe-false | LP-F2; actual approved protected rehearsal bytes are unavailable in this group. |
| B6: computed transfer hash | maybe-false | LP-F3; inspect the referenced collector/audit byte-hash measurements. |
| B7: controller resource coverage | maybe-false | LP-F4; inspect actual dependency inventory and effective-config digest scope. |
| B8: another Git checkout | medium | LP-P3; a private attempt was accepted as untracked content in a disposable second Git worktree. |
| B9: numeric DNS answers | low | Rejected: parent confirmed `[true, 2]` passes because the IP parser accepts integers. Native DNS collectors produce textual addresses; this unusual malformed-input case adds another guard for negligible everyday benefit. |
| B10: omitted native context | low | LP-P7; direct command correction prevents use of the current default cluster. |
| B11: live/signed closure verdict differences | false | Rejected: the later approved live procedure is a separate unsigned collection flow, and the retirement consumer validates its own signed receipt. Redirects count only when the HTTPS target is closed; approved-prefix backend refusal does not accept an exposed admin endpoint. No consumer converts those live records through the older signed preparation schema. |
| E1: POST-only anonymous probes | medium | LP-P8, formerly LP-D1; parent reproduced a passing real signed bundle. Administrator option 1 resolved the contract choice: require explicit GET. |
| E2: unqualified anonymous repository | maybe-false | LP-F1; same protected-content question as B2, not proof that an actual target lacks an authenticated collector measurement. |
| E3: destination replicator grant conflict | medium | LP-P1; same demonstrated contradictory-grant defect as B3. |
| V1: required endpoint coverage derives from implementation | medium | LP-P4; filed searches and isolated mutation verified; parent independently reproduced 87 passing tests after removing the master-token requirement. |
| V2: required inventory coverage derives from implementation | medium | LP-P5; filed searches and isolated mutation verified; parent independently reproduced 87 passing tests after removing human-reader coverage. |
| V3: untested trust/verifier drift guard | medium | LP-P6; filed searches and isolated mutation verified; parent independently reproduced 87 passing tests after removing the guard. |

Rejected:

- B1 — **false**: the writer contract requires audited publication/permission evidence; adding reader transfer fields would change that contract.
- B9 — **low**: numeric DNS payloads are accepted, but the normal collector produces strings; another defensive branch has negligible everyday benefit.
- B11 — **false**: the approved live flow and the older signed helper have separate consumers/contracts, and a redirect alone never counts as closed.

## Evidence outputs

- `admin-path-proof.json`: explicitly approved sole-Administrator policy, named Administrator, independent recovery path/custody and measured native cluster/Keycloak recovery checks with ordinary credentials and public OIDC unavailable only to the isolated recovery test client/session; resource/config digests, positive private checks, negative external checks and public OIDC regression checks.
- `registry-consumer-inventory.json`: reader, writer and replication identities, least-privilege results and uncached audited operations, with only Secret names/references where needed and never Secret data.
- `registry-auth-result.json`: signed configuration/generation identity, anonymous status results for catalog/tag/manifest/blob plus uncached authenticated reader/writer/replication results.
- `registry-gc-result.json`: signed reachability-closure hash, write-lock/generation evidence, rehearsal outcome, GC configuration digest and uncached audited post-GC pulls.

Full probe headers and operational records remain access controlled. Do not retain authorization headers, cookies, tokens, passwords, client secrets or registry credentials.

## Stop conditions

- Do not close a public administrative route until the replacement Administrator path passes positive and break-glass checks.
- Stop and roll back the route change if approved public Keycloak realm/OIDC flows fail.
- Do not disable anonymous reads until every current and rollback consumer has proved an authenticated digest pull.
- Stop on baseline UID/resourceVersion/config/DNS drift unless the inventory and approval are regenerated; stop registry cutover on any un-frozen consumer, writer, replication or release/rollback-set change.
- Stop registry cutover if any anonymous catalog, tag, manifest or blob read still succeeds after policy change.
- Do not enable/run garbage collection without a signed full OCI reachability closure, successful rehearsal and held write/replication lock or equivalent atomic generation. Stop on a concurrent write or if any retained/reachable object cannot be fetched afterward from an empty client cache.
- Never classify a rate limit, login page or redirect as closed exposure; the external request must be refused or not routed.

## Acceptance criteria

**Given** the approved sole-Administrator model and separately protected recovery access
**When** ordinary credentials and public OIDC are unavailable to an isolated recovery test client/session during a controlled qualification while production accounts/public OIDC remain available to other clients
**Then** the same named Administrator can independently authenticate and perform non-destructive native cluster and Keycloak administration reads
**And** measured recovery checks pass before and after public route closure; a second account or copied everyday credentials alone cannot satisfy recovery

**Given** the public Keycloak administration/master-realm routes and a retained KubeSphere console
**When** this story completes
**Then** they are usable only through the approved Administrator path
**And** external public probes prove every administrative path is unreachable

**Given** KubeSphere is removed by the approved operations change
**When** this story completes
**Then** its ingress, service/workload and public DNS route are absent and external probes fail closed
**And** the approved command-line Administrator path remains usable; console usability is not required

**Given** every registry reader, writer and replicator has passed its least-privilege operation from an uncached client under the signed current generation
**When** Zot anonymous read is disabled
**Then** anonymous catalog, tag, manifest and blob reads are refused
**And** every inventoried reader, writer and replicator repeats its approved least-privilege operation with correlated audit evidence

**Given** the signed live/rollback/release OCI reachability closure and a held write/replication lock or equivalent atomic generation
**When** registry garbage collection runs
**Then** every retained index, platform manifest, config, layer and artifact/referrer survives
**And** uncached authenticated post-GC pulls with correlated audit evidence prove preservation

## Approved management handoff — 2026-10-01

The [approved Rancher correction](../planning-artifacts/sprint-change-proposal-2026-10-01.md) retains this story’s private-CLI/removal option. Story 4.27 owns retirement; this story owns public exposure closure and external negative tests. Close existing public administrative routes independently of Rancher installation. Revalidate exact route/DNS/UID state; preserve private authorized administration and approved public OIDC. Story 4.28 qualifies the later private Rancher UI/API/proxy and issued-credential path before accepting that endpoint. Keep registry-consumer, anonymous-denial and retained-digest GC criteria and `in-progress` status.

## Administrator decision — 2026-10-03

Close the public `kube.hexalith.com` KubeSphere console route now, before Story 4.27 retirement, by deleting the console Ingress or restricting it with a Traefik IP allowlist. Until retirement, use the console only through `kubectl port-forward`. Retirement later removes the remaining route objects. This records the decision only: the production change needs its own go, and the route's DNS record is removed separately.

## Local implementation handoff — 2026-10-06

The [4.2 preparation helper](../../eng/admin-exposure/prepare.py) and [operations procedure](../../eng/admin-exposure/README.md) now create immutable owner-only private attempts with unsigned pending templates for every required output. They also check externally supplied detached Administrator SSH signatures and the consistency of resource/DNS/backend identities, approved route coverage, two-operator/private/break-glass proof, pre/post-change administration and OIDC, complete consumer scopes, uncached audited operations, OCI reachability, retention, rehearsal and GC lock sequencing. Local checks never authorize production mutation or independently establish operational acceptance. The existing 4.26/4.27 executors and exact-byte rehearsal bindings are unchanged.

[Local verification](evidence/epic-4/4-2/20261006t093207z-local-preparation/verification.json) records 26 passing synthetic boundary tests, including actual local verification of ephemeral SSH signatures. A private preparation attempt exists at `evidence/epic-4/4-2/20261006t093207z-local-preparation/` within dedicated owner-only custody outside Git. Its operational records remain unsigned, pending and unaccepted; their presence is not a completed ordered task or production proof. No cluster/DNS/HTTP/registry discovery, credential issuance, route change, policy cutover or GC occurred.

The reviewable early console procedure deletes only the freshly inventoried public Ingress through a native DELETE bound to **both UID and resourceVersion**, preserves a loopback-only private port-forward and independent native administration, and requires post-change external refusal/private access/OIDC checks. All fresh resource/configuration/DNS/route identities and private-path proofs still need collection and a separate exact-attempt production go. Its accepted production result must produce a new `console-closure.json` bound to the exact 4.27 retirement attempt/plan/source cluster and signed under `hexalith-retirement`; the pending template cannot unblock retirement. Console acceptance can proceed independently while other 4.2 criteria remain open.

Remaining Administrator inputs are the named Keycloak/private administration path, **two authorized operators**, break-glass/monitoring and approved public OIDC checks; complete registry reader/writer/replicator and live/rollback inventory, secret-store owner/rotation and cutover window; and the signed retained-digest source plus Zot retention/GC policy. The story's two-operator requirement remains in force unless explicitly corrected. Missing exhaustive retained source, rehearsal or held registry-wide writer/replication lock leaves GC disabled. Story and sprint status stay `in-progress`; all uncompleted live tasks and acceptance criteria remain pending.

## Local approval-boundary hardening — 2026-10-06

The Administrator delegated routine design choices for private administration. The selected design uses existing native CLI administration plus loopback-only SSH tunnels and `kubectl port-forward`, preserving existing non-master realm/OIDC client flows. Actual endpoint/context/host bindings, the exact public-flow inventory, **two verified existing authorized operators**, break-glass/monitoring and measured access proofs remain pending. No operator identities or successful checks were invented, and this design delegation is not the separate exact-attempt production go.

The preparation checker now binds that prior go to completed private-path or registry-consumer proof bytes. GC approval additionally binds the exact retained-closure record and successful rehearsal evidence. Approval must follow the completed baseline/prerequisites and precede a newly collected pre-mutation checkpoint and the mutation; approval or proof collected afterward fails. Pre-cutover audit operations must name their inventoried consumer. Post-GC preservation proof accepts only authenticated reader/source-replication fetches, rejecting writer pushes and destination replication. Signed records with duplicate JSON keys or a shared attempt-directory mode are refused. The operations procedure documents the added bindings and sequence.

[Local verification](evidence/epic-4/4-2/20261006t094705z-approval-boundaries/verification.json) records 33 passing synthetic boundary tests, including actual local SSH verification of ephemeral signatures and regressions that previously accepted a late go, late prerequisites, ambiguous signed JSON and non-read GC operations. A new immutable owner-only preparation attempt exists in dedicated custody outside Git. Its operational templates remain unsigned, pending and unaccepted. No remote discovery, credential issuance, route change, registry policy cutover or GC occurred; no live task or acceptance criterion was marked complete. The existing `baseline_commit`, `in-progress` status and exact-plan signed 4.27 handoff requirement are preserved.

## Authorized read-only discovery and proposals — 2026-10-06

The Administrator answered **yes** to fresh live read-only discovery. The [discovery summary](evidence/epic-4/4-2/20261006t102707z-change-proposals/summary.md) records compatible direct-native reads, fresh DNS/Ingress UID/resourceVersion/backend/configuration projections, the current Traefik compatibility provider, workload/ServiceAccount and local workflow references, and read-only Keycloak realm/client metadata. The evidence-custody/discovery task is complete; it is unsigned inventory, not a signed mutation baseline or operational acceptance.

Both private loopback transports were tested and cleaned up. Authentication, two authorized operators, break-glass, public OIDC regression and independent external routing acceptance are unproved. Current anonymous catalog/tag/manifest/blob reads succeed from the operator workstation. Zot is already configured for daily GC; the approved retained-source/rehearsal/lock prerequisites remain absent and no GC action was taken.

Exact console DELETE/restoration, candidate Keycloak public-path/obsolete-admin-route requests, and a separate scheduled-GC pause proposal are reviewable in dedicated private custody. All execution/approval/acceptance flags are false. The preserved `tache` realm has 11 client configurations; that inventory is not a successful authentication flow. No route, registry configuration, DNS, credential, grant or workload was changed. Read-only authorization does not supply the separate production go, and the story's two-operator requirement remains pending. Keep story and sprint `in-progress`.

## Approved sole-Administrator correction — 2026-10-06

The Administrator instructed **“do recommended”** after reviewing the two-operator alternative and the recommendation to use one named Administrator plus independent tested recovery. This explicitly corrects this story to the existing sole-owner/no-deputy management policy. `jpiquot` is the selected Administrator identity; actual per-system account bindings and authenticated checks still need qualification. There is no claim of a second person, newly issued credential or completed recovery test.

Use existing private native CLI access, temporary loopback-only port-forwards and Keycloak Admin CLI/API access. Reuse the approved separately protected native emergency access and qualify an independent Keycloak recovery procedure. Recovery must work with ordinary credentials and public OIDC unavailable only to an isolated recovery test client/session, cover authenticated native cluster and Keycloak non-destructive reads, and pass again after closure. Production accounts/public OIDC remain available to other clients; qualification does not disable, revoke or mutate them. Recovery custody, path identity, monitoring, timestamps and sanitized evidence digests must be bound to the exact signed attempt. This protects credential/authentication lockout; the sole Administrator remains the only person available to intervene.

Apply this correction in `eng/admin-exposure/prepare.py`, `eng/admin-exposure/test_prepare.py` and `eng/admin-exposure/README.md`: require an explicitly approved sole-Administrator policy and exactly one named tested Administrator before and after closure; require measured independent recovery for both administration surfaces before and after closure. Keep unauthorized refusal, public OIDC regressions, fresh UID/resourceVersion/configuration/DNS checkpoints, exact prerequisite hash/signature/approval ordering, registry-consumer and GC gates, and the exact signed 4.27 handoff unchanged. Empty templates and local synthetic checks remain unaccepted for production. Historical private attempts and committed evidence are immutable; create a new preparation/verification attempt for this correction.

This is requirements/design approval and authorizes the corresponding local implementation and qualification preparation. It is not a route/configuration/credential/grant/DNS mutation go. Story and sprint remain `in-progress` until actual operational criteria pass.

## Sole-Administrator implementation handoff — 2026-10-06

The preparation checker, pending templates and procedure now implement the approved `sole-administrator` policy for `jpiquot`. Signed private-path and result records require exactly one tested Administrator, approved native cluster/Keycloak account bindings and independently protected recovery custody. Both the prior `breakGlass` proof and the new `postChangeBreakGlass` result must prove native cluster authentication/non-destructive reads and Keycloak login/non-destructive reads while ordinary credentials and public OIDC are unavailable to the isolated recovery test client/session, with sanitized measurement and credential-independence evidence hashes. Production accounts/public OIDC stay available to other clients. Another account or copied everyday access alone cannot satisfy recovery. Unauthorized refusal, normal access, OIDC regressions, prior exact-hash approval/checkpoint sequencing, registry/GC gates and the existing signed 4.27 handoff remain required.

[Local verification](evidence/epic-4/4-2/20261006t105730z-sole-administrator-verification/verification.json) records 42 passing synthetic tests with zero skips and a retained verbose test-log hash. A new immutable owner-only preparation attempt uses the corrected pending schema; previous private attempts and committed receipts remain unchanged. All operational template acceptance/signature fields remain pending, and local verification does not establish production authentication or recovery. This implementation performed no remote discovery or production mutation. Fresh signed private/recovery qualification, exact-attempt production go, route denial/OIDC acceptance and the registry/retained-content criteria remain incomplete; story and sprint stay `in-progress`.

## Local recovery-session isolation hardening — 2026-10-06

The preparation checker now explicitly binds both pre-closure and post-closure recovery qualification to an identified isolated client/session. Each recovery record requires `qualificationScope: isolated-client-session`, a sanitized `testSessionId`, measured isolation and production-availability evidence hashes, continued production-account/public-OIDC availability to other clients, and unchanged production authentication during qualification. Successful emergency access during a global authentication outage cannot satisfy the approved isolated-session qualification. New pending templates expose these fields with null values; every historical private attempt and committed receipt remains unchanged.

[Local verification](evidence/epic-4/4-2/20261006t112439z-recovery-isolation-verification/verification.json) records 45 passing synthetic tests with zero skips, including real local SSH verification and rejection of signed recovery records reporting a production OIDC outage before or after closure. A new immutable owner-only private preparation attempt and retained verbose test log were created outside Git. Signatures and supplied evidence hashes still require independent review of the actual protected measurements. No remote operation, production mutation, credential change, route closure, registry cutover or GC occurred; all operational acceptance remains pending and story/sprint stay `in-progress`.

## Local GC checkpoint sequencing hardening — 2026-10-06

The preparation checker now requires the complete fresh GC checkpoint collection to occur after acquiring the registry-wide write/replication lock and before GC starts. Both a checkpoint completed before lock acquisition and a collection that straddles acquisition are refused, including when all supplied records have valid detached Administrator SSH signatures. This enforces the ordered task's acquire-lock, verify-signed-generation, run-GC sequence while preserving exact baseline/prerequisite/approval bindings and the held-lock post-GC fetch gate. The operations procedure documents the required collection interval; local checks still cannot independently establish actual lock enforcement or measurements.

[Local verification](evidence/epic-4/4-2/20261006t115747z-gc-lock-verification/verification.json) records 47 passing synthetic tests with zero skips and retained verbose test-log hashes. The new sequencing regressions reproduced the prior acceptance gap before the fix, then passed with the gate tightened. A new immutable owner-only preparation attempt was created outside Git; historical attempts and committed receipts remain unchanged. No remote discovery, route/DNS/configuration/credential change, registry cutover or GC occurred. Fresh signed administration/recovery qualification, separate exact-attempt production go, external denial/public OIDC proof, complete registry-consumer operations and retained-content GC acceptance remain pending. Story and sprint remain `in-progress`.


## Local preparation verification contract — review correction 2026-10-06

These requirements authorize local implementation and synthetic qualification only. Existing live tasks, production approval, independent measurement/acceptance and the exact signed 4.27 handoff remain pending. Preserve all historical attempts and receipts, including the 47-test GC receipt, with their original byte identities and meaning.

- In `eng/admin-exposure/prepare.py`, require repository scopes, Ingress hostnames and Ingress paths to be nonempty arrays of valid strings, and require the affected-route approval map to be an object. Reject malformed signed structures through the fixed failure report. For console changes, bind every approved public console hostname to its signed DNS/route/backend snapshot and require the approved phase UID set to equal the union of those route UIDs. Preserve exact baseline drift checks.
- Bind unauthorized private refusal to both administration surfaces. Add `privateAdministrationTargets` to signed decisions: exactly `nativeCluster` and `keycloak`, each with the approved `hostname`, absolute `path` and HTTP `method`. Add `unauthorizedPrivateChecks` to private proof and `postChangeUnauthorizedPrivateChecks` to the admin result, each containing exactly one check per surface. Each check carries `surface`, the approved `privatePathId`, and the exact approved hostname/path/method, plus the existing measured refusal fields and timestamp. Pre-change checks precede approval; post-change checks follow closure. Targets may be the approved access gateway when it gates the corresponding surface. Leave actual bindings and checks pending in templates; do not invent production endpoints or successful tests.
- Require `capturedAt` in every least-privilege measurement. Pre-cutover consumer permission tests fall within the inventory observation interval; post-cutover permission tests fall within the result interval and after mutation completion. Preserve each role's permission and audited-operation requirements. Update the synthetic fixtures so their permission checks actually occur in the corresponding interval.
- For Keycloak, require GET and POST refusal for every `closedAdminPaths` entry, including discovered encoded, normalized and trailing-slash aliases. This covers the existing known master token endpoint without inferring methods from a string suffix. Continue requiring reviewed effective wildcard/controller rules and independent operational coverage; method probes alone cannot establish complete route closure.
- Revalidate all signed records against the current clock at check completion so expiry during SSH verification cannot produce a pass. Refuse `access_token`, `refresh_token` and `id_token` field spellings under the existing normalization, alongside existing prohibited fields. Keep report values sanitized and every authorization/acceptance/completion flag false.
- Preserve the GC sequencing correction: `lock.acquiredAt <= checkpoint.observationStartedAt <= checkpoint.capturedAt <= gcStartedAt`, followed by the existing held-lock verification/release checks. Keep sole-Administrator/recovery-isolation, exact hash/prior approval, public OIDC and registry-generation gates.
- In `eng/admin-exposure/test_prepare.py`, add meaningful direct and real SSH-signed regressions for the demonstrated schema, scope, private-target, stale-permission, GET/POST alias, expiry and token-field failures. Add correctly signed false/absent `productionGo` rejection and failed pre/post public OIDC rejection tests. Keep all prior boundary coverage, adapting fixtures to the explicitly strengthened pending contract.
- Update `eng/admin-exposure/README.md` to document these fields and sequencing. Run the focused suite with zero skips, CLI help and diff checks. Create a new owner-only immutable private preparation and sanitized local verification receipt bound to the final source/test/log bytes; prior receipts remain unchanged. Report any remaining operational inputs without marking live tasks or story acceptance complete.

## Spec Change Log

- 2026-10-06 review correction: demonstrated unbound private refusal targets, stale permission timestamps and GET-only token alias evidence require an explicit local verifier contract. Added approved target bindings, pre/post refusal and permission timing, and GET/POST coverage to avoid deriving unsupported production identities or token methods. KEEP: existing sole-Administrator and isolated recovery checks, exact prior approval/hash/drift gates, offline-only behavior, pending templates, immutable historical evidence, the GC lock-before-checkpoint fix and held-lock retained-read checks. Local code was reset to its continuation-start bytes before re-derivation; historical receipts retain their original identities. Production status stays `in-progress`.

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Blind 1: unrelated private denial target | medium | bad_spec | Reproduced acceptance after changing the nested denial hostname/path to an unrelated endpoint. The old contract lacks approved per-surface target bindings; the correction defines them. |
| Blind 2: replacement console hostname absent from baseline | medium | patch | Reproduced accepted negative probes for an added approved hostname while `target_baseline` validates only the primary host. All approved hostnames can be bound using existing route and UID arrays. |
| Blind 3: anonymous content not tied to a consumer pull | maybe-false | defer | The contract requires signed known-existing content backed by protected authenticated probe evidence, which may include collector operations beyond the representative consumer pull. Inspect that protected evidence to determine whether a purported target is actually unpulled/nonexistent; the supplied synthetic consumer list alone cannot settle it. |
| Blind 4: stale least-privilege timestamps | medium | bad_spec | Reproduced accepted post-cutover permission records dated in 2000. The permission schema previously omitted time; the correction defines observation and post-mutation bounds. |
| Blind 5: duplicate digest in multiple repositories | maybe-false | defer | The signed closure contract enumerates content digests; actual retained repository/location requirements and registry retention semantics are not present in the diff. Inspect the signed retained source, Zot policy and repository-specific fetch evidence to establish whether a location can disappear while required content preservation passes. |
| Blind 6: rehearsal generation/configuration identity | maybe-false | defer | Prior approval binds the exact protected rehearsal evidence hash, and those protected bytes are unavailable to this review. The proposed extra hash fields are not part of the existing rehearsal schema. Inspect the approved rehearsal record to determine whether its actual source/configuration/closure differs before designing additional automatic bindings. |
| Blind 7: non-object affectedRouteUids crash | medium | patch | Reproduced an uncaught AttributeError from a list-valued route map; validate the existing object contract before lookup. Same defect as Edge 3. |
| Blind 8: missing proposed request hash | false | reject | The helper issues no mutations and always returns mutationAuthorized=false. Exact request/restoration review and dispatch belong to the separate approved operations procedure; this checker does not claim to authorize a selected DELETE or patch. No caller in this change consumes its pass as mutation authority. |
| Blind 9: numeric checkpoint age/dispatch reread | maybe-false | defer | The helper checks signed collection/mutation order and expiry; the procedure separately requires a dispatch reread. No numeric maximum age is specified. An approved operational age/dispatch evidence policy and actual dispatch records are needed to establish the claimed stale-operation violation. |
| Blind 10: Custody solution/tests absent | medium | defer | Both Custody projects are absent from the solution and the test project has no tests. They were introduced by the separate existing custody commit 711a70fd94794ef1aea1b91f5524136b0d660468 and have no caller in this exposure work. |
| Edge 1: string repository scope | medium | patch | Reproduced a simple repository substring being allowed by a string-valued scope. Require the existing scope to be an array before exact membership. |
| Edge 2: expiry during verification | medium | patch | The clock is sampled once before sequential SSH checks, so completion can occur after expiry. Recheck freshness at completion against the current clock. |
| Edge 3: non-object affected route map | medium | patch | Same demonstrated uncaught list.get failure as Blind 7; one typed-map guard fixes both outcomes. |
| Edge 4: string Ingress hostname/path arrays | medium | patch | Reproduced substring hostname acceptance and `/admin` passing the `/` catch-all membership test. Validate the existing Ingress array contracts. |
| Edge 5: GET-only token aliases | medium | bad_spec | Reproduced acceptance of an encoded trailing-slash token alias with only GET refusal. The contract now requires GET and POST for every declared closed administrative path. |
| Edge 6: credential-bearing token field names | medium | patch | Direct checks accepted access_token, refresh_token and id_token keys. Extend the existing prohibited-field set under its normalization. |
| Verification 1: false/absent signed production go | medium | patch | Pre-verified mutation test removed the productionGo condition while all 47 tests still passed. Add correctly signed negative evidence reaching that exact gate. |
| Verification 2: failed signed OIDC result | medium | patch | Pre-verified mutation test removed the result=pass condition while all 47 tests still passed. Add signed failed pre/post checks with valid prerequisite byte bindings. |

| Corrected Blind 1: unprobed alternate Keycloak hostname | medium | patch | The existing signed Ingress/routes can name another public host on an approved Keycloak route while admin_result checks only the primary host. Bind denial coverage to every concrete hostname on those approved routes using the existing snapshot fields. |
| Corrected Blind 2: reader out-of-scope denial | maybe-false | defer | The stated reader policy requires push/delete denial; out-of-scope read policy is not specified as a reader permission field. Inspect the approved credential/read-scope policy and protected negative probes to establish whether broader reads violate that policy before adding a new mandatory field. |
| Corrected Blind 3: extra permission principal fields | maybe-false | defer | Permission proofs are nested in their consumer/generation context and bind protected evidence hashes; an extra principal field is not part of the current permission schema. Inspect the actual negative-operation evidence and its actor/scope to establish misbinding before changing that schema. |
| Corrected Blind 4: contradictory shared reader/writer grant | medium | patch | A reader and writer with the same principal, same credential reference and overlapping repository scope claim both push denial and successful publication under one generation. Reject that demonstrated contradiction without preventing separately scoped/credentialed operation entries. |
| Corrected Blind 5: writer transfer digest absent | false | reject | Writers intentionally use audited push operations with approved repository, principal, correlation/evidence and successful result; requested/returned digest transfer fields are required for uncached reads. The story's writer acceptance concerns publication permission and retained-delete denial, not verification of a particular published digest. |
| Corrected Blind 6: valid long DNS hostname rejected | medium | patch | hostname() admits DNS names up to 253 characters, while route indexing still uses identifier()'s 128-character limit. Use the hostname validator consistently for route identities. |
| Corrected Blind 7: substituted signature verifier | maybe-false | defer | /bin/true demonstrates the existing dependence on the externally selected retained verifier, just as verification depends on the externally supplied trust root. Determine the independently approved verifier/toolchain identity to establish an actual unapproved substitution; the helper reports its hash and never supplies mutation authority. |
| Corrected Blind 8: nonfinite JSON constants | medium | patch | Python's permissive parser accepts signed NaN/Infinity values outside standard JSON. Reject nonfinite constants and serialization within the existing JSON contract. |
| Corrected Blind 9: unsupported schema version | medium | patch | The tool emits and prepares version-one records but does not reject signed unsupported/malformed version metadata. Require the existing integer schemaVersion=1 at the common record gate. |
| Corrected Blind 10: revoked HMAC snapshot | medium | defer | The separate pre-existing custody component admits Revoked metadata and its internal ComputeTag has no state guard. It has no exposure-helper consumer; track its lifecycle validation with that component rather than editing it in this story. Same root cause as Corrected Edge 4. |
| Corrected Blind 11: HMAC use outside lifetime | medium | defer | The separate custody component's internal ComputeTag checks disposal but not its declared validity interval. Its eventual custody caller/provider must qualify use-time lifetime enforcement; this component predates this exposure change and has no caller here. |
| Corrected Edge 1: unrelated anonymous target | maybe-false | defer | Carried: same location/claim and unchanged target semantics as Blind 3 in the initial pass. Protected authenticated probe evidence behind knownExistingContent/evidenceSha256 is required to settle it; representative consumer pulls alone are insufficient. |
| Corrected Edge 2: recursive signed JSON crashes | medium | patch | Parsing or traversing sufficiently nested signed JSON can raise RecursionError outside the current fixed-error handlers. Refuse it through the existing sanitized input failure path. |
| Corrected Edge 3: approved wildcard ingress rejected | medium | patch | The strengthened Ingress validator admits wildcard patterns, but target matching still uses exact membership. Match approved hosts to valid single-label wildcard patterns while retaining exact resource/DNS/drift and namespace/UID guards. |
| Corrected Edge 4: revoked HMAC snapshot | medium | defer | Same independent custody defect as Corrected Blind 10; one deferred entry carries both reported outcomes. |
| Corrected Verification 1: retained-delete denial regression | medium | patch | Pre-verified mutation removed the writer/replicator retainedDeleteDenied condition while all 72 tests passed. Add signed false/missing measurements for both roles before and after cutover with valid prerequisite bindings. |
| Corrected Verification 2: CLI failure exit regression | medium | patch | Pre-verified mutation returned zero for rejected evidence while all 72 tests passed. Exercise the real check command with signed valid and rejected bundles and assert return codes and fixed report fields. |
| Live Blind/Edge: probe classifier accepts backend 400/405, redirects and errors | medium | patch | Confirmed in `closed()`. Classification is now pure: Traefik not-routed 404, redirect to a closed HTTPS probe, or backend refusal under an approved prefix. Errors are inconclusive, and a 200 positive control plus a public A-record match are required. 232 probes all pass; 11 offline tests cover the rules. |
| Live Blind/Edge: probe set lacks Host variants, /resources traversal, DNS/IPv6 check | medium | patch | Added trailing-dot, uppercase, IP-literal and unknown Host headers, `/resources` traversal aliases, and a DoH A/AAAA check. Measured: all closed, no AAAA. |
| Live Edge: NodePort/hostPort exposure of console/Keycloak | false | reject | Only forgejo-ssh, envoy-gateway and openbao seal-transit are NodePorts; ks-console, Keycloak and Zot are ClusterIP. Traefik owns hostPorts 80/443. |
| Live Blind/Edge: hairpin vantage not independent | maybe-false | defer | No Ingress has source-range annotations, routing is host/path based, and public DNS has a single A record and no AAAA. An off-network run settles it; deferred to the 4.27 `externalPathIndependent` gate. |
| Live Verification: verdict logic untested and not importable | medium | patch | external_probe, keycloak_recovery_check and oidc_smoke now run from `main()`. `test_live.py` has 17 offline tests for the classifier, the recovery evaluation and the closure compare. |
| Live Blind/Edge: recovery check self-reports unmeasured fields; pass ignores named Administrator/tache | medium | patch | `evaluate()` now requires environment isolation (measured from `os.environ`), the public-host block, both realms, `jpiquot` and wrong-secret 401. The transport credential is recorded honestly. Rerun passes. |
| Live Blind: recovery identity is persistent, not a temporary bootstrap admin | false | reject | In the second checkpoint the Administrator selected the `hexalith-recovery` client stored in custody and tested before and after closure. Its later custody move is deferred. |
| Live Blind/Edge: Administrator login not re-proven after closure | medium | patch | Only page loads and the recovery-client admin read were measured after closure. The Administrator's own browser login check is requested at presentation, and the result stays `partial` until it is supplied. |
| Live Blind/Edge: native break-glass not measured; console closed before first recovery check | medium | patch | This is the AC1 open item already disclosed. It needs the Administrator's identity passphrase, and the result records it as an open item (`partial`), not a pass. |
| Live Blind/Edge: unauthorizedPost contains positive 200 checks | low | patch | Split into `positivePost` and `unauthorizedPost` in the sanitized result. |
| Live Blind/Edge: writer least privilege (release workflows use admin API key with delete) | medium | defer | Pre-existing writer key; the approved decision left writers unchanged. Deferred: a dedicated writer plus GitHub secrets. |
| Live Blind: consumer inventory incomplete | false | reject | Cluster-wide Deployment/StatefulSet/DaemonSet/CronJob/Job templates reference the registry only in hexalith-memories, through `registry-credentials`. Local GitHub/Forgejo workflows push with API keys. No sync extension. |
| Live Blind/Edge: anonymous refusal probed in only 3 of 9 repositories | medium | patch | Probed every catalog repository: tags, manifest by tag, HEAD by digest, blob and blob range all return 401; the reader gets 200. |
| Live Blind: kubelet path proven only after cutover (stop condition) | low | reject | containerd sends credentials only after a 401 challenge, so the kubelet cannot authenticate while anonymous read is on. It was proven within minutes of cutover with rollback ready; running pods were unaffected. |
| Live Blind: finalConfigSha256 stale after phase2b/phase3 | false | reject | Each temporary phase was reverted. At 05:34 the live ConfigMap byte-matches the reviewed phase-2 config (`90805228…`) and htpasswd holds only `cluster-reader`; now recorded as `finalVerification`. |
| Live Blind/Edge: GC "garbage collected blobs" counts not captured | false | reject | All 8 events carry `count: 0` in the rotated node logs; the parser records any nonzero count. |
| Live Blind/Edge: eventstore GC failed, so retention is unproven there | medium | patch | The GC result is now `partial` and lists `gcFailedRepositories`. A follow-up confirming the next eventstore GC is deferred. |
| Live Verification/Edge: closure ignores referrers, pagination and list errors | medium | patch | `registry_closure.py` now follows Link pagination, raises on non-200 lists, walks OCI referrers, and adds `--compare`. A referrer-inclusive baseline was recorded. Untagged-only manifests are documented as not enumerable through the distribution API. |
| Live Blind: eventstore deletion beyond approved scope | false | reject | The Administrator selected "Delete it" in the second checkpoint, and EventStore Story 1.20 records the `quarantine-proof-f0a72928…` tag as orphaned/superseded. The index bytes are backed up. |
| Live Blind: tasks ticked [x] though signatures/lock/rehearsal/signed generation were superseded | low | reject | The fix would edit this build's spec. The approved sole-owner decision replaced those ceremonies (retain-all GC model, chat approval); the live results section states this. |
| Live Blind/Edge: status in-review vs sprint in-progress | low | reject | in-review is set by the workflow's review step; sprint sync happens at presentation. |
| Live Blind: results lack prepare.py signed-template fields and admin-path-proof.json | low | reject | This is the signed-record ceremony waived by the sole-owner decision. 4.27 consumes its own fresh signed console-closure record. |
| Live Blind: evidence hashes omit backups; README lacks rollback | low | patch | The hash list now covers `backup/` and the README documents rollback. |
| Live Edge: oci.py robustness (URLError crash, redirect auth forwarding, multi-manifest layout, missing Location) | low | reject | Failures are loud. The local-storage Zot issues same-host relative Locations and no redirects, and the only layouts are single-image ctr exports. Guards would add complexity for cases not met. |
| Live Edge: oidc_smoke crashes on URLError | false | reject | A loud failure before any pass is written is correct behavior. |
| Live Blind: asset count stored in status field | low | patch | `-login-assets` now records the asset status codes. |
| Live Blind: TLS verification disabled in probe | low | reject | kube.hexalith.com intentionally serves Traefik's default certificate after closure. The probe classifies routing, not certificate identity; OIDC smoke verifies TLS for auth.tache.ai. |
| Live Edge: revision-1 ReplicaSets reference `:0.0.0` images absent from registry | medium | defer | Pre-existing since 2026-07-19 (replicas 0); not caused by this story. |
| Presentation check: Administrator console login failed after closure (keycloak-js 3rd-party iframe timeout) | high | patch | The console initializes keycloak-js from the master realm frontend URL (`serverBaseUrl` https://auth.tache.ai), so the pre-closure login had depended on the now-closed public master realm. Set the master realm `frontendUrl` to `http://localhost:38080`; only that attribute changed, and the backup is in custody. The Administrator's post-closure login now works, and recovery, public `tache` OIDC and all 232 external probes were rerun and pass. |

## Local verification-contract implementation handoff — 2026-10-06

The preparation checker and pending templates now implement the review correction: signed decisions bind both native cluster and Keycloak private refusal targets; pre/post records require exactly one measured refusal per surface with matching path identity, hostname, absolute path, HTTP method and collection order. Ingress hostname/path and repository scopes require nonempty valid string arrays, the affected-route map requires an object, and every approved console hostname binds its DNS/route/backend snapshot with an exact union of approved route UIDs. Least-privilege measurements require timestamps within their inventory/result intervals, with post-cutover tests after mutation completion. Every declared Keycloak administrative path and discovered alias requires both GET and POST refusal. The checker rejects normalized access/refresh/ID-token fields and rechecks signed-record expiry at completion. The existing sole-Administrator, isolated recovery, prior exact-hash approval, drift/OIDC/registry gates, GC lock-before-checkpoint and held-lock retained-read sequencing, and exact signed 4.27 handoff remain required.

[Local verification](evidence/epic-4/4-2/20261006t122405z-verification-contract/verification.json) records 72 passing synthetic tests with zero skips, including real local SSH verification for the strengthened schema, console-host bindings, private-target mismatches, stale permissions, GET/POST token aliases, expiry during verification, prohibited token fields, false/absent production go and failed pre/post public OIDC. The simple scalar repository-scope fixture reproduces substring acceptance in the original checker with real detached signatures, then fails the corrected array guard. Final source/test bytes, the verbose test log and a new owner-only immutable private preparation are bound by the sanitized receipt; prior attempts and receipts, including the initial local review-correction draft, retain their original bytes and meaning. All new operational target/proof/signature/acceptance fields remain pending. No remote discovery, credential issuance, route/configuration/grant/DNS mutation, registry cutover or GC occurred. Fresh operational inputs, independent measured qualification/acceptance and the separate exact-attempt production go remain incomplete; story and sprint stay `in-progress`.

## Local review verification — 2026-10-06

The second review's patch findings are resolved: denial covers every concrete hostname bound to the approved affected Keycloak Ingress UIDs, with exact DNS/route/backend bindings and GET/POST checks for every declared closed path. Valid long DNS names and single-label wildcard Ingress rules are supported without relaxing identifier, namespace, UID or drift checks. A shared reader/writer principal and credential cannot claim push denial and successful publication on overlapping repository scopes. Signed input requires integer schema version 1, rejects nonfinite JSON constants and reports excessive nesting through the existing fixed failure report.

[Final local verification](evidence/epic-4/4-2/20261006t124852z-review-verification/verification.json) records 87 passing synthetic tests with zero skips, including real SSH signatures, nested false/missing retained-delete denial for writers and replicators before and after cutover, and actual CLI success/failure exit codes. The parent ran the complete focused suite, all three CLI help commands and the diff check after the implementation agent's targeted checks. A new owner-only immutable private preparation and retained log bind the final source/test/story bytes. Historical attempts and receipts remain unchanged.

All patch findings from both review passes were corrected; refuted claims and carried findings retain their logged verdicts. Ten grouped findings requiring protected operational evidence or work on the pre-existing Custody component are recorded in the [deferred-work ledger](deferred-work.md); none is asserted to be resolved by local tests. Local verification remains unsigned and production-unaccepted, with mutation authorization, operational acceptance and completion false. No remote operation or production mutation occurred. Actual private/recovery qualification, independent external denial/public OIDC evidence, fresh signed baseline and separate production go, complete registry consumer operations and retained-content GC acceptance remain pending. Story and sprint remain `in-progress`; live tasks are unchanged.

## Administrator decision — live execution go, 2026-10-06

After fresh read-only checks, the Administrator adopted all three recommendations in conversation. This is the production go, and it follows the sole-owner policy: a direct chat approval is the authority. Claude runs each phase in order. Every mutated object is backed up to owner-only custody first. Each phase stops and rolls back on a failed check. Raw records stay outside Git and sanitized results are committed. Detached SSH signatures are not required, except that the `console-closure.json` record consumed by the 4.27 executor is signed by the Administrator.

1. **Admin path: browser via port-forward.**
   - Delete `kubesphere-system/kubesphere-console` (UID/resourceVersion preconditions).
   - Limit the Keycloak catch-all Ingress to `/realms/tache` and `/resources`, and delete `keycloak-admin-rate-limit` and `keycloak-master-token-rate-limit`. Keep `keycloak-reset-rate-limit`.
   - Set `KC_HOSTNAME_ADMIN=http://localhost:8080` so the admin console is used through `kubectl port-forward`. If localhost admin login does not qualify, fall back to CLI-only `kcadm` over port-forward.
   - Before route closure: the Administrator logs in privately, an unauthorized private request is refused, and the `tache` OIDC flow passes. Keycloak recovery uses a temporary bootstrap admin created through native cluster access, which is used for a read and then removed.
   - After closure: external probes must be refused or not routed, and the private, recovery and OIDC checks are repeated.
2. **Registry auth: read-only robot.**
   - Add a Zot htpasswd read-only principal. Its credential lives only in an owner-only file and a Kubernetes pull Secret.
   - Switch the `hexalith-memories` consumers to it and prove uncached audited pulls.
   - Then remove `anonymousPolicy` read and prove anonymous catalog/tag/manifest/blob refusal. Existing `jpiquot` OIDC/API-key writes are unchanged.
3. **Retained images and GC: retain all manifests.**
   - Restore the running `memories-access-telemetry@sha256:b3790e08…` image, which currently returns 404, from node1's containerd cache at its exact digest under a retention tag.
   - Investigate the nightly `eventstore` GC failure (`manifest not found`).
   - Configure Zot retention to never delete tagged/untagged manifests or referrers, so GC removes only blobs no manifest references.
   - After a GC run, prove every live and rollback digest pulls from an empty client.

## Live execution results — 2026-10-06/07

Sanitized results: [admin exposure](evidence/epic-4/4-2/20261006t183639z-live-execution/admin-exposure-result.json), [registry auth](evidence/epic-4/4-2/20261006t183639z-live-execution/registry-auth-result.json) and [registry GC](evidence/epic-4/4-2/20261006t183639z-live-execution/registry-gc-result.json). The [hash list](evidence/epic-4/4-2/20261006t183639z-live-execution/evidence-hashes.json) binds the owner-only private records. Each mutation was preceded by a fresh UID/resourceVersion check against the backups, and no drift was found. The reusable checks are in `eng/admin-exposure/live/` and the operating state is documented in `eng/admin-exposure/README.md`.

**Console closure (AC2, KubeSphere retained until 4.27).**
- `kubesphere-system/kubesphere-console` was deleted with UID+resourceVersion preconditions.
- `kube.hexalith.com` now gets Traefik's default certificate and 404 on HTTPS, and 404 on HTTP.
- The loopback `ks-console` port-forward returns 200 before and after.

**Keycloak closure (AC2).**
- The public catch-all now routes only `/realms/tache` and `/resources`, applied with the reviewed patch (SHA-256 `fa2027e3…`). The `/admin` and master-token rate-limit Ingresses were deleted, and `reset-credentials` was kept.
- `KC_HOSTNAME_ADMIN=http://localhost:38080` was applied by rolling restart. The Administrator logged in to the console over the loopback port-forward before closure, and the console and master login page load after closure.
- On the private path, unauthenticated and invalid-token Admin REST requests get 401 and invalid credentials get 400, before and after closure.
- 144 external GET/POST probes over 443 and 80 were refused or not routed. They covered `/admin`, master-realm, token, encoded/case/traversal aliases, `/js`, `/health`, `/metrics` and console paths.
- The public `tache` OIDC smoke passed before, after each Keycloak restart, and after closure. It covers Zot via the Microsoft broker and Forgejo, including login-page assets.

**Recovery (AC1, Keycloak half).**
- The master `hexalith-recovery` service client was created with `kc.sh bootstrap-admin service` from a one-off pod with local cache, without using the Administrator's password.
- In an isolated empty-environment session whose public OIDC is black-holed, it obtained a token over loopback and read the `master`/`tache` realms and `jpiquot` both before and after closure. A wrong secret gets 401.
- **Open:** a fresh native-cluster break-glass read was not measured. It needs the passphrase of the Administrator age/SSH identity for the 4.1 node archive. The 4.26 2026-10-04 independent native proof stands, and nothing in this story touches the API server path.

**Registry (AC4).**
- Inventory: one reader, `cluster-reader` (htpasswd, read-only), in `hexalith-memories/registry-credentials` for all five ServiceAccounts there. Writers are `jpiquot` OIDC/API key for the Administrator and the GitHub release workflows. No replication is configured.
- Anonymous `/v2/`, catalog, tags, manifest (GET and HEAD), blob and blob range now return 401.
- The reader made uncached digest-verified pulls of all live digests, and its push and delete get 403.
- A real kubelet pull of an uncached digest authenticated as `cluster-reader`.
- A real post-cutover release push (`eventstore 3.115.0`) authenticated as `jpiquot@itaneo.com` after a 401 challenge.
- Two images were side-loaded `2.15.2-c1` builds that had never been pushed: the running `memories-access-telemetry@sha256:b3790e08…` and the scaled-to-zero clock `@sha256:50413b71…`. Both were exported byte-for-byte from node1's containerd and pushed at their exact digests as `retained-2.15.2-c1.114e8186` by a temporary single-repository principal, since removed.

**GC (AC5, approved retain-all policy).**
- Retention is `deleteUntagged: false`, `deleteReferrers: false`, `keepTags: [".*"]`, so no manifest, index or referrer is deletable and GC can remove only blobs no manifest references. Under this policy, no registry-wide write lock is needed for preservation.
- Authenticated reachability closure before GC (`ee0b07cb…`) and after the 2026-10-07 02:00 UTC GC (`01784526…`): zero objects lost and zero tags changed. The only differences are the new 3.115.0 release objects.
- The GC run, read from node1's rotated logs, applied the policy 568 times with zero deletions.
- After GC, full uncached pulls of all live, rollback and clock digests and of the latest eventstore index (with its children) passed.
- The broken `eventstore` `quarantine-proof-f0a72928…` index, whose two children were already missing, made the nightly eventstore GC fail. It was backed up and deleted by digest through a temporary eventstore-only principal, since removed. `eventstore` now has 203 intact tags.

**Signatures.** Under the sole-owner decision, the three results are sanitized and committed without detached signatures. The 4.27 `console-closure.json` must name that attempt's ID and plan hash and be fresh. It is generated at 4.27 plan time by rerunning `live/external_probe.py` and `live/oidc_smoke.py`, and the Administrator signs it in `hexalith-retirement`.

**Remaining follow-ups.**
- Fresh native break-glass read (needs the identity passphrase).
- Remove the public DNS record for `kube.hexalith.com`.
- Confirm the next nightly GC completes for eventstore.
- Bring the registry's `kubectl apply -k` source and the Keycloak deployment source up to date with the live configuration, so a re-apply cannot reopen anonymous read or revert `KC_HOSTNAME_ADMIN`.
- Move the `hexalith-recovery` secret into long-term secret custody.

## Live review corrections — 2026-10-07

The three-layer review's patch findings were applied, and every result was regenerated from re-measured data.

- **External probe.** `external_probe.py` now classifies with a strict rule: a probe counts as closed only for Traefik's own not-routed 404, an HTTP redirect to a closed HTTPS probe, or a backend refusal under the approved `/realms/tache` and `/resources` prefixes. Errors are inconclusive. The rerun also requires a 200 positive control and a public A-record match with no AAAA. It added Host-header variants and `/resources` traversal aliases: all 232 probes are closed, 216 of them not routed.
- **Recovery check.** `keycloak_recovery_check.py` now measures environment isolation and requires both realms, `jpiquot` and wrong-secret 401. The rerun passes.
- **Anonymous refusal.** It was re-proven across all 9 repositories.
- **Final registry state.** The live Zot config byte-matches the reviewed config (`90805228…`), and only `cluster-reader` remains.
- **Closure tooling.** `registry_closure.py` walks referrers, follows pagination, raises on list errors, and has `--compare`. The referrer-inclusive baseline (`c9775c03…`) has nothing missing. Compared with the post-GC closure, the only difference is the deliberately deleted eventstore index.
- **Tests.** `live/test_live.py` has 17 offline tests for the verdict logic.

**Status of the results.** The admin result is `partial`. Two items are open: the native break-glass read (needs the Administrator's identity passphrase) and the Administrator's own browser login after closure. The GC result is `partial` until eventstore's next GC completes. Five follow-ups were added to `deferred-work.md`: writer least privilege, source drift, independent vantage, the pre-existing `0.0.0` ReplicaSets, and DNS/recovery-secret custody together with the eventstore GC follow-up.

## Presentation correction and closure decision — 2026-10-07

The Administrator's own browser login after closure exposed a gap that the earlier page-load checks missed. The admin console takes its login and iframe URLs from the master realm's frontend URL, which was still the public `auth.tache.ai`.

- **Fix.** The master realm attribute `frontendUrl` is now `http://localhost:38080`, applied through the recovery client with a full-realm backup.
  - The master issuer is now `http://localhost:38080/realms/master`; `tache` is unchanged.
  - No master-realm workload consumer exists. The `keycloak-admin-api` client credentials sit unused in a Secret and remain usable over the private path.
- **Verification.** The Administrator confirmed login after closure. Recovery, public `tache` OIDC and the 232-probe external check all pass again.
- **AC1 decision.** The Administrator accepted the 2026-10-04 Story 4.26 independent native-access proof in place of a fresh native break-glass read. That read needs the identity passphrase, and nothing here touches the API server path.

**Final result.**
- `admin-exposure-result.json` is `pass`, with the recorded waiver.
- `registry-auth-result.json` is `pass`.
- `registry-gc-result.json` is `partial` only because eventstore's retention runs at the next nightly GC (deferred follow-up).
- Also noted: the master realm has a second user, `qdassivignon@itaneo.com`, who is outside this story's scope; review it against the sole-Administrator policy.


## Local patch continuation — 2026-10-07

LP-P1 through LP-P8 are implemented and verified. The preparation checker rejects contradictory reader/destination-replicator grants, native Secret payloads and private evidence under any enclosing Git worktree. Newly checked signed anonymous catalog/tag/manifest/blob probes require explicit `method: GET`. Tests specify mandatory Keycloak paths and registry inventory categories independently of production definitions, and exercise trust-root/verifier drift during otherwise successful real SSH verification. The live port-forward examples select the approved native context and kubeconfig.

[Local patch verification](evidence/epic-4/4-2/20261007t073929z-local-patch-verification/verification.json) records 102 passing preparation tests and 17 passing offline live tests, zero skips, all three CLI help checks and the diff check. Isolated removal of the mandatory master-token path, human-reader category and trust/verifier drift guard makes each new regression fail as expected. Parent inspection found the patch diff consistent with all eight requirements and confirmed all six receipt source hashes before this tracking update. A new immutable owner-only private preparation and retained logs accompany the receipt. The 16 historical committed evidence files retain their original hashes; prior approvals, receipts and live measurements retain their meaning.

The eight patch action items above are complete; the earlier split-1 disposition records its historical state. The Administrator-path task is complete under the already recorded native-access waiver and confirmed post-closure browser login. Existing live administration and registry-auth results remain `pass`. Registry GC remains `partial` for `eventstore`; this local verification supplies no new production acceptance. Source synchronization, DNS/recovery custody, writer least privilege, independent vantage and protected-evidence reviews remain in the deferred-work ledger.

Story and sprint remain `in-progress`. No remote operation or production mutation was performed. The build implementation step prohibits remote operations and requires every acceptance criterion to be satisfied before advancing to full workflow review; the outstanding GC acceptance prevents that transition. Split 2 and this continuation still require the full workflow review once the remaining acceptance is resolved.

## Scheduled EventStore GC confirmation — 2026-10-07

The Administrator instructed **“do all this yourself”**, authorizing live read-only GC confirmation and its scheduled collection. [Preparation](evidence/epic-4/4-2/20261007t093420z-gc-confirmation/preparation.json) records the expected native cluster, a Ready registry, and the unchanged reviewed Zot configuration (`90805228cf4ac16752d3bb1ca15b47b92f8c24f1a572b5275f1e54c9eecb0317`). Fresh authenticated enumeration exactly matches the preserved referrer-inclusive closure (`c9775c03792d95a56518fa855309ec12178c2022c2efd6f8b54bb9b5458af812`): EventStore has 203 tags and 560 reachable objects; all nine repositories have zero missing objects. No successful EventStore GC after the broken-index cleanup is yet observed.

The read-only collector passed failed/stale/missing-start GC verdict checks, sensitive-header redaction checks, streaming digest-match/mismatch checks, and a real uncached EventStore index read with matching authenticated Zot audit evidence. Per-request audit markers avoid depending on equal workstation/node clocks. Owner-only code, inputs and projected logs remain outside Git; historical attempts and receipts are unchanged.

The enabled persistent system timer `hexalith-4-2-gc-confirmation-20261007t093420z.timer` starts collection on **2026-10-08 at 01:55 UTC / 03:55 Europe/Paris**, before the unchanged 02:00–05:00 UTC GC window. It watches until 06:00 UTC, requires a complete successful post-cleanup EventStore run, compares all repository closures, verifies SHA-256 bytes for every reachable EventStore object and objects in the previously qualified live/rollback repositories, correlates every transfer with the authenticated reader's audit entry, and revalidates configuration/cluster/Pod/image/readiness. It writes a new `registry-gc-confirmation.json` and appends the measured outcome here on success; failure or timeout writes a separate `registry-gc-confirmation-incomplete.json`. The host must be available for execution; the persistent timer catches a missed invocation after restart.

GC confirmation remains pending and story/sprint remain `in-progress`. No registry policy, credential, workload or manual GC trigger was changed. Full workflow review remains separate from this operational confirmation.


## EventStore GC confirmation — 2026-10-08

[GC confirmation](evidence/epic-4/4-2/20261007t093420z-gc-confirmation/registry-gc-confirmation.json) records a successful post-cleanup EventStore GC, unchanged approved retention configuration, no lost retained objects or changed existing tag bindings, and 1475 uncached, SHA-256-verified authenticated transfers with matched Zot audit records. This resolves the deferred next-GC confirmation. Historical partial results are preserved. Story remains `in-progress` pending full workflow review; no production mutation was performed.

## Acceptance evidence reconciliation — 2026-12-01

The October administration and registry-authentication summaries record 232 closed probes, passing public OIDC smoke checks, and anonymous registry refusal across nine repositories. The native break-glass waiver and the approved decision to retain existing registry writers apply to this evidence. The October 8 EventStore GC confirmation matches the recorded cluster and Zot configuration and closes the earlier GC follow-up.

[Story 4.27's accepted retirement receipt](evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json) passed the committed checksum checks and SSH signature verification against the recorded Administrator key fingerprint. It binds the independent public console denial and authenticated postflight results. The [controllers and services phase](evidence/epic-4/4-27/s427-exec-20261130t140940z/retirement-phase-13-controllers-and-services.json) records deletion of the console Deployment and Service. Story 4.2's October result records deletion of the public console Ingress.

The removed-console acceptance criterion also requires the public DNS route to be absent. The November retirement evidence recorded public request denial at the legacy hostname. The Administrator's DNS confirmation below supplies the remaining evidence for that criterion.

Offline verification passed 102 preparation tests, 17 live-check unit tests, all three preparation CLI help checks, and the story-scoped diff check.

The Administrator confirmed removal of the public DNS record for `kube.hexalith.com` on 2026-12-01. At 06:14:08 UTC, Google Public DNS and Cloudflare each returned DNSSEC-validated `NXDOMAIN` with no answers for both A and AAAA. The DNS result and the signed retirement receipt satisfy the removed-console acceptance criterion. [Google Public DNS](https://dns.google/resolve?name=kube.hexalith.com&type=A) · [Cloudflare](https://cloudflare-dns.com/dns-query?name=kube.hexalith.com&type=AAAA)

### Resumed Review Triage Log

The three review layers examined Story 4.2's preparation and live tooling, tracking, and committed evidence from the original baseline. The late review corrections apply to subsequent runs. The historical receipts retain their original bytes and scope.

| Finding | Verdict | Disposition and evidence |
| --- | --- | --- |
| B1 independent Keycloak vantage | maybe-false | Defer. The October full path suite used a LAN hairpin. The accepted November receipt binds independent console denial and records sampled master-realm denial. Full off-network Keycloak path evidence would settle any remaining source-specific routing question. |
| B2 Keycloak TLS verification | medium | Patch. Keycloak previously accepted an unauthenticated peer response. Verify the configured Keycloak TLS identity and retain direct console routing diagnosis under the former host. |
| B3 route attribution for alias refusal | maybe-false | Carried LP-F4. Effective ingress and backend routing evidence is needed to determine which component produced the observed refusals. |
| B4 credentialed public OIDC login | maybe-false | Defer. The approved smoke establishes routing and login initiation. Login or token-exchange failure remains unverified without a successful credentialed return to each application. |
| B5 recovery isolation scope | maybe-false | Defer. The collector reports its process environment, blocked lookup, and operator-opened tunnel. Inspect protected recovery-session evidence to establish whether other ordinary credential paths were available. The approved native waiver still applies. |
| B6 missing object comparison | medium | Patch. A failed blob HEAD could preserve the digest set and pass comparison. Check missing entries on both sides. |
| B7 referrer pagination | medium | Patch. The referrer endpoint can emit a continuation. Follow its pages using the same collector as tags and catalog. [OCI Distribution Specification](https://github.com/opencontainers/distribution-spec/blob/main/spec.md#listing-referrers) |
| B8 retained repository identity | maybe-false | Defer. The optional signed checker measures a digest set. The reviewed live collection establishes repository-scoped retention. Check the protected retained-source and per-repository transfers before drawing an operational conclusion from the signed checker's schema. |
| B9 credential forwarding | high | Patch. The client previously attached Basic authorization to server-supplied absolute destinations. Restrict direct and redirected requests to the configured registry origin. |
| B10 command failure exit status | medium | Patch. The commands passed JSON failure verdicts through a successful process exit. Use exit code 1 on failed collection or comparison. |
| B11 stale post-retirement runbook | medium | Patch. The runbook listed the retired console Service and pending DNS work. Update its private access and public verification instructions. |
| B12 authoritative deployment source drift | medium | Carried deferral. The pre-existing authoritative registry and Keycloak deployment sources are maintained separately. Their owners must reconcile the live configuration before reapplying them. |
| E1 registry redirect or absolute target | high | Patch with B9. Cross-origin request and redirect tests verify credential confinement. |
| E2 recovery redirect | high | Patch. Recovery calls previously allowed redirects that could carry a privileged bearer header. Disable redirects and proxy routing in the loopback recovery client. |
| E3 unverified probe peer | medium | Patch with B2. Require valid TLS for the Keycloak peer. Console-only routing diagnostics still allow its default certificate. |
| E4 DNS removal and address drift | medium | Patch. The removed console failed the old DNS gate. Accept explicit `NXDOMAIN` with no answers for the retired host while requiring known addresses for routed hosts. Address mismatches and resolver failures still fail. |
| E5 administrative alias routing | maybe-false | Carried LP-F4 with B3. The protected effective-routing evidence must confirm the refusing component for each actual alias. |
| E6 redirect data in reports | medium | Patch. Retain the expected-redirect comparison as a boolean and omit raw Location headers from the evidence projection. |
| E7 token exchange and application callback | maybe-false | Defer with B4. A separate credentialed application sign-in establishes those steps. |
| E8 ordinary credentials in recovery session | maybe-false | Defer with B5. Filesystem credential isolation requires protected session evidence beyond the process-local measurement. |
| E9 failed live command verdict | medium | Patch with B10. The normal comparison command is tested for exit code 1. |
| E10 unavailable retained content | medium | Patch with B6. An incomplete inventory on either side now fails comparison even when the expected digest remains listed. |
| E11 later referrer page | medium | Patch with B7. A scripted collection proves discovery of an artifact available only through the referrers continuation. |
| E12 list loop and shape errors | medium | Patch. Detect repeated page URLs and invalid list structures before they can hang or silently truncate collection. |
| E13 substitute manifest bytes | medium | Patch. Verify digest-addressed manifest bytes during collection and report a mismatch as missing evidence. |
| E14 private refusal and missing route | medium | Patch. A reachable private administration path must refuse the unauthorized client. Real SSH-signed regressions cover DNS and ingress failures before and after closure. |
| E15 repeated Zot principal with distinct credentials | maybe-false | Defer. The signed preparation contract permits distinct credentials. The effective Zot policy and credential scope would establish a contradictory grant for an actual shared principal. |
| E16 digest shared between repositories | maybe-false | Defer with B8. Protected per-repository retained references and authenticated audit operations would establish an actual coverage gap. |
| E17 writable custody ancestor | maybe-false | Carried trust and verifier provenance deferral. The observed paths have owner-only leaf custody and drift checks. Inspect the approved custody ancestry and verifier provenance to establish an exposed replacement path. |
| V1 signed identity test gap | medium | Patch. Separate SSH-signed CLI tests exercise mismatched attempt and cluster identities. |
| V2 report gates absent from probe tests | medium | Patch. Collector tests independently fail DNS and the Keycloak positive control and pass the DNS-removed state. |
| V3 comparison fixtures bypass enumeration | medium | Patch. Normal collection tests exercise tag pages, referrer pages, and digest mismatch. |
| V4 unchecked public OIDC report verdict | medium | Patch. A scripted application smoke requires the Microsoft handoff and fails on a refused callback route. |
| V5 untested recovery isolation measurement | medium | Patch. Test report generation with ordinary public OIDC reachable and with the measured block in force. |
| V6 missing blob still passes | medium | Patch with B6. Regress the unchanged digest and tag comparison with a missing blob. |
| V7 post-removal DNS false failure | medium | Patch with E4. A resolver failure and a dangling alias remain inconclusive. |
| V8 Zot direct login accepted in place of broker | medium | Patch. The approved Zot flow requires a successful Microsoft broker handoff and a routed callback. |

Review verification passed 105 preparation tests and 27 live-check unit tests with zero skips, all three preparation CLI help checks, and the scoped Git diff check. The committed Story 4.2 evidence and signed retirement receipt match the pre-review bytes. The local tests cover the updated collectors and signed checker. The operational closeout uses the accepted October registry and administration results, the October 8 GC confirmation, the signed November retirement result, and the December DNS verification.

### Review Findings — Group 1 (Live Tooling & README, 2026-12-01)

Review scope: Group 1 (`eng/admin-exposure/live/*`, `eng/admin-exposure/README.md`) from `baseline_commit` `904e0f18736575d0605d08da6252b33bd0202224` to `HEAD` (7 files, +1,028 / -0 lines). All four review layers (`blind-hunter`, `edge-case-hunter`, `verification-gap`, `acceptance-auditor`) completed. Remaining groups for follow-up runs: Group 2 (`eng/admin-exposure/prepare.py`, `eng/admin-exposure/test_prepare.py`) and Group 3 (`4-2-*.md`, `evidence/epic-4/4-2/*`).

- [x] [Review][Patch] **G1-D1 — Keep process-local public-OIDC block active across the full recovery sequence and label scope honestly** [eng/admin-exposure/live/keycloak_recovery_check.py:41-58, 69-82; eng/admin-exposure/README.md:126] — **high** (`acceptance-auditor+blind-hunter+edge-case-hunter`; resolved via Option 2). Wrap the blocked-lookup probe and recovery auth/admin calls (lines 69–81) in a single context manager keeping `socket.getaddrinfo` blocked for `auth.tache.ai` throughout the recovery sequence, record `"publicOidcBlockScope": "process-local"`, and document that external OS/network isolation remains outside this script.
- [x] [Review][Patch] **G1-D2 — Disallow 400 and GET/tache 405 from `approved-prefix-backend-refusal` in `external_probe.py`** [eng/admin-exposure/live/external_probe.py:18-22, 42-45, 75; eng/admin-exposure/README.md:145] — **high** (`acceptance-auditor+blind-hunter+edge-case-hunter`; resolved via Option 2). Accept `approved-prefix-backend-refusal` only for `404` under `/realms/tache` or `/resources` (non-JSON body) and `POST 405` strictly under `/resources`; classify `400` and `GET 405` (or any `/realms/tache` `405`) as `open` so normalized master-token responses never pass as closed.
- [x] [Review][Patch] **G1-D3 — Require `NXDOMAIN` with no answers unconditionally for retired `CONSOLE_HOST`** [eng/admin-exposure/live/external_probe.py:97-101; eng/admin-exposure/live/test_live.py:139] — **medium** (`acceptance-auditor+blind-hunter`; resolved via Option 1). Return `status == {"A": 3, "AAAA": 3} and not any(answers["hasAnswer"].values())` directly for `CONSOLE_HOST` without falling through to accept a live `A` record, and update `test_live.py:139` to expect `False` for a live console `A` record.
- [x] [Review][Patch] **G1-D4 — Add OCI referrer traversal to `oci.Client.pull` and document closure/pull split in `README.md`** [eng/admin-exposure/live/oci.py:73-93; eng/admin-exposure/README.md:137-138] — **medium** (`acceptance-auditor+blind-hunter`; resolved via Option 2). Query `/v2/{repo}/referrers/{dig}` (with pagination and cycle guard) in `oci.Client.pull()` so pulling any tagged or untagged digest verifies manifests, index children, configs/layers, and referrers by SHA-256; keep `registry_closure.py` as fast `HEAD`-only tag snapshot/compare and note the split in `README.md`.
- [x] [Review][Patch] **G1-D5 — Support optional `blob_digest` in `oci.Client.probe`** [eng/admin-exposure/live/oci.py:95-99; eng/admin-exposure/live/test_live.py] — **medium** (`acceptance-auditor+blind-hunter`; resolved via Option 1). Extend `Client.probe(self, repo, ref, blob_digest=None)` to also probe `GET /v2/{repo}/blobs/{blob_digest}` and include `"blob"` when provided, with offline unit test coverage.
- [x] [Review][Patch] **G1-D6 — Add optional `--public-ip` and `--vantage` CLI arguments to `external_probe.py` and `oidc_smoke.py`** [eng/admin-exposure/live/external_probe.py:7, 116; eng/admin-exposure/live/oidc_smoke.py:8, 99] — **medium** (`blind-hunter`; resolved via Option 1). Add optional `argparse` flags (`--public-ip`, `--vantage`) defaulting to the current values while keeping `main(out_path, ...)` backward-compatible.

- [x] [Review][Patch] **G1-P1 — Add master-realm OIDC discovery and JWKS paths to `external_probe.py`** [eng/admin-exposure/live/external_probe.py:14-23] — **medium** (`acceptance-auditor+blind-hunter`). Add `/realms/master/.well-known/openid-configuration` and `/realms/master/protocol/openid-connect/certs` to `PATHS[KEYCLOAK_HOST]` per `README.md:56` and `prepare.py` `ADMIN_PATHS`.
- [x] [Review][Patch] **G1-P2 — Bind `keycloak_recovery_check.py` usage port-forward command to native context/kubeconfig** [eng/admin-exposure/live/keycloak_recovery_check.py:3] — **medium** (`acceptance-auditor`). Include `--context "$NATIVE_CONTEXT" --kubeconfig "$NATIVE_KUBECONFIG"` per LP-P7 and `README.md:121`.
- [x] [Review][Patch] **G1-P3 — Handle network and malformed JSON errors in `external_probe.public_dns`** [eng/admin-exposure/live/external_probe.py:84-94] — **medium** (`blind-hunter+edge-case-hunter`). Catch network/HTTP/JSON/key/type errors and handle `Answer: null` so failures write an inconclusive/failed report and exit 1.
- [x] [Review][Patch] **G1-P4 — Cap `resp.read()` in `external_probe.req`** [eng/admin-exposure/live/external_probe.py:75] — **low** (`blind-hunter`). Read at most `len(TRAEFIK_NOT_ROUTED) + 1` bytes instead of unbounded `resp.read()`.
- [x] [Review][Patch] **G1-P5 — Check HTTPS GET counterpart on HTTP 301/302 redirects of POST probes** [eng/admin-exposure/live/external_probe.py:39-41] — **medium** (`edge-case-hunter`). HTTP 301/302 converts POST to GET on redirect; verify the HTTPS GET verdict is closed before classifying as `redirect-to-closed-https`.
- [x] [Review][Patch] **G1-P6 — Handle non-JSON or malformed 200 payloads in `keycloak_recovery_check.main`** [eng/admin-exposure/live/keycloak_recovery_check.py:73-80] — **medium** (`blind-hunter+edge-case-hunter`). Safely parse JSON and validate dict/list shapes so unexpected 200 responses still write the failed report and exit 1.
- [x] [Review][Patch] **G1-P7 — Complete `env -i` invocation in `README.md`** [eng/admin-exposure/README.md:126] — **low** (`blind-hunter`). Include `PATH=/usr/bin:/bin` and positional arguments for `live/keycloak_recovery_check.py` under `env -i`.
- [x] [Review][Patch] **G1-P8 — Validate digest format, verify blob SHA-256, and close file handles in `oci.Client.push_layout`** [eng/admin-exposure/live/oci.py:45-57] — **medium** (`blind-hunter+edge-case-hunter`). Use `with open(...)`, validate `^sha256:[0-9a-f]{64}$` before joining `layout/blobs/...`, and verify blob SHA-256 before uploading.
- [x] [Review][Patch] **G1-P9 — Replace `assert` manifest digest check in `oci.Client.push_layout`** [eng/admin-exposure/live/oci.py:49] — **medium** (`blind-hunter+edge-case-hunter+verification-gap`). Replace `assert` (stripped under `python3 -O`) with an explicit conditional failure return.
- [x] [Review][Patch] **G1-P10 — Fail cleanly when `202` upload start omits `Location` header in `oci.Client.push_layout`** [eng/admin-exposure/live/oci.py:62] — **medium** (`blind-hunter+edge-case-hunter`). Check `h.get("Location")` and fail instead of letting `urljoin(..., None)` PUT to `/v2/{repo}/blobs/uploads/`.
- [x] [Review][Patch] **G1-P11 — Harden `oci.Client.pull` against cycles, `null` lists, non-JSON 200, non-`sha256:` digest refs, and failed-blob counting** [eng/admin-exposure/live/oci.py:73-93] — **medium** (`blind-hunter+edge-case-hunter`). Track visited refs, reject non-`sha256:` `:` digest refs, handle non-JSON and `null` lists, and only increment `blobs`/`bytes` on verified blobs.
- [x] [Review][Patch] **G1-P12 — Reject `user` with `password=None` in `oci.Client.__init__`** [eng/admin-exposure/live/oci.py:28] — **low** (`blind-hunter+edge-case-hunter`). Raise `ValueError` instead of encoding literal `"None"` as the Basic Auth password.
- [x] [Review][Patch] **G1-P13 — Disable environment proxies in `oci.Client` opener** [eng/admin-exposure/live/oci.py:27] — **medium** (`blind-hunter`). Pass `urllib.request.ProxyHandler({})` so `HTTP_PROXY`/`HTTPS_PROXY` cannot intercept Basic-auth requests.
- [x] [Review][Patch] **G1-P14 — Decline malformed/non-HTTP redirect targets cleanly in `oci.RegistryRedirect`** [eng/admin-exposure/live/oci.py:17-20] — **medium** (`edge-case-hunter`). Catch `ValueError` from `origin(newurl)` and return `None` instead of crashing `Client.call()`.
- [x] [Review][Patch] **G1-P15 — Close HTTP and `HTTPError` response streams in live clients** [eng/admin-exposure/live/oci.py:42; eng/admin-exposure/live/keycloak_recovery_check.py:36; eng/admin-exposure/live/oidc_smoke.py:20-23, 94-96] — **low** (`blind-hunter`). Use `with` context managers on opened responses and `HTTPError` objects.
- [x] [Review][Patch] **G1-P16 — Catch network/timeout/TLS errors in `oidc_smoke.py`** [eng/admin-exposure/live/oidc_smoke.py:18-23, 93-96] — **medium** (`blind-hunter+edge-case-hunter`). Catch `Exception` in `get()` and the invalid-login POST so network/TLS errors write the failed report and exit 1.
- [x] [Review][Patch] **G1-P17 — Handle malformed discovery/JWKS payloads and record actual queried fallback URLs in `oidc_smoke.py`** [eng/admin-exposure/live/oidc_smoke.py:47-52] — **medium** (`blind-hunter+edge-case-hunter`). Safely parse JSON, guard `null` `jwks_uri`/`token_endpoint`/`keys`, and record the actual queried fallback URL on discovery failure.
- [x] [Review][Patch] **G1-P18 — Validate origins, form attribute order, protocol-relative assets, and relative `action` URLs in `oidc_smoke.py`** [eng/admin-exposure/live/oidc_smoke.py:49-52, 60, 81-95] — **medium** (`blind-hunter+edge-case-hunter`). Restrict `jwks_uri`, `token_endpoint`, `loc`, and resolved `action` (`urljoin`) to `https://auth.tache.ai/` (and `loc` to `base + "/protocol/openid-connect/auth"`), parse `<form>` attributes regardless of order, and exclude protocol-relative `//` asset URLs.
- [x] [Review][Patch] **G1-P19 — Disable environment proxies in `oidc_smoke.opener`** [eng/admin-exposure/live/oidc_smoke.py:16] — **medium** (`blind-hunter`). Pass `urllib.request.ProxyHandler({})` so `HTTPS_PROXY` cannot bypass `via_public_ip` socket pinning.
- [x] [Review][Patch] **G1-P20 — Require Forgejo to follow direct-login flow in `oidc_smoke.py`** [eng/admin-exposure/live/oidc_smoke.py:67-79] — **low** (`blind-hunter`). Fail Forgejo instead of taking the broker branch if Forgejo unexpectedly redirects to `/broker/`.
- [x] [Review][Patch] **G1-P21 — Expand `oidc_smoke.strip` to redact OAuth codes and token parameters** [eng/admin-exposure/live/oidc_smoke.py:25-26] — **medium** (`blind-hunter`). Redact `code`, `access_token`, `id_token`, `refresh_token`, and `token` (case-insensitively at query boundaries) in addition to existing parameters.
- [x] [Review][Patch] **G1-P22 — Fail closed on empty catalog or empty baseline closures in `registry_closure.py`** [eng/admin-exposure/live/registry_closure.py:86-96, 109-113] — **medium** (`blind-hunter`). Require non-empty `closure` in `main()` and non-empty `before["repositories"]` in `compare()` so empty catalogs/closures cannot vacuously pass.
- [x] [Review][Patch] **G1-P23 — Support RFC 8288 multiple `Link` headers and unquoted/parameterized `rel=next` in `registry_closure.paged`** [eng/admin-exposure/live/registry_closure.py:39-40] — **medium** (`blind-hunter+edge-case-hunter`). Read `h.get_all("Link")` when available and match RFC 8288 `rel=next` / `rel="next"` with optional intermediate parameters.
- [x] [Review][Patch] **G1-P24 — Harden `registry_closure.py` against non-JSON, `null` lists, off-origin/network worker errors, non-`sha256:` digests, OCI 1.0 `blobs`, and unsorted `missing`** [eng/admin-exposure/live/registry_closure.py:27-80] — **medium** (`blind-hunter+edge-case-hunter`). Catch network/`ValueError`/`JSONDecodeError` in `paged()`/`walk()`, reject non-`sha256:` digest refs, include OCI 1.0 `blobs`, handle `null` lists, and sort `missing` for deterministic `closureSha256`.
- [x] [Review][Patch] **G1-P25 — Report removed tags whose `before` digest was `None` in `registry_closure.compare`** [eng/admin-exposure/live/registry_closure.py:90] — **low** (`edge-case-hunter`). Use `t not in at or at[t] != bt[t]` for `tagsChanged`.
- [x] [Review][Patch] **G1-P26 — Write live evidence JSON files with owner-only `0600` permissions** [eng/admin-exposure/live/external_probe.py:120; eng/admin-exposure/live/keycloak_recovery_check.py:83; eng/admin-exposure/live/oidc_smoke.py:101; eng/admin-exposure/live/registry_closure.py:115] — **medium** (`blind-hunter`). Write reports via `os.open(..., 0o600)` and `os.fchmod(fd, 0o600)` per `README.md:9, 96`.
- [x] [Review][Patch] **G1-P27 — Make `eng/admin-exposure/live/` discoverable by top-level `unittest discover`** [eng/admin-exposure/live/__init__.py] — **low** (`blind-hunter`). Add `eng/admin-exposure/live/__init__.py` so `python3 -m unittest discover -s eng/admin-exposure -p 'test_*.py'` (`README.md:15`) runs both preparation and live suites.
- [x] [Review][Patch] **G1-P28 — Add offline unit tests for `oci.Client.pull` and `oci.Client.push_layout`** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap+blind-hunter`). Cover manifest/blob SHA-256 verification, child failure propagation, and `push_layout` upload and `Docker-Content-Digest` checks.
- [x] [Review][Patch] **G1-P29 — Add offline unit tests for `registry_closure.repo_closure` index children, blob `HEAD`s, and non-200 list/referrer failures** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap`). Cover OCI index child traversal, config/layer blob 200 and 404 `HEAD` checks, and non-200 tag/referrer list failures.
- [x] [Review][Patch] **G1-P30 — Add offline unit tests for `external_probe.public_dns` DoH parsing** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap+blind-hunter`). Mock `urllib.request.urlopen` with DoH JSON payloads including `Status: 3` with a `type: 5` CNAME in `Answer` and verify `dns_matches()`.
- [x] [Review][Patch] **G1-P31 — Add offline unit tests for `external_probe.main` failing probes and HTTP-to-HTTPS redirect wiring** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap`). Verify open/inconclusive probes set `pass: False` and port-80 redirects consult port-443 verdicts through `main()`.
- [x] [Review][Patch] **G1-P32 — Add offline unit tests for `oidc_smoke.strip` redaction and Forgejo/discovery failure branches** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap+blind-hunter`). Verify URL parameter redaction in reports and Forgejo form/asset/invalid-login failure verdicts.
- [x] [Review][Patch] **G1-P33 — Add offline unit tests for `keycloak_recovery_check.main` non-isolated environment and real `call()`/`OPENER` in `public_oidc_blocked()`** [eng/admin-exposure/live/test_live.py] — **medium** (`verification-gap`). Verify extra env vars fail `environmentIsolated`/`pass` and exercise `public_oidc_blocked()` with real `call()`/`OPENER` including `HTTPS_PROXY` set.

#### Group 1 implementation verification

All 39 Group 1 action items are implemented. The live checks fail on an empty or incomplete registry comparison, ambiguous administrative responses, missing DNS evidence, and malformed recovery or OIDC responses. Recovery reports identify the public-OIDC block as process-local. Registry pulls verify SHA-256 across manifests, blobs and paginated referrers. Live report files use mode `0600`.

Offline verification passed 105 preparation tests and 53 live-tool tests with zero skips. The 53 live-tool tests also passed under `python3 -O`. Five CLI help checks and the Git diff check passed. The committed operational evidence matched the pre-implementation bytes, and the retained KubeSphere retirement receipt passed its checksum and signature checks against the recorded Administrator fingerprint. These checks cover the tool changes and retained evidence. No live probes or production mutations were run during this continuation.

#### Rejected (Group 1)

- **external_probe.py:110 `HOST_VARIANTS` own/no-SNI sweep** (`blind-hunter`, `low`): `sni=KEYCLOAK_HOST` intentionally tests SNI-vs-Host mismatch on Keycloak's verified TLS listener and `CONSOLE_HOST` is already probed with its own SNI at line 109; adding an extra multi-SNI/IP-literal sweep adds branching complexity for a low-likelihood edge case.
- **external_probe.py:101 rejecting `hasAnswer` on `Status=0`** (`blind-hunter`, `false`): Valid CNAME chains legitimately populate `Answer` with type-5 CNAME records on `Status=0` alongside `A` (and empty `AAAA`), so rejecting `hasAnswer` on `Status=0` would fail valid routed domains.
- **oci.py:46, 52 multi-arch index / configless artifact support in `push_layout`** (`blind-hunter+edge-case-hunter`, `low`): `push_layout` is a single-manifest layout helper with no in-repo callers that fails loudly with `KeyError` on unsupported layouts; adding recursive multi-arch upload adds substantial complexity without a demonstrated caller.
- **oci.py:30 unused `full=False` parameter in `Client.call`** (`blind-hunter`, `false`): Dead default parameter causes no functional harm or behavioral divergence for any caller.
- **oidc_smoke.py:97 `"kc-form-login" in body` check on invalid-login POST** (`blind-hunter`, `false`): `NoRedirect` is installed on `aop`, so a successful login returns HTTP `302` rather than `200`; an HTTP `200` returning `kc-form-login` confirms login did not authenticate (including across locales).
- **registry_closure.py:66 adding failed/404 blobs to `objs`** (`blind-hunter`, `false`): Non-200 blobs are recorded in `missing` at line 67, which fails both `main()` (line 113) and `compare()` on either side (lines 92–96), verified by `test_missing_blob_fails_even_when_digest_and_tag_are_still_listed`.

### Build review triage — 2026-12-01

The blind, edge-case and verification-gap reviewers examined the Story 4.2 diff from `904e0f18736575d0605d08da6252b33bd0202224`, including the preparation checker, live collectors, tracking and retained evidence.

| Finding | Verdict | Disposition and evidence |
| --- | --- | --- |
| B1 failed or incomplete comparison input | medium | Patch. The comparison used object and tag differences only. An explicit failed verdict or a missing inventory field could still produce a successful comparison. The compare command also accepts structurally valid legacy inputs without a collection verdict. |
| B2 empty JSON manifest | medium | Patch. An empty object could pass as a manifest with no descriptors. Require a supported descriptor shape in both collectors. |
| B3 continuation can change registry endpoint | medium | Patch. The origin guard permitted a different repository on the same origin. Keep continuations bound to the initial listing path. |
| B4 blob responses buffered in memory | maybe-false | Defer with E9. The helper buffers each layer and permission-probe body. Measurements of large individual responses and the runner memory budget would establish a failure in supported use. |
| B5 report path can overwrite credential input | high | Patch. The credential file is read before the report path is opened, so choosing the same path can overwrite custody. Refuse aliases before collecting and replace completed reports atomically. |
| B6 serialized Secret annotation | high | Patch. Native Secret metadata can carry the full applied payload in `kubectl.kubernetes.io/last-applied-configuration`. Signed regressions verify refusal for direct, nested and list-item forms. |
| B7 query encoding and fragment redaction | medium | Patch. Encoded sensitive names and fragment data survived the original URL projection. Redact decoded sensitive names and omit fragments. |
| B8 wrong-realm discovery and empty JWK | medium | Patch. Same-origin discovery could advertise other paths and `keys: [{}]` could pass. Require the approved realm's endpoint paths and a key type. The token smoke retains its approved routing check. |
| B9 Forgejo same-origin form action | medium | Patch. A same-origin form can point outside the tache login action. The prior finding about the invalid-login form marker is carried with its existing rejection. |
| B10 configurable hostname and alias inventory | maybe-false | Carried LP-F4. The live collector covers the approved topology. Current effective-routing evidence would establish an additional actual target, and the signed checker supports concrete alternate hostnames. |
| B11 historical GC sequence and signatures | low | Reject. This changes the story text only. The recorded Administrator decisions describe the retain-all exception and signature scope. |
| B12 durable DNS observation | maybe-false | Defer. The story records the Administrator's timestamped confirmation. The resolver links return current responses. The original sanitized resolver projection would establish a durable observation. |
| B13 temporary tracker status mismatch | false | Reject. The build workflow sets the story to `in-review` during review and synchronizes sprint tracking at presentation. |
| E1 catch-all bound to the secondary hostname | medium | Patch. The previous UID membership check accepted a catch-all serving only an alternate host. A signed regression binds the catch-all to the primary hostname's route inventory. |
| E2 empty manifest shape | medium | Patch with B2. Both collectors shared the permissive manifest-object parser. |
| E3 malformed next relation | medium | Patch with B3. An unusable declared continuation could otherwise end a partial inventory as a success. |
| E4 redirected listing base URL | maybe-false | Defer. Evidence that the approved Zot listing redirects to a different path and emits a relative continuation would establish the issue. Continuation requests now stay within the approved listing path. |
| E5 same-origin cross-realm discovery | medium | Patch with B8. The smoke check now covers the exact tache cert and token routes. |
| E6 percent-encoded OAuth parameter names | medium | Patch with B7. Decode names for redaction before projecting the URL. |
| E7 JSON POST 405 under `/resources/` | maybe-false | Carried LP-F4. The approved closure rule accepts POST 405 strictly beneath `/resources/`. Effective routing evidence is needed to show that an actual response represents administrative routing. |
| E8 missing empty repository | medium | Patch with B1. A removed empty repository had no lost tag or object to trigger the comparison failure. |
| E9 unbounded pull buffering | maybe-false | Defer with B4. The original full-body reads were preserved in the later traversal work. Size and runner evidence would establish the operational risk. |
| E10 failed write can destroy prior report | medium | Patch with B5. Output truncation occurred before serialization. Publish a complete owner-only report in one replacement. |
| V1 mandatory live endpoint coverage | medium | Patch. Removing the admin console endpoint left all 53 live tests passing. Assert independent required probe tuples through report generation. |
| V2 wire-level JSON refusal coverage | medium | Patch. Forcing `jsonResponse` false left all 53 live tests passing. Exercise response metadata through the actual probe and classifier. |
| V3 credential attachment coverage | medium | Patch. Removing Basic authorization from outgoing requests left all 53 live tests passing. Exercise the same-origin request at the opener boundary. |
| V4 report symlink refusal coverage | medium | Patch with B5. Removing `O_NOFOLLOW` left all 53 live tests passing. Verify that a linked output is refused and its target preserved. |
| V5 scheduling in tuple CI | medium | Defer. Both suites already run through the documented local entry point. Adding this operational suite to recurring tuple CI is separate pipeline work. |

#### Final build verification

All patches from the three review layers were applied. Offline verification passed 168 tests with zero skips, including 106 tests for the preparation checker and 62 tests for the live tools. The 62 live-tool tests also passed under `python3 -O`. The five CLI help checks and Git diff check passed. The Story 4.2 evidence and signed Story 4.27 retirement receipt matched their committed bytes. The local verification used synthetic fixtures and the retained operational records. Deferred review items are recorded in [the deferred-work ledger](deferred-work.md#deferred-from-story-42-build-review-2026-12-01).

### Review Findings — Group 2 (Preparation Checker & Tests, 2026-12-01)

Review scope: Group 2 (`eng/admin-exposure/prepare.py`, `eng/admin-exposure/test_prepare.py`) from `baseline_commit` `904e0f18736575d0605d08da6252b33bd0202224` to `HEAD` (`79bf3d95`, 2 files, +2,568 lines). All four review layers (`blind-hunter`, `edge-case-hunter`, `verification-gap`, `acceptance-auditor`) completed. Remaining groups for follow-up runs: Group 3 (`4-2-*.md`, `evidence/epic-4/4-2/*`) and Group 1 optional re-review (`eng/admin-exposure/live/*`, `eng/admin-exposure/README.md`).

- [x] [Review][Patch] **G2-D1 — Expand `target_baseline()` across all phases, probe all resolved console hosts, and enforce single declared registry host** [eng/admin-exposure/prepare.py:306-343, 518-532, 648-654] — **medium** (`acceptance-auditor+blind-hunter+edge-case-hunter`; resolved via Option 1). Remove the `keycloak`-only guard on concrete hostname expansion in `target_baseline()`, resolve `console` probe hosts via `target_baseline('console', current, decisions)` in `admin_result()`, and reject undeclared sibling concrete hostnames on approved `registry-*` Ingresses/routes without changing the `anonymousProbes` schema.
- [x] [Review][Patch] **G2-D2 — Require at least one `reader` consumer in `registry_inventory()`** [eng/admin-exposure/prepare.py:605-618, 630-661] — **medium** (`blind-hunter`; resolved via Option 1). Require `any(v['role'] == 'reader' for v in consumers.values())` in `registry_inventory()` so writer-only inventories cannot pass `registry-auth` with zero authenticated reader pulls, with a negative regression test.

- [x] [Review][Patch] **G2-P1 — Reject `'..'` parent traversal in `private_path()`** [eng/admin-exposure/prepare.py:67-80, 239-244] — **high** (`blind-hunter+edge-case-hunter`). `Path(path).absolute()` preserves unnormalized `..` segments; reproduced live that `nonexistent/../other-git-repo/custody` bypasses symlink, `.git`, and owner-only checks and writes private evidence into a Git worktree or world-readable directory. Reject `'..' in Path(path).parts` before path-custody checks and add regression tests.
- [x] [Review][Patch] **G2-P2 — Bound GC `writeReplicationLock` acquisition and release by approval and approved cutover window** [eng/admin-exposure/prepare.py:368-371, 714-722, 821-822, 834-836] — **medium** (`acceptance-auditor+blind-hunter`). `writeReplicationLock.acquiredAt` is unbounded below by `decisions.capturedAt` and `cutoverWindowStart`, and `releasedAt` is unbounded above by `cutoverWindowEnd`. Enforce `decisions.capturedAt <= lock.acquiredAt` and `cutoverWindowStart <= lock.acquiredAt <= lock.releasedAt < cutoverWindowEnd` with signed regressions.
- [x] [Review][Patch] **G2-P3 — Fix GC rehearsal timestamp check contradicting the prior-rehearsal lifecycle** [eng/admin-exposure/prepare.py:380-385, 708] — **medium** (`blind-hunter`). `prior_approval()` requires `rehearsal.capturedAt <= decisions.capturedAt`, while `gc_result()` calls `in_record_time(rehearsal, result, before=gcStartedAt)` forcing `result.observationStartedAt <= rehearsal.capturedAt`, which rejects valid post-approval GC results unless `result.observationStartedAt` is backdated. Validate `timestamp(rehearsal.get('capturedAt')) <= timestamp(result.get('gcStartedAt'))` (and `<= timestamp(result.get('capturedAt'))`) in `gc_result()` while keeping `prior_approval()`'s `<= decisions.capturedAt`, and add a signed regression.
- [x] [Review][Patch] **G2-P4 — Enforce post-mutation timestamp on `removedConsoleObjects`** [eng/admin-exposure/prepare.py:526-530] — **medium** (`acceptance-auditor+blind-hunter+edge-case-hunter`). `admin_result()` checks `removedConsoleObjects` booleans and `evidenceSha256` without calling `in_record_time(removed, result, after=finished)`, unlike every other post-change proof. Require `in_record_time(removed, result, after=finished)` and update/add signed regressions.
- [x] [Review][Patch] **G2-P5 — Tighten OCI repository regex to reject `..`, `//`, `.`, and trailing `/`** [eng/admin-exposure/prepare.py:567-568, 613-614, 650-652] — **medium** (`blind-hunter+edge-case-hunter`). Replace `[a-z0-9][a-z0-9._/-]*` with the OCI Distribution Spec repository-name pattern across `audited_operation()`, `registry_inventory()`, and `registry_result()`, with negative regressions.
- [x] [Review][Patch] **G2-P6 — Enforce lowercase DNS hostnames and valid wildcard/non-IP rules** [eng/admin-exposure/prepare.py:110-113, 275-280, 301-303] — **medium** (`blind-hunter+edge-case-hunter`). Require lowercase DNS labels (`[a-z0-9]`), reject all-numeric final labels (IPv4 literals), enforce `len(v) <= 253` before stripping `*.`, and require at least two labels after `*.`, with negative regressions.
- [x] [Review][Patch] **G2-P7 — Validate `args.ssh_keygen` before reading bytes in `check_bundle()`** [eng/admin-exposure/prepare.py:762-763, 782] — **medium** (`edge-case-hunter`). `check_bundle()` calls `file_digest(args.ssh_keygen)` before checking `is_absolute()`, `is_file()`, and `os.access(..., os.X_OK)`, leaking hashes of relative paths into `signatureVerifierSha256` and hanging/OOMing on FIFOs or device files. Share verifier-path validation before `file_digest()` and add regressions.
- [x] [Review][Patch] **G2-P8 — Validate `record.get('operator')` in `check_bundle()` common input gate** [eng/admin-exposure/prepare.py:792-800] — **medium** (`blind-hunter`). `templates()` emits `operator` per Story 4.2, but `check_bundle()` never validates `identifier(record.get('operator'))`. Enforce it alongside `sourceClusterUid` and `attemptId` with a signed regression.
- [x] [Review][Patch] **G2-P9 — Verify `route['ingressUids']` reference `Ingress` resources in `validate_snapshot()`** [eng/admin-exposure/prepare.py:283-286] — **low** (`blind-hunter+edge-case-hunter`). Add `resources[v]['kind'] == 'Ingress'` in `validate_snapshot()` alongside line 295's `Service` check so non-target routes cannot bind non-Ingress UIDs.
- [x] [Review][Patch] **G2-P10 — Validate `probe['method'] in HTTP_METHODS` in `admin_result()`** [eng/admin-exposure/prepare.py:515-516] — **low** (`blind-hunter`). Require `probe['method'] in HTTP_METHODS` (matching `privateAdministrationTargets` at line 433) so empty or invalid method strings fail `'probe-target-missing'`.
- [x] [Review][Patch] **G2-P11 — Expand `FORBIDDEN_FIELDS` with common credential keys and precompute normalized set** [eng/admin-exposure/prepare.py:31-33, 140-142] — **low** (`blind-hunter`). Add `secret`, `privatekey`, `apikey`, `htpasswd`, `kubeconfig`, `registrycredentials`, `bearertoken`, `sessiontoken`, `proxyauthorization`, and `dockerconfigjson` to `FORBIDDEN_FIELDS` and precompute the normalized `frozenset` once at module load.
- [x] [Review][Patch] **G2-P12 — Add positive and negative tests for external `not-routed` denial probes** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap`). Cover valid external `not-routed` (`status` in `None`, `404`, `410`; `decisionBy` in `dns`, `ingress`, `firewall`) and invalid `decisionBy`/status rejections at `prepare.py:409-410`.
- [x] [Review][Patch] **G2-P13 — Add negative tests for console external probe coverage and `consoleMode` consistency** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap`). Cover missing `'/'`, `'/login'`, replacement hostname, non-`GET` method, and `result['consoleMode'] != decisions['consoleMode']` at `prepare.py:522-525`.
- [x] [Review][Patch] **G2-P14 — Add negative tests for registry cutover window, credential-custody binding, and baseline-to-inventory generation match** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap+blind-hunter`). Cover `registryCredentialOwner`, `credentialRotationPolicySha256`, `cutoverWindowStart`/`cutoverWindowEnd` on checkpoint and operation intervals, and `baseline['registryGeneration'] != inventory['generation']` at `prepare.py:819-824, 834-836`.
- [x] [Review][Patch] **G2-P15 — Add negative tests for OCI reachability orphan objects, `referrerEnumerationComplete`, and retained-source / `gcPolicySha256` bindings** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap+blind-hunter`). Cover unreachable closure objects, `referrerEnumerationComplete: false`, and `retainedSourceSha256`/`retainedDigestSourceSha256` and `gcPolicySha256` mismatches at `prepare.py:680-687, 697-699`.
- [x] [Review][Patch] **G2-P16 — Add negative tests for post-GC `blobTransferred` on `config` and `layer` objects** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap`). Cover `blobTransferred: false` and omitted `blobTransferred` for `config`/`layer` post-GC operations at `prepare.py:579, 736-737`.
- [x] [Review][Patch] **G2-P17 — Add negative tests for `forMutation`, `observedImmediatelyBeforeMutation`, `approvedBy`, `hexalith-upgrade-evidence`, and duplicate resource/OCI object gates** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap+blind-hunter`). Cover `prepare.py:245, 273, 397, 676, 809, 811`.
- [x] [Review][Patch] **G2-P18 — Add `prepare` CLI subprocess tests covering default `--project-root` and non-leaking refusal handler** [eng/admin-exposure/test_prepare.py] — **medium** (`verification-gap+blind-hunter`). Exercise `prepare.py prepare` via CLI against the real repo checkout (`prepare.py:857-879`) and verify refused invocations exit 1 with the fixed refusal message and no traceback or value leakage.

- [x] [Review][Defer] **G2-F1 — Verify whether Zot audit correlation IDs are strictly per-operation before banning `auditCorrelationId` reuse** [eng/admin-exposure/prepare.py:561-583, 655-661, 723-741] — deferred: `maybe-false` (`medium` if confirmed; `blind-hunter`). Inspect the actual Zot audit log format and collector output to determine whether a multi-object authenticated pull session legitimately shares one `auditCorrelationId` or whether each pre-cutover, post-cutover, and per-object post-GC operation always carries a distinct correlation ID.

#### Group 2 implementation verification

Completed G2-D1, G2-D2, and G2-P1 through G2-P18 in the [preparation checker](../../eng/admin-exposure/prepare.py) and [offline tests](../../eng/admin-exposure/test_prepare.py). The [runbook](../../eng/admin-exposure/README.md) records the signed-input requirements. The patch verification covers the preparation checker and its regression suite. Group 3 remains a separate review of the story and retained evidence.

Final offline verification passed 197 tests under standard and optimized Python, with zero skips in each run. The suite includes 135 preparation tests with synthetic records and real SSH signature verification, and 62 live-tool tests using fixtures. One signed-fixture failure in an earlier parallel run cleared on a sequential rerun and did not recur in final verification. The three preparation CLI help checks and Git diff check passed. The Story 4.2 evidence and Story 4.27 retirement receipt matched their committed bytes, and the retirement receipt's checksum manifest passed. G2-F1 remains deferred pending protected Zot audit evidence. Additional follow-ups are in the [deferred-work ledger](deferred-work.md#deferred-from-story-42-group-2-follow-up-review-2026-12-01).

#### Group 2 follow-up review triage

The blind, edge-case and verification-gap layers reviewed the changes from `2fb7672e5568d8031a50e462ae0e38b9e8f7ecf6`, the commit that recorded the Group 2 findings. Story 4.2's original baseline spans unrelated repository history and remains recorded in frontmatter.

| Finding | Verdict | Route and evidence |
| --- | --- | --- |
| B1. Separate Ingress UID pointing to the same backend | medium | Defer. A signed inventory can contain another Ingress to the same Service that is outside the affected UID set. Expanding approval by common backend is a separate scope decision because shared Services may have independently approved public routes. |
| B2. Extra console route path | medium | Defer. The checker requires the approved GET probes for `/` and `/login`. A concrete additional path can appear in the signed snapshot without a matching probe. Any expanded gate needs a coverage rule that accounts for Ingress path match types. |
| B3. Hostname-to-Ingress mismatch on an unrelated route | low | Defer. The consistency check applies to the selected phase routes. Extending it to unrelated snapshot entries is a pre-existing validation gap. |
| B4. DNS attribution for HTTP refusal | low | Patch. Exercise representative non-routing status and source combinations. The original matrix would require future validators to accept a DNS-attributed HTTP response. Existing verifier behavior is tracked separately. |
| B5. Uncovered credential field names | high | Patch. Cover `X-API-Key`, `client-key-data`, `secretAccessKey`, and the dotted Kubernetes `.dockerconfigjson` form in the signed-field guard. |
| B6. Post-GC verification and lock release share a timestamp | medium | Defer. The existing lock check accepts equality. Strict proof of ordering requires a precision or event-order contract for the measured records. |
| B7. Approval does not bind rehearsal time directly | medium | Defer. Approval binds the rehearsal evidence hash and the checker enforces the prior-approval ordering from the result's timestamp. The original timestamp would need to be verified against the source record or covered in the approval schema itself. |
| B8. Readerless GC regression | medium | Patch with V2. The signed regression tests registry authentication alone even though the required reader gate also protects GC. |
| B9. Common timing rule omits the prior rehearsal | low | Patch. The GC rehearsal can precede the result observation interval. Identify that exception where the runbook describes signed timing. |
| E1. Registry wildcard permits possible additional hostnames | maybe-false | Defer. The approved check rejects extra inventoried concrete hostnames. Effective DNS and controller evidence for an additional hostname would establish reachable exposure through a wildcard rule. |
| E2. Anonymous target unbound to audited operation | medium | Defer. The existing check relies on the signed `knownExistingContent` assertion and evidence hash. Exact tag, manifest and blob bindings require proof fields for each target. |
| E3. Numeric DNS inputs | low | Reject. Carried from Group 2. Python accepts JSON integers and booleans as addresses. The collector supplies textual addresses. |
| E4. Dotted Kubernetes registry credential field | high | Patch with B5. The dotted field falls outside the normalized set and native Secret shape detection when it is projected as a detached field. |
| E5. Verifier file changes between validation and hashing | medium | Defer. Path validation precedes each read but does not bind the read and execution to one file descriptor. Closing this pre-existing race would change the verifier's file handling. |
| V1. Executable-permission drift regression | medium | Patch. Removing the post-verification path validity check left all 196 tests green. Cover loss of execute permission after the final signature verification. |
| V2. Registry reader regression for GC | medium | Patch. Moving the reader gate to the registry-auth result left all 196 tests green. Exercise an otherwise complete source-replication-only GC proof. |
| V3. Operator attribution across the signed bundle | medium | Patch. Checking `operator` only in result files left all 196 tests green. Exercise signed inputs of every console record type. |

#### Rejected (Group 2)

- **Reader `leastPrivilege` omits `outOfScopeDenied`** (`blind-hunter`, `false`): Story 4.2 (line 61) and `README.md:75, 82` explicitly scope reader least-privilege to push/delete denial (`pushDenied`, `deleteDenied`), reserving `outOfScopeDenied` for writers and replicators.
- **Float HTTP status codes (`404.0`/`401.0`) in `refused()` and `registry_result()`** (`blind-hunter+edge-case-hunter`, `low`): Confirmed (`404.0`/`401.0` match Python `in` equality), but real HTTP collectors emit integer status codes; adding extra `type(...) is int` guards for this unlikely malformed-JSON case adds complexity for negligible everyday benefit.
- **Extra non-digest strings in `excludedObjectDigests`** (`blind-hunter`, `low`): `objects <= set(excludedObjectDigests)` still verifies every retained digest is excluded; adding an element-format guard for unlikely malformed strings yields negligible benefit.
- **Unvalidated `principal` in `signed_input()`** (`blind-hunter+edge-case-hunter`, `false`): Verified with `ssh-keygen -Y verify` that `-I` consumes `''`, `'   '`, `'-V'`, and `'--help'` as identity values and exits 255 (`unverified-evidence-signature`); `argparse` always supplies `str` on the CLI and no external Python callers exist.
- **`check_bundle()` line 838 echoing untrusted stdlib `ValueError` text** (`blind-hunter`, `false`): Every stdlib call inside lines 806–836 that can raise `ValueError` (`datetime.fromisoformat` at L87, `ipaddress.ip_address` at L289) is already wrapped into fixed strings, and non-finite JSON constants are rejected at L752/769 before `canonical()`.
- **`check_bundle()` recording `hashes[name]` before L793–800 common-gate checks** (`blind-hunter`, `false`): Validly signed bytes that subsequently fail freshness or classification still fail `check_bundle()` cleanly without leaking values or breaking any caller or contract.
- **`main()` printing `'Preparation refused: ...'` on `check` errors** (`blind-hunter`, `false`): Every I/O, signature, schema, and freshness path inside `check_bundle()` (`prepare.py:777-852`) is caught internally and returned in `result['failures']`; `check` cannot reach lines 877–879 (short of broken stdout).
- **`route['dnsAnswers']` accepting JSON booleans or integers via `ipaddress.ip_address`** (`edge-case-hunter+verification-gap`, `low`; consistent with Split 1 `B9`): Confirmed (`ip_address(True)` -> `0.0.0.1`), but native DNS collectors emit textual IP strings; adding an extra string-type guard for this unlikely malformed-JSON case adds negligible everyday benefit.
- **Unhashable `kind` in `reachability()` raising `TypeError`** (`edge-case-hunter`, `false`): `check_bundle()` catches `(ValueError, KeyError, TypeError)` at line 837 and reports fixed `'incomplete-evidence-schema'`; no external Python callers invoke `reachability()` directly.
- **Unhashable element in `excludedObjectDigests` raising `TypeError`** (`edge-case-hunter`, `false`): `check_bundle()` catches `TypeError` at line 837 and reports `'incomplete-evidence-schema'`; no external Python callers exist.
- **Unhashable `consumerId` in `postGcOperations` raising `TypeError`** (`edge-case-hunter`, `false`): `check_bundle()` catches `TypeError` at line 837 and reports `'incomplete-evidence-schema'`; no external Python callers exist.
- **Uncaught `RuntimeError` from `Path.home()` when `HOME` unset and UID missing from `/etc/passwd`** (`edge-case-hunter`, `low`): Requires both unset `HOME` and an unmapped UID with no `/etc/passwd` entry; unlikely in everyday use and requires an extra exception guard.
- **Direct caller passing non-string `attempt_id` to `prepare()` raising `TypeError`** (`edge-case-hunter`, `false`): CLI `argparse` always supplies `str`; no external Python callers exist, and loud failure on wrong direct argument types is not a defect.
