- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md`
  summary: Restore the completed `stepsCompleted` markers in the Epic plan.
  evidence: Both review lenses found that concurrent `/pushall` commit `63af0c72` changed the completed marker list to `[]`, which can make planning automation treat the artifact as unvalidated.
  status: superseded (2026-11-24)
  resolution: The canonical epics.md frontmatter already contains all four completed planning steps.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md`
  summary: Reconcile the accepted Kubernetes 1.34 staging risk with the requirement to upgrade before staging exists.
  evidence: Pre-existing `epics.md` AR-64 permits staging on 1.34 after 2026-10-27 while Story 4.1 requires a supported minor before staging; one sequence must become authoritative.
  status: superseded (2026-11-24)
  resolution: The October 1 decision withdrew the waiver. AR-64, the PRD addendum, architecture and Platform sequencing all make the supported upgrade a prerequisite for staging.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md`
  summary: Make recovery-job credential cleanup fail safe on abnormal executor termination.
  evidence: Concurrent AR-28 text promises destruction or revocation at job end but does not define a short lease or out-of-band finalizer for a crashed or killed job.
  status: done 2026-11-24
  resolution: AD-7 and AR-28 require independently enforced leases and fencing. Stories 6.8 and 8.9 require executor-kill controls at commissioning.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md`
  summary: Assign every unlisted Kubernetes object kind to exactly one release tier.
  evidence: Concurrent AR-32 text requires a unique tier but does not classify RBAC, ServiceAccounts, CRDs, PDBs or admission objects, allowing ownership and rollback behavior to diverge.
  status: done 2026-11-24
  resolution: AR-32 and the architecture spine now assign RBAC, ServiceAccounts, CRDs, PDBs, admission resources and unlisted objects to one writer and tier.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md`
  summary: Add router-level coverage for the canonical Tenants workspace URLs.
  evidence: Existing tests verify aliases or render `TenantsWorkspace` directly; neither `/tenants/tenants` nor `/tenants/workspace-users` is routed through the production assembly, so the generic landing-page catch-all can win unnoticed.
  status: superseded (2026-11-24)
  resolution: The pinned Tenants revision 465f0b36afeeb880c4b66144547a127e5bc57208 already routes both canonical URLs through the production assembly in TenantsWorkspaceTests.ConsumerLifecycle.cs.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md`
  summary: Make Story 4.1's mutation gate also verify the Administrator-signed, passing Story 4.0 `validation.json`, not only `backup-gate.json` and the three proofs.
  evidence: Story 4.0 signs `backup-gate.json` before `validation.json` exists, and Story 4.1's gate item 2 plus the 4.0 evidence contract check only the gate and proofs, so a failed validation blocks the upgrade only through the sprint-status `done` flag (review finding B3, 2026-10-01).
  status: resolved
  resolution: Story 4.1 now requires signed passing fresh final validation with exact gate/manifest/policy/recovery-ID bindings independently of sprint status. Its preparation tool always closes mutation authorization, and operational attempt 20261001t075120z-backup-verified directly verifies those bindings/signatures and retains signed gate-validation.json; see evidence/epic-4/4-1/20261001t075120z-backup-verified/summary.md. Remaining hop gates are still closed.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md`
  summary: Give the CloudNativePG barman-cloud plugin a credential scoped to the `keycloak/` prefix instead of the general recovery writer key.
  evidence: Secret `keycloak/recovery-writer-s3` holds the writer key inside the source workload's namespace, so that workload can add new latest versions under `openbao/`, `memories/` and `evidence/`; object lock keeps existing versions immutable and `validate.py` would fail on a forged latest record, but it is an avoidable tamper and denial path (review finding B15b, 2026-10-01).
  triage: skipped 2026-11-24 (blocked). Completing the item requires an approved production storage policy, a new provider credential and rotation of the live CloudNativePG Secret. No running-state change is part of this source batch.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md`
  summary: Complete the renumbering note in `implementation-readiness.md` and pin the superseded 2026-09-28 report by commit.
  evidence: The note says two renumberings apply, but the same sprint-status diff also shifts 5.9→5.10, 5.10→5.11 and 8.16→8.19 and retitles 6.19, 6.20 and 6.22; the "carried forward unchanged" lists point to an overwritten report with no commit hash (review finding B19, 2026-10-01).
  status: done 2026-11-24
  resolution: The September 29 readiness note maps the moved and retitled stories and pins the September 28 report to its full Git revision.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md`
  summary: Remove two rehearsal assumptions from the retained final-run tooling before the next backup proof run.
  evidence: Fresh run 20261001t061620z required a source-pre-derived memories/census.json input because mem.py manifest reads it while final-run-order.sh does not create it. proofs.py also emitted an OpenBao isolatedTargetIdentity.abortedAttempt note despite no aborted target in that fresh run. The input was supplied from the real census without changing retained tool checksums; a signed final-run-observations.json supplement clarifies the descriptive note and binds the original signed records. See evidence/epic-4/4-0/20261001t061620z/summary.md.
  triage: skipped 2026-11-24 (blocked). The private retained tooling still contains both assumptions. A new custody-approved and checksum-bound successor is required. The signed historical attempt cannot serve as a source rollout.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Restore the explicit requirement for accepted Story 4.2 exposure closure and Story 4.3 runner relocation before staging in the generated Epic 4 agent context.
  evidence: Review E13 verified that refreshing `epic-4-context.md` removed the previous explicit staging gate and the replacement dependency sequence omits it; upstream approved requirements retain both controls. Deferred because the workflow routes agent-context edits to deferred work.
  status: superseded (2026-11-24)
  resolution: The current Epic 4 context already names accepted 4.2 and 4.3 as staging foundation prerequisites.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Restore the Story 4.1 post-upgrade evidence, Story 4.3 runner relocation/namespace removal/no-cluster-access, registry immutability/per-environment credential, staging profile-template and Traefik/Gateway requirements dropped from the regenerated `epic-4-context.md` (review loop 2, G45).
  evidence: The baseline diff removes those bullets from `epic-4-context.md` while `epics.md` still requires them; the fix edits agent context, which the review workflow defers.
  status: done 2026-11-24
  resolution: Epic 4 context now names post-upgrade workload evidence, runner removal and refusals, digest immutability, staging template reuse, and Traefik resource ownership.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Prove that the rehearsal fixture's internal Docker network cannot reach the Docker bridge/host or other source addresses (node InternalIP, etcd advertise address) besides the probed endpoint host (review loop 2, G46).
  evidence: Unverified, medium if true. `rehearse.py` probes only the source endpoint host and 1.1.1.1:443. Settle by probing the bridge gateway and every source address from inside a fresh fixture and recording the address and failure mode.
  triage: skipped 2026-11-24 (blocked). The source census does not supply a current complete set of node and etcd advertise addresses. Exact bridge and source isolation requires a fresh bound topology and fixture observation.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Track the Administrator's host-access remediation actions recorded in private custody (review loop 3, G51).
  evidence: Review B41 found the actions listed only in prose. Their specifics are held in private custody: `passage-07.age` of attempt `20261003t103215z-custody-redaction` (ciphertext SHA-256 `5c5732fe3e8b45fe01d9bcf19eaee382905acae8800bdbb9187335536eba7cab`; criterion 5 remains unmet). Deferred because the underlying conditions predate this story and remediation is an Administrator decision.
  triage: skipped 2026-11-24 (blocked). The retained remediation actions are in restricted custody and their disposition requires the Administrator.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Record a critical path and fallback for leaving Kubernetes 1.34 before its 2026-10-27 end of life (review loop 3, G53).
  evidence: All eight 4.26 criteria are open and 4.27 has not started, and nothing records a critical path or fallback. Deferred because the schedule belongs to Story 4.1, which predates this story.
  status: superseded (2026-11-24)
  resolution: The October 27 deadline has passed. The accepted migration handoff and 4.1 record the supported path with independent native access and staging delayed until acceptance.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Restore off-cluster record storage, the distinct staging promotion-stop state, separate-writer off-site replication and signed release records dropped from the regenerated `epic-4-context.md` (review loop 3, G55).
  evidence: Review B46 found these dropped beyond G45's list while the upstream planning artifacts still require them. Deferred because the fix edits agent context, which the review workflow defers.
  status: superseded (2026-11-24)
  resolution: The current Epic 4 context already names the off-cluster CAS store, independent staging stop, off-site replica with separate writer and writer-signature verification.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Check whether any production API group serves a resource only in a non-preferred version, which `collect()` would miss (review loop 3, G71).
  evidence: Unverified, medium if true. `collect()` lists each group's preferred version and adds non-preferred versions only for CRDs. Settle by comparing per-version discovery on production.
  triage: skipped 2026-11-24 (blocked). The historical preferred-version census cannot establish current per-version resource availability. An authorized fresh production discovery capture is required.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Configure the EventStore host's advertised request body limit through Kestrel options during host construction.
  evidence: G87; Program.cs resolves raw KestrelServerOptions with GetService in its ApplicationStarted callback, with no raw service registration, so the nullable assignment skips the one-megabyte limit. This file belongs to separate earlier platform commits.
  status: done 2026-11-24
  resolution: Program configures the one-megabyte Kestrel default before startup and returns HTTP 413 at the Production request boundary. Protected Dapr actor callbacks retain the larger bounded envelope limit.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Reject out-of-range or fractional actorRevision values in the real platform identity admission provider.
  evidence: G88; PlatformIdentityGatewayAdmission.AdmitAsync uses JsonElement.GetInt64 after resolving an active actor, but FormatException is absent from its rejection catch filter, allowing malformed numeric revisions to escape as server errors. The identity provider is separate earlier platform work.
  status: done 2026-11-24
  resolution: The registered gateway refuses non-integer and overflowing revisions without reaching provenance or signing. Three numeric cases execute against the production provider.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Add executing admission tests for the real registered platform identity gateway provider.
  evidence: G89; verification-layer symbol/import searches found no test invoking PlatformIdentityGatewayAdmission.AdmitAsync. Enrollment/login and mocked controller denial tests cannot detect source allowlist, actor revision or operator provenance regressions in that separate identity workstream.
  status: done 2026-11-24
  resolution: The Identity suite resolves the production gateway from a scoped service provider and verifies allowed and denied write cases, including exact signed evidence.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Assign an owner for artifact signature and image SBOM/scanning verification of the Rancher/K3s management deployment.
  evidence: G103, from the 2026-10-04 code review of the fix commit `0e602ad..dc9a6ab`. `eng/cluster-management/RANCHER.md:35` defers "artifact signatures and comprehensive image SBOM/scanning" to "later deployment hardening", but neither the 4.28 story nor this ledger owns them. The spec follow-through still requires signature evidence. Medium: a 4.28 installation could proceed without authenticity checks.
  status: done 2026-11-24
  resolution: The Administrator owns the exact-artifact authenticity and image SBOM and scan gate in the Rancher runbook and Story 4.28 acceptance criteria.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Restore a buildable default package-reference dependency lane for the pre-existing Platform identity project (G106).
  evidence: Blind B86 and an independent root `dotnet build Hexalith.Platform.slnx --no-restore` both fail with 26 missing identity/security type errors. Directory.Build.props defaults UseHexalithProjectReferences=false, while the published Gateway 3.110.0 dependency lacks the consumed APIs. The project and dependency setup predate this resumed qualification run; fix in the separate identity workstream.
  status: superseded (2026-11-24)
  resolution: The current Release package-reference build compiles the Identity project, tests and EventStore host against the current EventStore packages. The separate Builds 6.6.2 AttemptStore issue has its own entry.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Make the pre-existing global-login alias test assert real registry lookup aliases (G107).
  evidence: Verification-gap V38 found SameVerifiedLoginAcrossTenantClaims_UsesOneGlobalActorAndNeverEnrolls returns one registry entry for Arg.Any<string>() and compares those predetermined actor IDs. Tenant-dependent alias derivation therefore evades its assertions; use an alias-bound registry response and verify different-login denial in the identity workstream. This test predates the resumed qualification run.
  status: done 2026-11-24
  resolution: The registry double answers only the expected digest. The test verifies both tenant claims use that alias, a different login is denied, and no mutation occurs.

## Deferred from: code review of spec-4-26-qualify-rancher-and-the-management-migration.md (2026-10-04)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Bring the regenerated `epic-4-context.md` dependency order up to date with the approved 4.2 console closure and fresh production recovery before 4.27, and restore the dropped "native TLS where the provider supports it" requirement (G123).
  evidence: Story code review, chunk 1 (blind, edge-case and acceptance layers). `epic-4-context.md:66` orders "4.26 → 4.27 → 4.1 → 4.28 → 4.14" and says 4.2 "proceeds independently". The 2026-10-03 decisions and `eng/cluster-management/README.md:12` make accepted 4.2 closure and fresh recovery prerequisites of 4.27. `epics.md:2297` still states the native-TLS requirement, which G45/G55 do not list. Deferred because the fix edits agent context.
  status: done 2026-11-24
  resolution: Epic 4 context now requires accepted public-console closure and a fresh fenced production restore before 4.27, plus native data-service TLS wherever supported.

## Deferred from: code review of spec-4-26-qualify-rancher-and-the-management-migration.md (2026-10-05)


### DW-1: Make the 4.28 obligations added by the Story 4.26 corrections numbered 4.28 acceptance criteria: removing the retained `jpiquot` path, the Rancher local-admin decision with its Keycloak-unavailable test, and the named certificate's CN/O subject constraint (G135).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: Blind B105 and acceptance A16 in the review of `fad560f..6130bbe`. These items appear only in the 4.28 "Implementation handoff" prose and `eng/cluster-management/RANCHER.md`. The 4.28 acceptance-criteria list (`4-28-deploy-rancher-and-register-the-existing-cluster.md:26-33`) is unchanged, so 4.28 could be accepted without them. Deferred because the fix edits another story's epics-derived acceptance criteria.
status: done 2026-11-24
resolution: Story 4.28 and its canonical epics entry require the certificate subject and grant revocation proof, approved removal of the retained jpiquot path, and the local-admin decision and Keycloak outage tests as numbered criteria.


### DW-2: Align 4.28 AC4 ("narrowly scoped deputy recovery access") and AC8's deputy prohibition with the 2026-10-03 Administrator decision "no deputy until one is named" (G136).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: Blind B105. The frozen 2026-10-03 decision in the 4.26 spec keeps the Administrator as sole holder of native cluster-admin and Rancher admin, with no deputy. AC4 and AC8 in `4-28-deploy-rancher-and-register-the-existing-cluster.md:29,33` still assume a deputy exists. This is pre-existing and was not introduced by the reviewed diff. The fix edits another story's acceptance criteria.
status: done 2026-11-24
resolution: Story 4.28 AC4 and AC8 require sole Administrator authority and evidence that deputy authority is absent. Any future deputy requires separate scoped approval and remains prohibited from approving releases or granting admission.



### DW-3: Restrict or verify direct PlatformActorRegistry mutation calls in the separate identity workstream (G137).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: The public DI facade signs any namespace-valid mutation and ignores its sourceId argument; its current production caller is the checked enrollment service, but a second in-process caller could bypass those checks.
status: done 2026-11-24
resolution: Registry mutation is internal, requires an allowed identity writer, and signs only as the configured registry service. Tests exercise configured attribution and refusal before signing or resolving the actor.


### DW-4: Refuse inactive actors returned through still-active login aliases in the separate identity workstream (G138).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: The registry transition permits an inactive actor with an active alias, and ResolveLoginAsync returns that actor without inspecting Active.
status: done 2026-11-24
disposition: superseded
resolution: Commit 2ac8e73c09fe631c5620723b54784d2e28e8941f already refuses inactive actors reached through login aliases and covers this case with a focused test.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
  summary: Connect and verify the registered identity enrollment and login services through production callers (G139).
  evidence: The services are registered in DI but the current host has no production call to ApplyAsync or ResolveLoginAsync, leaving the intended bootstrap and login path unavailable.
  triage: skipped 2026-11-24 (blocked). Production enrollment and login require an approved caller, route and human/workload identity handoff. The current EventStore Dapr scheme supplies eventstore:workload instead of the legacy claim and rejects combined credentials outside its bound command.

### DW-5: Test bootstrap proof binding against a changed registry mutation in the separate identity workstream (G140).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: The production verifier hashes the mutation, but the existing enrollment test accepts any mocked scope; changing the digest calculation would evade the current test.
status: done 2026-11-24
resolution: The enrollment test uses RSA signing and the production verifier to accept the exact approved mutation and reject replay against a changed alias or provenance.


### DW-6: Bind issuer and subject to one authenticated login identity in the separate identity workstream (G143).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: ResolveLoginAsync uses ClaimsPrincipal.FindFirst for each claim, which can combine the authenticated identity's issuer with a second identity's subject in a composite principal.
status: done 2026-11-24
disposition: superseded
resolution: Commit 2ac8e73c09fe631c5620723b54784d2e28e8941f already binds the issuer and subject to one authenticated identity and tests split and ambiguous claims.


## Deferred from: code review of spec-4-26-qualify-rancher-and-the-management-migration.md, chunk 2: tests (2026-10-05)


### DW-7: Add table-driven refusal tests for the cluster-management guards that no test reaches (G166).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: Verification-gap V52 in the chunk 2 test review. Coverage shows that the `raise` lines at `eng/cluster-management/rehearse.py:106`, `108`, `298`, `310`, `319`, `321`, `344`, `1081`, `1223-1224`, `1233`, `1766` and `rehearse_catalog.py:49` never run, and no test names their error codes. Every one of them fails closed, so this is deferred rather than patched. The catalog refusals that a passing record depends on are covered by patch G159.
status: done 2026-11-24
resolution: Offline fixtures exercise all twelve historical refusals in allowlist validation, dependency planning, named-finalizer retries, pre-intervention checks, native preconditions and catalog setup.


### DW-8: Run the `eng/cluster-management` unit tests automatically in CI (G167).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-4-26-qualify-rancher-and-the-management-migration.md`
location: n/a
reason: Blind B126 and verification-gap V54. The repository has no `.github/workflows`, so the 166 tests run only when someone runs the README command (`eng/cluster-management/README.md:62`) by hand. This is pre-existing repository-level infrastructure, outside Story 4.26.
status: done 2026-11-24
resolution: The tuple preflight runs offline cluster-management discovery with pinned PyYAML. Its source-resolution job must pass before the tuple runs or the verdict succeeds.


- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify the authenticated known-content evidence behind each anonymous registry denial target (4.2 Blind 3; carried Corrected Edge 1).
  evidence: Unverified, medium if true. The signed knownExistingContent and evidenceSha256 fields can refer to protected collector operations beyond the representative consumer pull. Inspect those authenticated probe records to determine whether an anonymous target is nonexistent or was never successfully fetched.
  triage: skipped 2026-11-24 (blocked). The signed public result does not supply the protected per-target collector operations needed to prove prior authenticated fetches.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Qualify repository-specific preservation requirements when one retained digest appears in multiple repositories (4.2 Blind 5).
  evidence: Unverified, medium if true. The local closure indexes content digests. Inspect the approved retained repository/location source, Zot retention policy and repository-specific fetch evidence to determine whether a required location could disappear while digest preservation passes.
  triage: skipped 2026-11-24 (blocked). The approved retained-location inventory, Zot retention policy and repository-specific authorized fetch records are required.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify that the exact approved GC rehearsal evidence covers the intended generation, configuration and retained closure (4.2 Blind 6).
  evidence: Unverified, medium if true. Approval binds the protected rehearsal evidence hash, but those bytes were unavailable during local review. Inspect the approved record for actual source/configuration/closure identity before adding new automatic fields.
  triage: skipped 2026-11-24 (blocked). The protected approved rehearsal record is needed to verify its actual generation, configuration and closure.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Resolve whether an additional numeric checkpoint-age or dispatch-evidence policy is needed for exposure mutations (4.2 Blind 9).
  evidence: Unverified, medium if true. The checker validates signed sequence and expiry, and the procedure separately requires a dispatch reread. An approved maximum-age policy and actual dispatch records are needed to establish a stale-operation violation.
  triage: skipped 2026-11-24 (blocked). An approved maximum-age policy and actual protected dispatch records are required.

### DW-9: Integrate and test the existing Custody projects in their own workstream (4.2 Blind 10).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
location: n/a
reason: Both projects introduced by the separate custody commit 711a70fd94794ef1aea1b91f5524136b0d660468 are absent from the solution and the test project has no tests; neither has a caller in the exposure helper.
status: done 2026-11-24
disposition: superseded
resolution: The Release solution already includes the Custody library and its populated tests.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Qualify registry reader read scopes against the approved credential policy (4.2 Corrected Blind 2).
  evidence: Unverified, medium if true. The stated reader checks require push/delete denial and do not define an out-of-scope read field. Inspect the approved read-scope policy and protected negative probes to determine whether broader reads violate that policy.
  triage: skipped 2026-11-24 (blocked). The approved reader policy and protected negative read probes are required.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify the actor and repository scope of protected least-privilege negative operations (4.2 Corrected Blind 3).
  evidence: Unverified, medium if true. Permission proofs are nested under their consumer/generation and bind protected evidence hashes; extra principal fields are not defined in that schema. Inspect the actual negative-operation audit records to establish any actor or scope mismatch.
  triage: skipped 2026-11-24 (blocked). The referenced negative-operation audit records are needed to verify principal and repository.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Establish the independently approved signature-verifier and trust-root provenance for production qualification (4.2 Corrected Blind 7).
  evidence: Unverified, medium if true. Substituting /bin/true demonstrates dependence on the externally supplied retained verifier and trust root. Settle an actual unapproved substitution by checking independently approved toolchain identity and provenance; a helper-supplied hash alone cannot establish that trust.
  triage: skipped 2026-11-24 (blocked). The approved verifier and trust-root provenance must come from the qualification authority.

### DW-10: Enforce revoked-key lifecycle behavior in the separate Custody component (4.2 Corrected Blind 10 and Corrected Edge 4).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
location: n/a
reason: The pre-existing component admits Revoked metadata and its internal ComputeTag has no state guard. It has no exposure-helper consumer; its provider/caller needs explicit lifecycle enforcement and tests in that workstream.
status: done 2026-11-24
resolution: A revoked snapshot now refuses tag computation directly. The direct test exercises that boundary independently of the provider check.


### DW-11: Enforce key validity intervals at tag use in the separate Custody component (4.2 Corrected Blind 11).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
location: n/a
reason: The pre-existing internal ComputeTag checks disposal but does not check the declared NotBefore/VerifyUntil interval. Its eventual provider/caller needs use-time lifetime enforcement and qualification; there is no caller in the exposure helper.
status: done 2026-11-24
resolution: All three custody authenticators pass the same evaluation instant, operation and applicable overlap into resolution and tag use. Direct snapshot tests cover the inclusive start, exclusive expiry and retained-key issue and verification rules.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Give GitHub release workflows a dedicated least-privilege Zot writer that cannot delete retained content (4.2 live review, writer least privilege).
  evidence: The builds domain-release, eventstore and memories release workflows push with HEXALITH_ZOT_USERNAME/API_KEY, which is the Administrator's jpiquot key. Zot accessControl gives that key read/create/update/delete on `**`, so a workflow could delete retained manifests. The approved live decision left writers unchanged. Fixing it needs a new writer principal plus GitHub secret updates in three repositories.
  triage: skipped 2026-11-24 (blocked). A dedicated writer must be approved and provisioned in Zot, then installed through GitHub secret rotation in all three repositories.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Bring the registry `kubectl apply -k` source and the Keycloak deployment source up to date with the live 4.2 configuration (4.2 live follow-up).
  evidence: The live Zot config (anonymousPolicy [], htpasswd mount, retain-all retention; SHA-256 90805228…) and KC_HOSTNAME_ADMIN=http://localhost:38080 were applied directly to the cluster. The kustomize source the registry was applied from is not in the local repositories. Re-applying an old source would bring back anonymous read and drop the htpasswd mount or the admin hostname.
  triage: skipped 2026-11-24 (blocked). The authoritative Zot deployment source is outside the local repositories. Its owner must supply the exact retained source and current live configuration for reconciliation.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Get an independent internet-vantage measurement before 4.27 sets console-closure `externalPathIndependent` (4.2 live review, hairpin vantage).
  evidence: Medium, unverified. The 4.2 external probes ran from the LAN through the public-IP hairpin. Closure is route removal, public DNS has only the A record 82.67.127.189 with no AAAA, and no Ingress has source-range rules, so source address should not change routing. An off-network run of eng/admin-exposure/live/external_probe.py would settle it.
  triage: skipped 2026-11-24 (blocked). An authorized observer outside the production LAN must measure and record the external path.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Revision-1 ReplicaSets in hexalith-memories reference `:0.0.0` placeholder images that are not in the registry (pre-existing).
  evidence: memories-access-telemetry-5fddff77bc and memories-access-telemetry-clock-765968cfb6 (replicas 0, created 2026-07-19) point at registry.hexalith.com/...:0.0.0, which has no tag in the authenticated closure. A rollback to revision 1 could not pull them. This predates 4.2.
  triage: skipped 2026-11-24 (blocked). Disposition requires approved rollback-image evidence or authorization for live removal of the old ReplicaSets.

### DW-12: Confirm the next nightly Zot GC completes for eventstore, and compare referrer-inclusive closures (4.2 live follow-up).

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
location: n/a
reason: The 2026-10-07 02:00 UTC GC failed for eventstore on the broken quarantine-proof index, which has since been deleted. The retain-all retention policy has therefore not yet run on eventstore. After the next run, compare with `registry_closure.py --compare` against the referrer-inclusive baseline in the 4.2 live attempt custody.
status: done 2026-11-24
disposition: superseded
resolution: The October 8 EventStore GC confirmation in Story 4.2 already records a successful run, unchanged retained closures and verified authenticated transfers.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Remove the public DNS record for kube.hexalith.com, and move the hexalith-recovery Keycloak client secret into long-term secret custody (4.2 live follow-up).
  evidence: The kubesphere-console Ingress is deleted, but public DNS still resolves kube.hexalith.com to 82.67.127.189. The recovery client secret currently exists only in owner-only ~/hexalith-admin-exposure-evidence/credentials on the workstation.
  triage: skipped 2026-11-24 (blocked). The authoritative DNS change and recovery-client secret custody migration require separate authorized operations.
  resolution: On 2026-12-01 the Administrator confirmed DNS removal. Google Public DNS and Cloudflare returned DNSSEC-validated NXDOMAIN for A and AAAA. Recovery-client secret custody migration remains open.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Review the second Keycloak master-realm user `qdassivignon@itaneo.com` and the unused `keycloak-admin-api` service client against the sole-Administrator policy (found during 4.2 live closure).
  evidence: A read-only master-realm listing on 2026-10-07 showed users jpiquot and qdassivignon@itaneo.com, plus the service-account client keycloak-admin-api, whose credentials sit in Secret keycloak/keycloak-admin-api with no workload consumer. The approved policy names one Administrator.
  triage: skipped 2026-11-24 (blocked). The Administrator must review the live principals and approve their disposition under the sole-Administrator policy.


## Deferred from: code review of 4-2-close-public-admin-exposure-and-anonymous-registry-reads.md (2026-10-07), split 1: local preparation

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Carry LP-F1: verify authenticated known-content evidence behind anonymous registry targets.
  evidence: Unverified, medium if true. Blind B2 and Edge E2 repeat the existing 4.2 known-content entry: signed synthetic targets outside representative consumer pulls are accepted, but protected collector operations can supply the authenticated measurement. Inspect each target's referenced authenticated records before declaring the actual content absent or untested.
  triage: skipped 2026-11-24 (blocked). This repeats the earlier 4.2 known-content entry and still requires its protected per-target collector records.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Carry LP-F2: verify the exact approved GC rehearsal generation, configuration and closure.
  evidence: Unverified, medium if true. Blind B5 repeats the existing 4.2 rehearsal entry. Additional fields are outside the local schema; approval binds the protected rehearsal bytes. Inspect their actual identities before adding new automatic fields.
  triage: skipped 2026-11-24 (blocked). This repeats the earlier 4.2 rehearsal entry and still requires the protected generation, configuration and closure record.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify SHA-256 computation of transferred retained manifest/blob bytes in protected collector and audit records (LP-F3).
  evidence: Unverified, medium if true. Blind B6: the local helper compares requested/returned digests and binds audit hashes but does not inspect transferred bytes. Check whether the referenced measured records contain actual byte hashing and matching for each retained object; a new supplied assertion alone cannot independently establish it.
  triage: skipped 2026-11-24 (blocked). The October 8 confirmation supplies aggregate authenticated byte verification. The referenced protected per-object collector and audit records are required for this review.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify affected controller/configuration dependencies in actual exposure mutation snapshots (LP-F4).
  evidence: Unverified, medium if true. Blind B7: an Ingress/Service-only synthetic baseline passes. Inspect signed operational snapshots and effective-config collector scope to determine whether an affected mutable controller dependency is omitted from UID/resourceVersion/config drift checks; completeness is separately required by the procedure.
  triage: skipped 2026-11-24 (blocked). The signed operational snapshots and effective-configuration collector scope are required to assess drift coverage.

- source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
  summary: Resolve composition-stage symbolic references
  evidence: Review BH02/BH04/BH06/BH08/EH04 confirms structural validation retains unresolved references; frozen intent reserves stage-specific rules. Composition, recovery-hook and critical-flow stories must define admissible target scopes.
  triage: skipped 2026-11-24 (blocked). The recovery and critical-flow execution contracts must define admissible cross-references before composition can enforce those scopes.


### DW-13: Enforce stage-specific uniqueness for task, hook, interface and operation names

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: BH03 demonstrates duplicate task names; execution/catalog stages must apply collection-specific identity rules, which the frozen intent reserves for later stories.
status: done 2026-11-24
resolution: Composition rejects duplicate task, recovery hook, fence hook and interface names per module and duplicate operation names per interface, using ordinal comparison.


- source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
  summary: Decide authoritative-restore hook requirements
  evidence: BH05 is unverified: current declarations allow omitted restoreHook; the future recovery contract must decide whether native/operator hooks satisfy restoration before requiring a module-local reference.
  triage: skipped 2026-11-24 (blocked). The recovery authority must decide whether native or operator recovery satisfies the contract before a module-local restore hook can be required.


### DW-14: Validate resource requests against limits during composition

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: BH09/EH06 confirms schema-valid requests can exceed limits; the later allocation stage must reject these inputs before provisioning.
status: done 2026-11-24
resolution: Composition compares matching CPU and memoryMiB request/limit pairs as exact JSON numbers and refuses excess requests before adding resources.


- source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
  summary: Define resource quantity conversion types and bounds
  evidence: BH10/EH05 is unverified: resource numbers remain JsonElement here, with no double conversion. A downstream conversion/provisioning test and chosen quantity types would establish required bounds.
  triage: skipped 2026-11-24 (blocked). Current local composition preserves exact JSON quantities and hosted qualification uses independent capacity inputs. No declaration-driven provisioning consumer defines a conversion target or its bounds.

### DW-15: Reject invalid dependency graphs when constructing compositions

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: BH11 shows self-dependencies are retained structurally; the later composition graph must reject self-links/cycles before launch.
status: done 2026-11-24
resolution: The pinned Builds graph validator rejects self-dependencies, multi-module cycles, and unresolved dependencies. The Platform composition entry point now exercises each refusal before resource registration.

### DW-16: Complete v1 package qualification consumers and requalify the separately migrated EventStore 3.117.1 / FrontComposer 4.6.0 tuple before promotion.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: R3-BH01 and R3-EH04; owner commit 6f07763bd955d22ace0123798add528dc933bf51 migrated pins and synthetic fixtures, but the package control assertion and publication default still require EventStore 3.110.0. Historical retained acceptance does not qualify the migrated tuple.
status: done 2026-11-24
disposition: superseded
resolution: Builds 57a3167dcf6a4855c195fc1029856b5251e16ac3 aligned the legacy qualification consumers. The current Platform selects a later owner tuple, so a promotion qualification for those historical pins is no longer pending.

### DW-17: Define command-readiness execution and interpreter rules at the runtime execution stage.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: R3-BH08, medium unverified; local validation admits an existing readable file, but no v2 execution consumer yet establishes admissible script, DLL, interpreter or platform execution semantics. Verify against the later command launcher without launching during enrollment.
status: done 2026-11-24
resolution: The enrollment guide defines HTTP-only Platform readiness for local and hosted composition. An otherwise valid command probe is refused before resources are created or an interpreter could be selected.

### DW-18: Separate complete review-body and individual JSON-string budgets in the custody GitHub review transport.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: R3-BH09; authenticate_review passes the entire GitHub envelope through strict_json, whose 4096-character per-string limit rejects the body string even when the independently retained JSON body is otherwise admissible. This is unrelated custody work preserved by Story 1.1.
status: done 2026-11-24
resolution: The exact-review envelope permits a byte-bounded top-level body. Envelope metadata and individual strings inside the authenticated body still enforce the existing string budget and exact retained byte binding.

## Deferred from: code review of spec-1-1-validate-module-declarations.md (2026-10-08)

- source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
  summary: Bound startup override budgets and integer forms for typed consumers.
  evidence: R4-W1, medium. `lifecycle.startup.override.timeoutSeconds` of `1e308` or `1e-300` satisfies the frozen "positive finite" rule, but TimeSpan conversion overflows or truncates. `replicas`, `memoryMiB` and `sizeMiB` written as `1.0`/`1e3` pass JSON Schema `integer` but fail `GetInt32()`. Story 1.8 must define the representable or policy budget cap. Composition (Story 1.6) must normalize or reject non-canonical integers. Extends the resource quantity-conversion entry.
  triage: skipped 2026-11-24 (blocked). Builds 6.7.0 bounds runtime overrides to 0.001–3600 seconds. The declaration replica, memory and volume fields still have no typed provisioning consumer with a conversion contract.

### DW-19: Decide whether provider tenancy may be `shared`.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `_bmad-output/implementation-artifacts/spec-1-1-validate-module-declarations.md`
location: n/a
reason: R4-W2, unverified; medium if true. The v2 `tenancy.mode` enum admits `shared`, while the spine defines the field as "external providers needing per-environment tenancy" and AD-8 separates hosted state by environment. To settle it, the owner states whether any declared external provider may be shared across environments.
status: done 2026-11-24
resolution: Hosted graph export enforces adopted AD-8 and refuses cross-environment shared provider tenancy. Verified local declaration parsing and hosted acceptance and refusal paths.

## Deferred from: code review of spec-plat-actor-history-1-t1-immutable-custody-contracts.md (2026-10-08)

### DW-20: Reconcile the Builds R5 note with the moved Builds gitlink and the other submodule pointer updates in the dirty tree.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH01. The R5 verification text still describes uncommitted patches on 50b0257 while the gitlink is 0097b5a. This is other in-progress submodule work, not the actor-history contracts.
status: done 2026-11-24
resolution: The R5 verification note now records the verified base, the initial patch and Platform adoption, and the later equivalent Builds mainline patch with the separate owner pointer changes.

### DW-21: Pin whether a fresh deletion-capability signature is stored after healthy rotation.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH03, EH06, VG02. RetainAsync resolves trust with requireCurrent false for SignAsync. No test rotates a successful sign to non-current and non-revoked. The signing actor was already dirty before this story.
status: done 2026-11-24
resolution: A signature from an already admitted provider call is retained and recovered under the independently retained nonrevoked verifier after healthy rotation. A fresh request under that key is refused. The actor test exercises both outcomes.

### DW-22: Re-check trust and the original issuance receipt when a stored Signed deletion outcome is read again.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH04. ResolveAsync returns a Signed outcome without consulting trust or OriginalIssuanceReceiptId, and that receipt id is not stored on the outcome. Pre-existing signing work.
status: done 2026-11-24
resolution: The anchored outcome retains the opaque provider receipt and revalidates the exact signature against independent trust on every Signed reread. Revoked history requires the verified original receipt. Legacy outcomes retain their existing digests and fail closed after revocation if they lack that receipt.

### DW-23: Treat a still-current emergency revocation as a denial of fresh deletion-capability issuance.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH05, VG01. IsRevoked defaults to false, and no test sets IsRevoked true while IsCurrentNonRevoked stays true. Deleting the new revocation clause leaves the current signing tests green. Pre-existing signing work.
status: done 2026-11-24
resolution: The actor regression supplies trust marked both current and revoked and verifies denial before persistence or provider invocation.

### DW-24: Separate the private-owner credential MAC purpose from TrustedEnvelope.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH06. PrivateOwnerOperationAuthenticator tags PlatformHmacPurpose.TrustedEnvelope. Separate authenticator work.
status: done 2026-11-24
resolution: Private-owner operations resolve their own HMAC purpose for issuance and verification, without an envelope fallback. The generic digest service permits only content and observation purposes.

### DW-25: Reconcile a security-spool anti-rollback anchor when the durable save is lost.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH07. TryWriteAsync records the next revision before TrySaveStateAsync and ignores a false or thrown save. Spool work.
status: done 2026-11-24
disposition: superseded
resolution: The recoverable transition journal stages and verifies exact pending bytes before advancing the anchor. Component-save fault and restart tests cover both lost acknowledgements and unpersisted state.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Keep an empty or missing security spool from reporting ready.
  evidence: BH08, EH01. A null component read becomes revision 0 with no records, and Records.All is true for that empty list when the authority attests the digest. Spool work.
  triage: skipped 2026-11-24 (blocked). The current ingress checks spool readiness before accepting its first command or recording its first denial. An independently authorized commissioning observation or separate initial readiness contract is required to avoid blocking a fresh installation.

### DW-26: Define what happens when the security spool reaches its 10000-record bound.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH09. ObserveAsync drops the new observation at the bound, and a fully receipted spool can remain ready. Spool work.
status: done 2026-11-24
disposition: superseded
resolution: Acknowledged heads now roll into a bounded authenticated archive chain. Receipt-space reservations and the archive ceiling refuse further admission when storage is exhausted, with explicit rollover and final-page tests.

### DW-27: Stop security-spool drain from reporting success for a bad count or malformed state.

origin: Attended deferred-work follow-up, 2026-11-24
source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
location: n/a
reason: BH10. ArgumentOutOfRangeException and malformed-state exceptions are caught and returned as a normal count. Spool work.
status: done 2026-11-24
resolution: Drain rejects invalid counts before touching the store and surfaces malformed persisted data as an error. The hosted worker logs the integrity failure and retries on its existing schedule.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Give security-spool digests a stable domain so serializer changes do not move restore anchors.
  evidence: BH12. StateDigest and IntentDigest hash default JsonSerializer output with no domain prefix. Spool work.
  triage: skipped 2026-12-13 (blocked). StateDigest binds to SHA-256 of the exact default-JsonSerializer bytes produced by EventStore RecoverableAnchoredState.Prepare (references/Hexalith.EventStore/src/Hexalith.EventStore.Contracts/Security/RecoverableAnchoredState.cs), which has no canonical-encoder or domain-prefix hook; fixing restore-anchor stability requires an owner change in Hexalith.EventStore first.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Accept offset-equivalent UTC instants on private-owner grants and credentials.
  evidence: BH14. Those checks require Offset == TimeSpan.Zero and reject an equivalent non-zero offset. Separate authenticator work.
  status: done 2026-12-12
  resolution: PrivateOwnerOperationAuthenticator now compares grant and credential bounds as instants (offset guards removed), signs credential times as UTC round-trip text so UTC tags stay byte-identical, and issues UTC credentials; covered by 14 new PrivateOwnerOperationAuthenticatorTests cases (offset acceptance, offset-independent expiry/not-yet-valid refusal, UTC golden tag) passing in dotnet test of Hexalith.Platform.Custody.Tests.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Keep a near-max observation time from aborting the rest of a security-spool drain.
  evidence: EH02. ObservedAt plus the recovery horizon can throw, and the drain catch then returns without later records. Spool work.
  status: done 2026-12-12
  resolution: ReplicatedSecurityObservationSpool now gates automatic append and aged recovery on overflow-free elapsed time (now - ObservedAt < H) via WithinRecoveryHorizon, so a near-max ObservedAt no longer throws and ends the drain; covered by new ReplicatedSecurityObservationSpoolTests.NearMaxObservationTimeDoesNotAbortRemainingDrain (fails on the old source) with the full Hexalith.Platform.Custody.Tests suite passing (854/854).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Reject a security-spool observation whose observed time is in the future.
  evidence: EH03. Capture accepts that time, and the horizon comparison then leaves automatic append open. Spool work.
  status: done 2026-12-12
  resolution: ReplicatedSecurityObservationSpool now refuses automatic append for a future ObservedAt (append gate requires 0 <= now - ObservedAt < H) and admits aged recovery only when now - ObservedAt >= H, so a future-dated record stays pending without aborting other streams (rejected at the horizon gates rather than in Capture so one bad time cannot fail the whole spool, preserving EH02); covered by new ReplicatedSecurityObservationSpoolTests.FutureObservationTimeIsNotAutomaticallyAppended and the updated NearMaxObservationTimeDoesNotAbortRemainingDrain (both fail on the old source) with Hexalith.Platform.Custody.Tests passing 855/855.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Reject a security-spool routing tenant that cannot form an aggregate identity before drain.
  evidence: EH04. SourceStream constructs AggregateIdentity, and Text does not apply that regex, so an illegal tenant throws out of the batch. Spool work.
  status: done 2026-12-12
  resolution: ReplicatedSecurityObservationSpool.ValidateIntent now refuses a RoutingTenantId that cannot form an EventStore AggregateIdentity (delegating to the owner constructor, constant error), so intake refuses it before any authority call and persisted state holding one fails Capture, making DrainAsync throw MalformedSecuritySpoolException instead of silently returning 0; covered by new ReplicatedSecurityObservationSpoolTests.IllegalRoutingTenantIsRejectedBeforeDrain (6 tenants, fails on the old source) with Hexalith.Platform.Custody.Tests passing 861/861 and Hexalith.Platform.Protection.Tests passing.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Reject an unpaired surrogate in a security-spool identity as a normal argument error.
  evidence: EH05. Text calls UTF8Encoding.GetByteCount without catching EncoderFallbackException, so IntentDigest throws. Spool work.
  status: done 2026-12-12
  resolution: ReplicatedSecurityObservationSpool.Text now measures with the shared strict UTF-8 encoder inside a try and maps EncoderFallbackException to the constant ArgumentException("Malformed private spool identity."), so an unpaired surrogate in any identity makes IntentDigest throw the plain argument error (never naming the code unit or index) and makes ObserveAsync return null with no authority or state-store call; covered by new ReplicatedSecurityObservationSpoolTests.UnpairedSurrogateIdentityIsRejectedAsArgumentError (4 fields x 3 surrogate shapes, fails on the old source) with Hexalith.Platform.Custody.Tests passing 873/873 and Hexalith.Platform.Protection.Tests passing.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Refuse a private-owner credential when the signing profile is missing or expired.
  evidence: VG03, pre-verified. Removing both IsValid checks leaves the authenticator tests green because they use a valid fixture profile. Separate authenticator work.
  status: done 2026-12-12
  resolution: PrivateOwnerOperationAuthenticator already refuses a missing or invalid signing profile, and the gap was test-only, so PrivateOwnerOperationAuthenticatorTests gains InvalidInitialProfileRefusesBeforeGrantAndKey (missing, expired, not-yet-valid profile refuse issue and authorize with no grant read or key call), ProfileInvalidAtFinalReadCannotReleaseCredential (profile expiring or disappearing at the final read withholds the credential after key resolution) and ProfileValidityEdgesStillIssueAndAuthorize; removing either IsValid check now fails tests (mutation-checked), with Hexalith.Platform.Custody.Tests passing 882/882.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Refuse a private-owner credential when the second grant read returns a different still-valid grant.
  evidence: VG04, pre-verified. The withdrawal test returns null on the second read, so deleting the grant inequality stays green. Separate authenticator work.
  status: done 2026-12-13
  resolution: PrivateOwnerOperationAuthenticator already refuses a changed still-valid grant at the final read via value equality on PrivateOwnerOperationGrant (sealed record), so the gap was test-only; PrivateOwnerOperationAuthenticatorTests gains DifferentStillValidGrantAtFinalReadCannotReleaseCredential (authority-reference, binding-revision, not-before, and valid-until changes across both IssueAsync and AuthorizeAsync, stopping before the final profile read while proving each replacement grant is independently valid) and ValueEqualFreshGrantAtFinalReadStillIssuesAndAuthorizes (distinct fresh grant and scope references in exact UTC and offset-equivalent bounds), with removing currentGrant != grant failing all 8 replacement-grant cases (mutation-checked) and Hexalith.Platform.Custody.Tests passing 892/892 (96/96 in class).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Stop a security spool from observing after its qualification ValidUntil.
  evidence: VG05, pre-verified. Current tests keep ValidUntil two days ahead, so removing the expiry comparison stays green. Spool work.
  status: done 2026-12-13
  resolution: ReplicatedSecurityObservationSpool.ValidTarget already enforces exclusive qualification expiry (clock.GetUtcNow() < target.ValidUntil) across CurrentAsync, StillCurrentAsync, LookupOriginalAsync, ReadAsync, TryWriteAsync, archive helpers, and ValidRecoveryGrant, so the gap was test-only; ReplicatedSecurityObservationSpoolTests gains ObservationStopsAtAndAfterQualificationValidUntil (at-expiry, one-tick-after, and after-expiry refusing empty, new, duplicate for a previously stored valid observation, lookup, original lookup, drain, recovery, and readiness without authorization, DaprClient, or recorder calls, after proving admission one tick before ValidUntil) and QualificationExpiringMidObservationRefusesWithoutPersisting (during-authorize, during-read, and before-write expiry refusing with zero persisted/pending bytes and anchor 0), with removing clock.GetUtcNow() < target.ValidUntil failing all 6 new cases and weakening < to <= failing all 4 exact-boundary cases (mutation-checked) and Hexalith.Platform.Custody.Tests passing 898/898 (109/109 in class).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-plat-actor-history-1-t1-immutable-custody-contracts.md`
  summary: Leave security-spool state unchanged when the anti-rollback anchor refuses the next revision.
  evidence: VG06, pre-verified. No test makes RecordRevisionAsync return false for the revision about to be written. Spool work.
  status: done 2026-12-13
  resolution: Deprecated RecordRevisionAsync was already superseded by IAnchoredStateTransitionAuthority (AdmitTransitionAsync/RecordTransitionAsync via RecoverableAnchoredState.CommitAsync), but ReplicatedSecurityObservationSpool.TryWriteAsync still discarded CommitAsync's bool so all six write callers ran post-refusal ReadAsync and ArchiveAcknowledgedPageAsync/CompleteReservedArchiveAsync called ReadAsync(..., true) which could invoke RecoverTransitionAsync and advance primary state in the same call; TryWriteAsync now returns Task<bool> and all six call sites fail closed immediately on false, pinned by ReplicatedSecurityObservationSpoolTests.AnchorRefusalLeavesSpoolStateUnchangedAcrossWritePaths (14 cases across observe-empty, observe-populated, drain-schedule, drain-ack, recover-original, archive-reserve, and archive-complete under both admit-refused and record-refused, verifying zero primary TrySaveStateAsync<SecuritySpoolSnapshot> calls, byte-identical Persisted, unchanged anchor, zero RecordRevisionAsync/VerifyTransitionAsync/RecoverTransitionAsync calls, and unchanged subsequent LookupAsync/IsReadyAsync) and TransientRecordRefusalDoesNotAdvanceArchiveRolloverViaImmediateRecovery (2 cases), with ignoring CommitAsync's bool failing all 16/16 new cases (mutation-checked), Hexalith.Platform.Custody.Tests passing 914/914 (125/125 in class), and Hexalith.Platform.Protection.Tests passing 562/570 (0 failed, 8 harness-skipped).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Observe Aspire SDK declarations supplied only through active ordinary imports in the SDK scanner import closure.
  evidence: Review B3-1/E3-1 and parent reproduction: a consumer importing a props file containing its sole Aspire.AppHost.Sdk/99.0.0 declaration returns no pins. Source-start G6/runtime/exception scanners also inspect only the consumer XML, so this gap predates Story 1.2. Add active/inactive transitive-import controls through each actual scanner when extending that existing contract.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`references/Hexalith.Builds`); Platform pins Builds read-only via tuple locks.

## Deferred from: code review of spec-1-2-make-the-builds-catalog-the-single-version-authority.md (2026-10-09)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Derive or validate workflow and action CLI/runtime defaults against the catalog's HexalithDaprCliVersion, HexalithDaprRuntimeVersion and HexalithAspireAppHostSdkVersion fields.
  evidence: Review BH6+AA4. Builds `Github/workflows/domain-ci.yml` (28/33), `domain-release.yml` (22/26) and `Github/dapr-init/action.yml` (8) default Dapr CLI 1.18.0 and runtime 1.18.2 as literals. G6 `effective_tuple` reads Aspire/Dapr CLI versions from the Projects `ci.yml`, and nothing compares them with the catalog fields. This duplication predates Story 1.2 and is outside its Code Map; runtime HXR012/HXR015 still surface mismatches.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository workflows and actions (`references/Hexalith.Builds`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Match Aspire.AppHost.Sdk case-insensitively in the Python G6/runtime SDK scanners.
  evidence: Review BH2+EH2. `evaluated_catalog.has_apphost_sdk`/`transform` and the pre-change regexes compare `Aspire.AppHost.Sdk` case-sensitively, while NuGet SDK resolution is case-insensitive, so `Sdk="aspire.apphost.sdk/x"` is not observed. This predates Story 1.2 in the Python scanners. The PowerShell exceptions-validator path is closed for literal declarations by the story's non-Aspire SDK-pin patch. Loop-5 review (2026-10-09, EH5+VG-O2) found one gap there: it still skips a property-versioned `Import Sdk` whose ID is not exactly `Aspire.AppHost.Sdk` (e.g. `Sdk="aspire.apphost.sdk" Version="$(HexalithAspireAppHostSdkVersion)"`). Close that path together with the Python fix.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository scanners (`references/Hexalith.Builds`).
- source_spec: `spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Add a workspace-wide CI gate for the package-version exception allowlist across initialized module owners.
  evidence: Builds CI and release invoke the existing inventory-only validator without WorkspaceRoot; a standalone Builds checkout cannot scan the other module owners represented in the inventory, while fixture tests cover the scanner itself.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository CI and exception-allowlist validator (`references/Hexalith.Builds`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Evaluate PackageReference and PackageVersion item conditions in the runtime consumer inventory.
  evidence: Review BH7-9. `runtime_toolchain_v2.inventory` iterates raw XML and compares every controlled package pin even when its item or parent condition is false. The same loop exists at the preserved Builds baseline; an inactive changed pin can create false drift.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository `runtime_toolchain_v2` scanner (`references/Hexalith.Builds`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md`
  summary: Require each successful VSTest shard to produce its expected TRX report.
  evidence: Review BH7-12. `domain-ci.yml` marks a zero-exit `dotnet test` PASS before checking that the expected TRX exists. The shard change predates this story's source-start revision and is separate from catalog authority.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository `domain-ci.yml` (`references/Hexalith.Builds`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Verify ownership of a retained directory-form nested submodule when its former gitlink history is absent from a shallow checkout.
  evidence: A shallow direct checkout may make `git log --all` return no older gitlink, but a fixture with a retained nested `.git` directory and truncated parent history is needed to establish whether the current preflight misclassifies it.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository `HXW003` nested-submodule preflight (`references/Hexalith.Builds`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Validate actor principal ULID syntax in the Identity receipt verifier.
  evidence: The Identity contract requires `platform:actor:<ULID>`, while `P1ReceiptVerifier.ValidPrincipal` accepts any nonempty suffix; this is outside the Builds source-mapping intent.
  status: done 2026-12-13
  resolution: P1ReceiptVerifier.ValidPrincipal now enforces canonical 26-character uppercase Crockford Base32 ULID syntax (first character '0'-'7', alphabet 0123456789ABCDEFGHJKMNPQRSTVWXYZ) via IsCanonicalUlid on the platform:actor: suffix while preserving platform:workload:<opaque-id> validation; covered by 32 new P1ReceiptVerifierTests cases (6 valid actor ULID and workload cases plus 26 invalid actor/unknown principal cases across Verify, TryVerify, and TryVerifyReceiptOnly) with Release builds passing with TreatWarningsAsErrors=true and Hexalith.Platform.Identity.Tests passing 202/202 (57/57 in P1ReceiptVerifierTests).

## Deferred from: code review of spec-1-3-resolve-one-active-root-source-mapping.md (2026-10-10)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Run the real EventStore and Commons production-candidate tests in a Platform-root CI check.
  evidence: `WorkspaceMsBuildTests.cs:240` and `:278` skip in standalone Builds CI, which does not fetch Platform gitlinks. Carried from review iterations 11 and 13 (V1).
  triage: skipped 2026-12-13 (blocked). Targets `WorkspaceMsBuildTests.cs` inside external Hexalith.Builds (`references/Hexalith.Builds`) and requires cross-repo Platform/Builds CI workflow alignment.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Exercise the case-insensitive `FilesystemPathRules.Comparison` branch on a Windows or macOS CI leg.
  evidence: Every Builds workflow runs on `ubuntu-latest`. Replacing the method body with `return StringComparison.Ordinal;` leaves CI green, while containment and the host-exclusion condition depend on it on case-insensitive filesystems.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`FilesystemPathRules.cs` and Builds CI runners).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Record the selected `--mode` in run evidence and its canonical command.
  evidence: `ModuleRunEvidenceFactory.CreateCommand` and the readiness validator's rebuilt command omit `--mode`, so evidence from a source/Debug run looks the same as the package/Release run CI must use. This changes evidence contracts, which story 1.3 forbids. It belongs with Story 1.4 package-mode identity.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`ModuleRunEvidenceFactory.cs` and Builds evidence contract).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Derive a standalone active root's module identity from a declared source rather than its checkout directory name.
  evidence: `WorkspaceRootResolver.cs:64,112` uses `Path.GetFileName` of the root. A worktree such as `Hexalith.Parties-wt2` loses HXW005 duplicate detection for `Hexalith.Parties.*`, and a directory named `Hexalith` flags every `Hexalith.*` package. User decision 2026-10-10: wait for the next-version Platform declaration to supply a module identity (Stories 1.5/1.12), and document the directory-name rule meanwhile.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`WorkspaceRootResolver.cs`) and gated on next-version declaration identity contract.

## Deferred from: code review of spec-1-3-resolve-one-active-root-source-mapping.md, iteration 16 (2026-10-10)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Confirm whether the final-import marker guard rejects tool-launched projects that do not import `Microsoft.NET.Sdk.targets`.
  evidence: `SourceMappingMaterializer.cs:352` (`GuardFinalImportMarker`) runs in every mapped project through the `Directory.Build.targets` hook, but only `Microsoft.NET.Sdk.targets` imports the file that sets `_HXWFinalTargetsImported`. A Traversal, NoTargets or legacy project in a launched build graph would fail HXW006. No such project exists in any root-declared reference, so this is unverified (medium if real). One such tool-launched build would settle it; the likely fix is to condition the guard on `'$(UsingMicrosoftNETSdk)' == 'true'`.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`SourceMappingMaterializer.cs`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Correct Identity's incident classification for a prior observation from another receipt URI.
  evidence: `P1ReceiptHttpAdapter.RetrieveAsync` returns `ImmutableIdIncident` for mismatched retrieval URI input; that is not evidence that the same immutable ID changed and is unrelated to Builds mapping.
  status: done 2026-12-13
  resolution: P1ReceiptHttpAdapter.RetrieveAsync now validates priorObservation.Evidence.RetrievalUri against the target receiptUri up front before reading the boot clock or issuing network GETs, returning P1ReceiptHttpFailure.InvalidInput without seeding _history, while preserving ImmutableIdIncident when a same-URI prior observation has different ReceiptFrame bytes and success when bytes match; covered by 4 new P1ReceiptHttpAdapterTests cases (different receipt ID, different retrieval origin, pre-cancelled token precedence, and matching-URI identical frame across adapter instances) plus same-URI assertion on CallerSuppliedPriorFrameDetectsChangeAcrossAdapterInstances, with Release builds passing with TreatWarningsAsErrors=true and Hexalith.Platform.Identity.Tests passing 206/206 (106/106 in P1ReceiptHttpAdapterTests).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Decide whether Identity receipt history must survive adapter recreation within a process.
  evidence: The adapter creates a new `P1ReceiptHttpHistory` by default, allowing a changed frame after recreation; an explicit adapter lifecycle contract or a real recreating consumer would settle whether this violates the intended history scope.
  triage: skipped 2026-12-13 (blocked). Requires an explicit adapter lifecycle contract decision (`docs/contracts/p1-receipt-provider-v1.md` does not specify in-process history persistence across recreated `P1ReceiptHttpAdapter` instances).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Require a resolved installed-agent roster before party creation collision checks.
  evidence: Party creation guidance checks the `codes` map but ignores `installed_agents_resolved`; a failed lookup can omit an installed code and permit an unintended override.
  status: superseded (2026-12-13)
  resolution: Obsoleted by the BMAD v7 migration; `installed_agents_resolved` no longer exists in `.agents/skills/` or `_bmad/`.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-3-resolve-one-active-root-source-mapping.md`
  summary: Align CIS and TEA skill configuration with central BMad configuration resolution.
  evidence: Changed BMM skills use `resolve_config.py` while CIS and TEA skills still read generated per-module YAML, so central overrides can yield different settings across skills.
  status: superseded (2026-12-13)
  resolution: Obsoleted by the BMAD v7 migration, which replaced per-module generated YAML configuration with central `_bmad/` rendering (`render_skill.py` and central config).

## Deferred from: code review of spec-1-4-enforce-the-platform-identity-and-support-package-mode.md (2026-10-11)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-4-enforce-the-platform-identity-and-support-package-mode.md`
  summary: Realign the module manifest EventStore pin (3.119.0) with the Builds catalog and G-4 acceptance pin (3.120.0).
  evidence: The pre-existing catalog bump `9e6b6ca` set `HexalithEventStoreVersion` to 3.120.0. Story 1.4 keeps `ModuleManifestLoader.ModuleManifestEventStoreVersion` at 3.119.0 on purpose (Code Map, R2-BH9), while `G4P0AcceptanceValidator.cs:99` still checks `SupportedPlatformPins.EventStoreVersion`. So package mode enforces 3.120.0 EventStore packages for manifests that must declare 3.119.0. A manifest pin migration story must realign the schema const, the fixtures and the validator.
  status: superseded (2026-12-13)
  resolution: Obsoleted by subsequent EventStore v7.x and Builds v6.17.5 tuple migrations; the historical 3.119.0 vs 3.120.0 mismatch no longer applies.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: Add the two clock verifier environment bindings to the Kubernetes clock deployment as part of the successor Access Telemetry profile requalification.
  evidence: Story 1.5 clock `/ready` verifies attestations against `AccessTelemetryLifecycle:AttestationVerificationKey` (secret `access-telemetry-clock-key`/`verification-public-key`) and `AccessTelemetryLifecycle:ClockSignerKeyEpoch`. The local AppHost supplies both. Adding them to `deploy/kubernetes/base/access-telemetry-deployments.yaml` changed the adopted PG-ONPREM-2 bytes (candidate hash `aba898858bd7e82eb042b6ee50a76cd16821b154a65a7ab83f8e79ef45b835b6`) and broke the Memories lifecycle CI suite, so the 2026-10-12 code-review decision reverted them. Both overlays keep the clock at `replicas: 0`. Until the successor candidate adds the bindings, a qualification run using a Story 1.5 clock image stays not-ready.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Memories repository (`deploy/kubernetes/base/access-telemetry-deployments.yaml`) and gated on successor Access Telemetry profile requalification.

## Deferred from: code review of spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md (2026-10-11)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: Allow Memories to reach EventStore in production, or define how it does.
  evidence: Memories defaults to Dapr `invoke/eventstore/method/` (`MemoriesServerServiceCollectionExtensions.cs:89-97`, with no `CommandGateway:BaseAddress` override in `server-deployment.yaml`). Neither `Hexalith.EventStore/deploy/dapr/accesscontrol.yaml` nor the Tenants copy allows `memories`. This was already true at baseline `25f063e9`. Memories production runs in namespace `hexalith-memories`. Once a rule exists, `inspect_acl`'s exact caller set must include it.
  triage: skipped 2026-12-13 (blocked). Cross-module production ACL policy owned by external Hexalith.EventStore, Hexalith.Memories, and Hexalith.Tenants repositories.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: Decide whether Tenants' shared configuration-input `reference` identifiers collapse distinct values. Medium if true; unverified.
  evidence: Tenants uses `authority` for `Oidc:Authority`, `EventStore:Authentication:Authority` and `Authentication:JwtBearer:Authority`. It uses `audience` for `EventStore:Authentication:Audience`, `Authentication:JwtBearer:Audience` and `Authentication:Workload:Audience`, and reuses `issuer` and `requirehttpsmetadata` twice each. EventStore and Memories use unique prefixed references. This can be settled once Story 1.6 defines whether composition binds inputs by `(source, reference)`.
  triage: skipped 2026-12-13 (blocked). Requires Tenants module declaration decision in external Hexalith.Tenants repository.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: The retention disable control does not stop Dapr TTL expiry of access-telemetry records.
  evidence: `AccessTelemetryLifecycleProcessor.cs:120-144` writes records with `ttlInSeconds` equal to the retention expiry, so the state store still expires them while `AccessTelemetryLifecycle:Enabled=false` suppresses the actor purge. This is a pre-existing TTL design. Decide whether the disable contract covers store-level expiry.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Memories repository (`AccessTelemetryLifecycleProcessor.cs`) and requires a retention-disable contract decision.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: Correct the stale Tenants Dapr README description of the domain receiver ACL.
  evidence: `Hexalith.Tenants/deploy/dapr/README.md:60` (and troubleshooting rows 83-84) says `accesscontrol.tenants.yaml` allows only `POST /process` and `/project`. The file allows `/process`, `/project`, `/query`, `/replay-state` and `/admin/operational-index-metadata` for `eventstore`. This predates Story 1.5.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Tenants repository (`deploy/dapr/README.md`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-5-declare-eventstore-memories-and-tenants-for-the-reference-composition.md`
  summary: Run the Tenants API authentication tests (legacy-over-alias precedence and startup key messages) in a blocking CI lane.
  evidence: The tests live only in `Hexalith.Tenants.IntegrationTests`, which `references/Hexalith.Tenants/.github/workflows/ci.yml:35` lists solely as `aspire-test-project`. Builds `domain-ci.yml` runs that job with `continue-on-error` defaulting to true, so a precedence or message regression can merge green. This is pre-existing CI tiering found in the 2026-10-12 re-review.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Tenants and Hexalith.Builds repository CI workflows.

## Deferred from: code review of spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md (2026-10-13)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Make an explicit `hexalith-module down --run-id` stop the named run even when the manifest changed after `run`.
  evidence: Both the v1 path (`ModuleCommandExecutionService.cs:172-209`) and the new v2 path (`:958-969`) look up runs by the current manifest hash. An explicit run ID missing from those matches returns `completed`/HXI001 with exit 0 while the run keeps running. Fix both paths together: when a valid run ID is supplied, read its state directly, and distinguish "no such run" from "already cleaned up".
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`ModuleCommandExecutionService.cs`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Pin the Memories infrastructure images through the Builds catalog.
  evidence: The Platform model adds `redis/redis-stack:latest` and `falkordb/falkordb:latest` (`PlatformAppModel.cs:118-119`), while the run Redis is digest-pinned through `CompositionToolchainPins`. The Memories owner AppHost uses the same untagged images (`Program.cs:138,279`). Neither image has a catalog entry, and the registry preflight skips both, so runs are not reproducible.
  triage: skipped 2026-12-13 (blocked). Requires adding Memories `redis-stack` and `falkordb` image pins to the external Hexalith.Builds catalog (`PlatformVersionCatalog` currently exposes only `RedisImage`/`RedisImageTag`/`RedisImageDigest`).
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Make explicit down by run ID independent of the current manifest hash in both v1 and v2.
  evidence: Both command paths first select states by the manifest's current hash; after a manifest edit, the named running state is absent from that filtered set and the command reports completed/HXI001. The existing v1 behavior and the new v2 behavior need one shared correction.
  triage: skipped 2026-12-13 (blocked). Duplicate of the preceding `hexalith-module down --run-id` item; owned by external Hexalith.Builds repository (`ModuleCommandExecutionService.cs`).

## Deferred from: code review of spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md, fourth pass (2026-10-13)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Bound the writer-protocol cutover after the gateway first answers, and report its timeout without stopping the file AppHost (Story 1.8 deadline policy).
  evidence: `CompositionWriterProtocolCutover.ActivateAsync` starts its 2-minute bound before endpoint allocation, so the gateway's Debug `dotnet run` build falls inside it. In the file entry, `PlatformGatewayStartup` (`PlatformGatewayStartup.cs:12`) lets the `TimeoutException` fault a `BackgroundService`, whose default `StopHost` ends the AppHost on a slow cold start. The signed runner reports HXR027 under the same pre-existing bound.
  triage: skipped 2026-12-13 (blocked). Primary cutover timeout start lives in external Hexalith.Builds (`CompositionWriterProtocolCutover.ActivateAsync`); requires coordinated Builds + Story 1.8 deadline-policy change.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Realign the file-entry `Aspire.AppHost.Sdk` pin with the Builds catalog.
  evidence: On `main`, `eng/verify-platform-pins.py` exits 1: `apphost.cs:2` selects 13.6.0 and the Builds catalog at `e3be1d4` selects 13.6.1. The drift came from a Builds pointer bump after Story 1.6. Platform has no CI that runs the check, so only `eng/verify-agents-host.sh --mode LocalScaffold` shows it.
  status: superseded (2026-12-13)
  resolution: `apphost.cs` Aspire.AppHost.Sdk pin already matches the Builds catalog (Aspire 17.0.0); `python3 eng/verify-platform-pins.py` exits 0.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Verify that package-mode container servers can reach their host-run Dapr sidecars (unverified; medium if true).
  evidence: `PlatformAppModel.cs:236` sets `DAPR_HTTP_ENDPOINT`/`DAPR_GRPC_ENDPOINT` only on project resources, and container servers use a fixed HTTP target port of 8080 (`:174`). Package mode refuses until the owners release v2 declarations, so no run has exercised this. Settle it with the first live package-mode run.
  status: superseded (2026-12-13)
  resolution: Verified by `PlatformMemoriesContainerTransportTests.GeneratedContainerSidecarRetainsOriginsCredentialsAndGatewayReadinessAsync`, which confirms container servers receive container-network `DAPR_HTTP_ENDPOINT` via Aspire `EndpointReference` to the host-run Dapr sidecar and bind `EventStore__CommandGateway__BaseAddress` to it.

- source_spec: `_bmad-output/implementation-artifacts/spec-timesheets-staging-upgrade-handoff.md`
  summary: Bind upgrade preparation source hashes to an immutable source archive or retained canonical VCS snapshot before operational audit consumes them.
  evidence: The pre-existing recorder retains only hashes; local source replacement can make consumed preparation bytes unavailable for later reproduction. The current change binds selection to its consumed snapshot but grants no execution authority.
  status: done 2026-12-13
  resolution: `eng/kubernetes-upgrade/prepare.py` now reads every preparation source and inspected `--backup-bundle` record once via `read_source_bytes` (refusing symlinks, intermediate symlinks, non-regular files, and mid-read stat changes), atomically stages and verifies a deterministic owner-only (`0600`) `ZIP_STORED` `preparation-sources.zip` containing the exact consumed source bytes under `project/<posix-path>` (excluding private bundle files and `.sig` files), binds `sourceArchive`/`sourceArchiveSha256`/`sourceArchiveMembers` in `attempt.json` and every `hop-gate-*.json` plus `archiveMember` in `targetLineage`/`procedureLineage`, covers `preparation-sources.zip` in `SHA256SUMS`, exposes read-only `verify_source_archive(directory)`, and keeps all mutation gates closed and unsigned; documented in `eng/kubernetes-upgrade/README.md` and verified with `eng/kubernetes-upgrade` (`test_prepare.py` 30/30, suite 74/74) and `eng/cluster-management/test_prepare_retirement.py` (31/31).

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Reject nonpositive NuGet publication verification attempt counts and invalid retry delays.
  evidence: Builds Tools/publish-g4-tool-packages.ps1 accepts zero or negative HEXALITH_NUGET_VERIFY_ATTEMPTS, skips every remote verification iteration and returns success; introduced by later release tooling commit 01dfb16.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`Tools/publish-g4-tool-packages.ps1`).

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Correct Timesheets deployment preparation's stale claim that Development composition has no Timesheets binding.
  evidence: eng/timesheets-deployment/prepare.py hosted-composition blocker and retained plan.json contradict the later local host binding and its qualification documentation; hosted release qualification remains absent.
  status: done 2026-12-13
  resolution: Updated the `hosted-composition` blocker in `eng/timesheets-deployment/prepare.py` to state accurately that only an opt-in Development/source Timesheets host binding exists (inert by default; documented in `eng/timesheets-deployment/local-host-binding-qualification.md`) while hosted/staging composition and release qualification remain absent and staging stories 4.14–4.17 and 4.22 remain unfinished, preserving all blocked/denial gates (`acceptance: "FAIL"`, `deploymentAuthorized: false`, `activationAuthorized: false`, `qualifiedHostedBinding: false`, `activeCompositionChanged: false`, `status: "missing"`); also updated `SOURCE_FILES` in `prepare.py` to the migrated v7 Timesheets checkpoint path (`_bmad-output/initiative-timesheets/archive-v6/3-6-resume-checkpoint.md`), preserved immutable historical `eng/timesheets-deployment/plan.json` unchanged (`04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`, asserted by `TimesheetsEnrollmentTests` and pinned in `local-host-binding-qualification.md` and `staging-dependency-handoff.md`), documented that historical-snapshot distinction in `eng/timesheets-deployment/README.md`, added `test_hosted_composition_blocker_reflects_opt_in_dev_binding_and_missing_hosted_qualification` in `eng/timesheets-deployment/test_prepare.py`, and verified with `eng/timesheets-deployment` unittest suite (50 passed, 24 `test_hosted_chart.py` skipped without `HELM_BIN`, 0 failed, 0 errors; `test_prepare.py` 33/33) and `TimesheetsEnrollmentTests` (6/6).

## Deferred from: code review of spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md, sixth pass (2026-10-14)

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Mark the Timesheets deployment's hash-bound files `-text` so `autocrlf` checkouts keep their recorded SHA-256 values.
  evidence: `eng/timesheets-deployment/plan.json:52` records the sha256 of `hexalith.module-manifest.v2.json`, and `prepare.py:19,145-165` hashes working-tree bytes, including its own. `.gitattributes` covers only `src/Hexalith.Platform.Composition/Declarations/*.json`. Pre-existing in Timesheets enrollment work (`ce6f2d3`).
  status: done 2026-12-13
  resolution: Appended `-text` rules to `.gitattributes` (without altering existing rules or changing any tracked file bytes) covering all 27 previously unmarked Platform-owned Timesheets hash-bound files across `prepare.platform_input_paths` (`eng/timesheets-deployment/hexalith.module-manifest.v2.json`, `eng/timesheets-deployment/prepare.py`, `eng/method_ticket_status.py`, `.gitmodules`, `src/Hexalith.Platform.Composition/PlatformDeclarationSet.cs` while preserving its existing CRLF `whitespace` attribute, `src/Hexalith.Platform.Composition/PlatformServerBindings.cs`, `_bmad-output/initiative-platform/initiative-platform.md`, `_bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md`, the staging epic doc, `tickets/tickets.toml`, and `tickets/*-plan.md`) plus retained `eng/timesheets-deployment/plan.json` (while `Declarations/*.json` and `eng/timesheets-deployment/history/*.json` were already `-text`, and `references/*` paths live in submodules outside Platform's `.gitattributes`); added `test_platform_hash_bound_files_are_marked_no_text_in_gitattributes` and `test_autocrlf_checkout_preserves_hash_bound_file_bytes_and_plan_hashes` in `eng/timesheets-deployment/test_prepare.py` verifying `git check-attr text` (`text: unset` on all 31 Platform-owned paths) and a real `git clone -c core.autocrlf=true` checkout with an unmarked LF negative-control file; verified with `eng/timesheets-deployment` unittest suite (52 passed, 24 `test_hosted_chart.py` skipped without `HELM_BIN`, 0 failed, 0 errors; `test_prepare.py` 35/35), `TimesheetsEnrollmentTests` (6/6), and unchanged `eng/timesheets-deployment/plan.json` SHA-256 (`04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`).


## Deferred from: Story 1.6 build review, seventh pass (2026-10-14)

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Publish retirement preparation attempts atomically after every record and checksum is complete.
  evidence: The concurrent Story 4.27 preparer creates the final immutable attempt directory before writing its archive and records; attempt.json records preparationComplete=true before later writes and checksum verification. A write failure leaves a partial attempt and blocks retry under the same ID. This is separate retirement-preparation work.
  status: superseded (2026-12-13)
  resolution: `eng/cluster-management/prepare_retirement.py:393-417` already stages into a private staging directory, writes and verifies `preparationComplete=False`, atomically replaces `attempt.json` (`preparationComplete=True`) and `SHA256SUMS` via `os.replace`, verifies the complete packet, reserves the destination directory, and publishes atomically via `os.rename(staging, destination)` (covered by `eng/cluster-management/test_prepare_retirement.py`, 31/31 passing).

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Retain distinct preflight, postflight and storage evidence paths for each Kubernetes upgrade hop.
  evidence: eng/kubernetes-upgrade/prepare.py assigns pre-upgrade-health.json, post-upgrade-health.json and dynamic-storage-proof.json to both hop records. Fresh second-hop evidence can replace retained first-hop evidence. This predates declaration-composition corrections and belongs to the separate upgrade workflow.
  status: done 2026-12-13
  resolution: `eng/kubernetes-upgrade/prepare.py` now replaces shared unsuffixed health/storage operational files with distinct per-hop and per-storage-phase reserved files (`pre-upgrade-health-<from>-to-<to>.json`, `post-upgrade-health-<from>-to-<to>.json`, `dynamic-storage-proof-<from>-to-<to>-before-hop.json`, `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`) via `hop_evidence_paths(hop)`, scopes `collection_requirements` per hop and storage phase, binds each `hop-gate-<from>-to-<to>.json` (`preUpgradeHealth`, `preHopStorage`) and `minor-hop-<from>-to-<to>.json` (`postflightEvidenceHashes`, `postHopStorage`) strictly to its own paths while keeping all gates closed/unsigned and preserving historical Hop 1/Hop 2 closeout `post-upgrade-health.json` lineage unchanged, and enforces per-hop distinctness, metadata/scope agreement, and rejection of legacy shared filenames in `_verify_per_hop_evidence_bindings` called by `verify_source_archive(directory)` (and stage-checked before atomic publish); updated `eng/kubernetes-upgrade/README.md` and `eng/kubernetes-upgrade/test_prepare.py`, verified with `eng/kubernetes-upgrade` (`test_prepare.py` 32/32, full suite 76/76) and `eng/cluster-management/test_prepare_retirement.py` (31/31).

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Refuse retirement metadata audits when a nested directory cannot be enumerated.
  evidence: The concurrent eng/cluster-management/prepare_retirement.py uses os.walk without onerror, which silently ignores inaccessible nested subtrees; the resulting audit can omit metadata while the attempt reports preparationComplete=true. This belongs to the separate retirement-preparation workflow.
  status: superseded (2026-12-13)
  resolution: `eng/cluster-management/prepare_retirement.py:193` already passes `onerror=traversal_error` to `os.walk(root, followlinks=False, onerror=traversal_error)`.

## Deferred from: code review of spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md (2026-10-14)

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Non-tenants sidecars receive a null Dapr config in local (non-run) mode.
  evidence: PlatformAppModel.cs:269 sets `Config = ... : options.RunPlan?.DaprConfigPath`. Unverified medium; settle by checking whether Memories/Timesheets need access control without a run plan.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Composition/PlatformAppModel.cs` now unconditionally renders local discovery configuration when `options.RunPlan is null` and binds `Config = Path.Combine(rendered, "accesscontrol." + server.AppId + ".yaml")` for every sidecar in both local and run modes.

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Run signing-key configuration iterates a literal six-server list.
  evidence: PlatformAppModel.cs:67-81; an extra selected server (Timesheets) gets no plan signing key. Low.
  status: done 2026-12-13
  resolution: Replaced the hardcoded server array in `PlatformAppModel.RunnerConfiguration` with dynamic selected-server derivation `(string signingKey, bool useGeneratedRealm, IEnumerable<string> servers)` emitting `Authentication:JwtBearer:*` for every selected server and `EventStore:Authentication:*` + `Jwt:SigningKey` only for selected `tenants/domain` and `tenants/api`; carried the signing key in memory on `[JsonIgnore] internal string? PlatformCompositionOptions.RunnerSigningKey` from `PlatformAppModel.ComposeRun` (failing closed on null/whitespace `signingKey` when `!useGeneratedRealm`) and `PlatformNativeBuildProducer`, resolved it against `PlatformApplicationGraph.Workloads` in `PlatformServerBindings.Resolve` and `PlatformLocalProfile.Bind` (preserving `options.Configuration` > runner defaults > `local-profile.json` precedence), folded `RunnerSigningKey` and `UseGeneratedRealm` into `PlatformPartiesRunProof.Digest` and `PlatformFixturePackageQualification.ConfigurationHash` with a domain separator, and added `tests/Hexalith.Platform.Composition.Tests/PlatformRunnerConfigurationTests.cs` (10/10 passing) plus `PlatformPartiesRunProofTests` (41/41), `PlatformFixturePackageQualificationTests` (12/12), `PlatformNativeTestPreparationTests` (22/22), `TimesheetsEnrollmentTests` (6/6), and `eng/test_tuple_collectors.py` + `eng/test_tuple_sdk_suites.py` (12/12).

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Timesheets composition lives in the Platform model beyond story 1.6's scope; carried SDK 13.6.0 drift and `latest` Memories images re-confirmed.
  evidence: Delivered by separate Timesheets specs; R5-E6 and the `latest` image deferral already in the ledger.
  status: superseded (2026-12-13)
  resolution: Duplicate observational note; SDK 13.6.0 drift was superseded at L704, Memories `latest` image pinning is already tracked as blocked at L689, and opt-in Development Timesheets composition is intentional.

- source_spec: `spec-1-6-compose-environments-from-declarations-with-one-platform-aspire-model.md`
  summary: Enable package-mode composition when owners release v2 declarations.
  evidence: `ReleaseSnapshotHashes` is empty by design, so package mode refuses today. When the first owner ships a v2 declaration release, populate the Platform release snapshot hashes and add a positive package-mode test.
  status: superseded (2026-12-13)
  resolution: `CompositionDeclarationOptions.DefaultReleaseSnapshotHashes` is already populated for released v2 declarations and positive package-mode composition tests are covered in `PlatformAppModelReviewTests`, `PlatformCompleteEnvironmentTests`, and `PlatformQualificationPackageFixture`.

## Deferred from: Story 1.7 parent diff audit (2026-10-15)

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Qualify concrete EventStore projection notification delivery for the selected local pubsub provider.
  evidence: EventStore's established subscriber pattern is `*.*.projection-changed` at `/projections/changed`; publishers produce concrete tenant/projection topics. Pinned components-contrib Redis v1.18.2 Subscribe passes req.Topic to XGroupCreateMkStream and XReadGroup rather than expanding wildcards (https://github.com/dapr/components-contrib/blob/v1.18.2/pubsub/redis/redis.go#L127). Story 1.7 preserves the exact owner binding and local Direct transport default, and does not claim wildcard fan-out. The live fixture publishes a concrete topic (204) and observes no callback within two seconds; evidence is retained under evidence/story-1-7/audit/security/projection-observation.json. Resolve the owner/provider topic contract in follow-up messaging work without inventing a provider exception here.
  triage: skipped 2026-12-13 (blocked). Requires an owner/provider wildcard topic contract decision between external Hexalith.EventStore (`*.*.projection-changed`) and the Redis Dapr pubsub provider.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Verify whether declared application health plus authenticated outbound sidecar health needs an additional safe invocation-readiness check.
  evidence: Independent finding B6 is medium if true but unverified: all applications are checked before the new outbound probe, and no reachable wrong-channel or name-discovery failure was demonstrated. A controlled healthy-app/broken-permitted-invocation fixture would settle the claim; preserve explicit ACL policy without inventing startup grants.
  triage: skipped 2026-12-13 (blocked). Outbound sidecar readiness probing lives in external Hexalith.Builds (`RunReadiness`) and requires a live controlled broken-invocation fixture and cross-repo ACL/readiness policy decision.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Add catalog-version preflight for the file entry when it uses ambient global Dapr tools.
  evidence: Independent finding B8 confirms the pre-existing global CLI/runtime fallback when HEXALITH_DAPR_HOME is absent; the current live commands provide pinned tools explicitly. Validate ambient selection before launch in the owning toolchain/startup work without weakening the Builds catalog.
  status: done 2026-12-13
  resolution: Added `PlatformAmbientDaprPreflight` validating ambient `dapr --version` (with `DAPR_RUNTIME_PATH`) and `{ambientHome}/.dapr/bin/daprd --version` against `CompositionToolchainPins.{DaprCliVersion,DaprRuntimeVersion}`, wired from `apphost.cs` via `PlatformAppModel.ComposeEntry(builder, validateAmbientDaprTools: true)` across default, Works preview, and Development Agents local-run paths before workspace/port/resource side effects, with coverage in `PlatformAmbientDaprPreflightTests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-runtime-delivery.md`
  summary: Pin prepared Dapr environments to declarative subscriptions and assert the scheduler lock bind mount.
  evidence: Story 1.7 composition sets `Dapr__DeclarativeSubscriptions` and passes a scheduler data directory. The prepared-environment tests do not read that flag, and the scheduler tests do not assert a `/var/lock` bind mount of `scheduler-data`. This secrets delivery did not edit those files.
  status: superseded (2026-12-13)
  resolution: `tests/Hexalith.Platform.Composition.Tests/PlatformAppModelTests.cs:229-231,278` and `PlatformAppModelReviewTests.cs:568,597-599` already assert both `Dapr__DeclarativeSubscriptions == "true"` and the `/var/lock` bind mount pointing to `scheduler-data`.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-runtime-delivery.md`
  summary: Reject empty or wildcard invocation verbs, unsupported dead-letter strategies, and ambiguous topic matches in local Dapr binding render.
  evidence: `PlatformDaprBindings` still copies verbs without an allow-list, uses `First` for a dead-letter topic, and drops unknown servers. Those branches belong to the pre-existing story 1.7 binding work.
  status: done 2026-12-13
  resolution: Hardened `PlatformDaprBindings.Resolve` to fail closed with `InvalidDataException` on non-allow-listed/empty/duplicate invocation verbs, invalid invocation callers/paths, unsupported or malformed `deadLetter.strategy`, missing/ambiguous/wildcard/self-referencing `"topic"` dead-letter targets, duplicate `(appId, component, physicalTopic)` subscriptions or invalid topic/route fields, and unknown or disallowed disabled servers across `runtime.dapr[].servers`, `surfaces.interfaces[].server`, and `integration.topics[].subscription.server`, with coverage in `PlatformDaprBindingsValidationTests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-runtime-delivery.md`
  summary: Keep local Dapr fixture cleanup from aborting when a sidecar exits before SIGTERM.
  evidence: `eng/test-local-dapr-security.py` calls `os.killpg` after `poll()` without catching `ProcessLookupError`. The fixture predates this secrets delivery.
  status: superseded (2026-12-13)
  resolution: `eng/test-local-dapr-security.py:209-218` already catches `ProcessLookupError` around both `SIGTERM` and `SIGKILL` `os.killpg` calls.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-runtime-delivery.md`
  summary: Keep the offline recovery verifier from hashing unlisted private-key names and from waiting forever on a live parser child.
  evidence: `eng/recovery-preparation` was already in the working tree. `secret_path` does not refuse `.p12` or `id_ecdsa`, and the static preflight failure path can wait on a child without the success-path deadline.
  status: done 2026-12-13
  resolution: Extended `secret_path` in `eng/recovery-preparation/verify_packet.py` to refuse `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` (case-insensitively, excluding `.pub` public keys) before any file bytes are read or hashed, and bounded the post-`SIGKILL` `child.wait` in `eng/recovery-preparation/static_transport_preflight.py` (`run_view`) with `REAP_TIMEOUT_SECONDS = 2`, converting `subprocess.TimeoutExpired` into a fixed sanitized `Refusal` while always closing child pipes and the sealed `memfd`, with regression coverage in `test_verify_packet.py` and `test_static_transport_preflight.py`.

## Deferred from: code review of spec-1-7-ratify-local-dapr-conventions-and-bind-component-names (2026-10-15)

- Run-plan placement/scheduler ports ignored; fixed mTLS control-plane ports (`51005`, `51006`, Sentry `50001`) collide across concurrent runs. Already disclosed as out of scope.
  status: superseded (2026-12-13)
  resolution: `PlatformAppModel.cs` now uses `options.RunPlan?.Ports.Placement ?? localPorts.Placement`, `options.RunPlan?.Ports.Scheduler ?? localPorts.Scheduler`, and `localPorts.PlacementHealth` for Sentry instead of fixed colliding control-plane ports.
- (unverified medium) Declarative-only subscription mode: owners with attribute-only subscriptions and no explicit binding lose delivery, and projection wildcard `*.*.projection-changed` delivery on Redis is unproven. Settle by diffing owner `[Topic]` attributes against rendered subscriptions plus a live wildcard assertion.
  triage: skipped 2026-12-13 (blocked). Duplicate/extension of L776; requires external owner `[Topic]` contract resolution and live Redis wildcard verification.
- (unverified medium) Deleted reference ACL grants for `eventstore-admin`, `sample-blazor-ui`, `sample-api`; confirm no selected topology still loads those callers.
  status: superseded (2026-12-13)
  resolution: Confirmed `sample-blazor-ui` and `sample-api` are absent from `src/` and `DaprComponents/`, and `eventstore-admin` is loaded only by `WorksPreviewModel` using dedicated `DaprComponents/accesscontrol.eventstore-admin.yaml` and `accesscontrol.yaml` rather than `DaprComponents/reference/`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Pinned Dapr ACL concrete path rules also match descendant paths; exact-path isolation needs an owner/provider decision.
  evidence: Dapr v1.18.2 pkg/config/acl_trie.go Search returns node.Data before consuming descendants; endpoint authentication remains required. This provider behavior predates the story and existed under the earlier permissive policies.
  triage: skipped 2026-12-13 (blocked). Upstream Dapr v1.18.2 `acl_trie.go` matching behavior requiring an external owner/provider policy decision.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 signing must require explicit absence before effect-sign after a parsed query.
  evidence: R2-B8/R2-E1: DaprSigningProviderAdapter.ResolveAsync falls through from non-Signed parsed proof to effect-sign; independent commit 26628896b4fc7b70337c22b4ee34a4b6b0edc6d8 predates resumed Story 1.7 work.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs:116` already requires explicit `SecretsProof.Absent(current.Proof, body, configuration.CapabilitySignerReference, "query-sign", ...)` before proceeding to `effect-sign`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 revocation authentication must bind the complete requested envelope.
  evidence: R2-B9: DaprRevocationAuthenticatorAdapter accepts only subset echoes then constructs authorization for the full requested envelope; independent EXT-SECRETS-1 commit, not caused by Story 1.7.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs:57-64` already sends the full envelope fields including `revocationRevision` and `trustProfileRevision` and verifies complete request binding via `SecretsProof.Authorized(proof, body, ...)`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 compromise receipts must bind revocation and trust-profile revisions.
  evidence: R2-B10: DaprCompromiseRegistrarAdapter omits both revisions from requests and receipt checks; independent EXT-SECRETS-1 commit.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs:322-323,339-340` already includes `revocationRevision` and `trustProfileRevision` in requests and verifies both with `SecretsProof.SameInteger` on receipts.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 invocation responses need a small bound before buffering.
  evidence: R2-E2: DaprSecretsInvoker default buffered SendAsync precedes SecretsProof size validation, allowing excessive memory allocation up to framework buffering limits; independent adapter work.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/SecretsDapr.cs:61-66` already uses `HttpCompletionOption.ResponseHeadersRead`, checks `ContentLength > maximumBytes`, and reads via `ReadBoundedAsync`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Recovery inventory must refuse id_ecdsa and .p12 private-material names before reading bytes.
  evidence: R2-E5: eng/recovery-preparation/verify_packet.py secret_path does not recognize these names, while inventory hashes every admitted regular file; independent recovery work present on activation.
  status: superseded (2026-12-13)
  resolution: Duplicate of L796; resolved in commit `2f3131d2` (`verify_packet.secret_path` refuses `.p12`, `.pfx`, `id_ecdsa*`, and `id_dsa*` before reading bytes).

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Verify whether recovery static preflight can block indefinitely while reaping a killed parser (medium, unverified).
  evidence: R2-E6: run_view calls child.wait without a timeout after SIGKILL. A fixed-parser/process fixture remaining unreapable after termination would settle reachability; independent recovery work.
  status: superseded (2026-12-13)
  resolution: Duplicate of L796; resolved in commit `2f3131d2` (`static_transport_preflight.run_view` bounds post-`SIGKILL` `child.wait` with `REAP_TIMEOUT_SECONDS = 2` and converts `TimeoutExpired` into a sanitized `Refusal`).

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 compromise receipts must accept valid durable key blocks with no affected batches.
  evidence: R3-B4: the adapter rejects affectedBatchIds=[] although EventStore's actual revocation owner persists it and the custody subscriber accepts it, preventing completion and guard mirroring. Independent adapter commit 26628896b4fc7b70337c22b4ee34a4b6b0edc6d8 predates this resumed story.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs:333-341` already accepts empty `affectedBatchIds` arrays (`batches is not null` with distinct check, no `Length > 0` rejection).

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 transition admission and recovery must bind independently retained prospective bytes.
  evidence: R3-B5: DaprInventoryAuthorityAdapter.TransitionBody drops AnchoredStateTransition.TargetBytes although the authority contract requires exact byte retention/verification; different byte arrays generate the same request. Independent EXT-SECRETS-1 code, unchanged by this story.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprInventoryAuthorityAdapter.cs:110-118` already validates `transition.TargetBytes` SHA-256 against `TargetDigest` and sends `body["targetBytes"] = Convert.ToBase64String(transition.TargetBytes)`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 final decision authority checks must bind the actual approver cohort, issuance time and exact published profile.
  evidence: R3-B6: VerifyAuthorityBoundaryAsync omits those manifest/profile fields despite its coherent current authority contract; earlier separate reads cannot supply the missing final check. Independent EXT-SECRETS-1 code.
  status: superseded (2026-12-13)
  resolution: `src/Hexalith.Platform.Secrets.Runtime/DaprDecisionAuthorityAdapter.cs:71-82` already serializes the full `profile` and `canonicalManifest` (containing approver cohort and issuance time) into `query-decision-boundary`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 inventory and decision authorization must require an affirmative fresh outcome in addition to echoed identity fields.
  evidence: R3-B7: Echoes/EchoAsync return true after field equality without checking a denial/revocation status or current validity. Matching request echoes with a rejected authority state therefore authorize calls. Independent EXT-SECRETS-1 code.
  status: superseded (2026-12-13)
  resolution: `DaprInventoryAuthorityAdapter.EchoAsync` and `DaprDecisionAuthorityAdapter.EchoAsync` already verify affirmative fresh status via `SecretsProof.Authorized(proof, body, _session.Clock.GetUtcNow())` and reject `"absent"`.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: EXT-SECRETS-1 replay, compromise and transition mutations must require explicit request-bound absence rather than an empty proof.
  evidence: R3-B8: CapabilityIdentity.Absent accepts proof.Count == 0 and its callers proceed to effects. Empty JSON establishes neither an outcome nor the request identity. Independent EXT-SECRETS-1 code.
  status: superseded (2026-12-13)
  resolution: `SecretsProof.Absent` (`src/Hexalith.Platform.Secrets.Runtime/SecretsProof.cs:75-76`) already requires explicit `proofType == "absence"`, `status == "absent"`, `authorityReference`, `queryMethod`, and request-bound echoes across replay, compromise, signing, and transition adapters.

- source_spec: `spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md`
  summary: Investigate intermittent signed source startup failures before claiming reliable cold startup.
  evidence: The resumed 2026-10-16 run retained HXR025 failures at eventstore Waiting/FailedToStart and tenants-api Finished; a control-plane snapshot also showed an unhealthy Sentry health check despite initialization logs. All six sequential owner builds passed, followed eventually by passing technical (44.488 s) and six-server (119.514 s) signed smokes without a startup code change. No single cause is established; a controlled cold/warm reproduction with retained resource health and bounded build exceptions would settle it. See evidence/story-1-7/resumed-20261016T074246Z/verification.md.
  triage: skipped 2026-12-13 (blocked). Requires live cold/warm signed Builds source smoke investigation with Docker + Dapr runtime.

## Deferred from: code review of spec-1-7-ratify-local-dapr-conventions-and-bind-component-names.md (2026-10-16)

- Real Dapr ACL matching is verified only by gated live tests (`HEXALITH_PLATFORM_BUILDS_LIVE_SMOKE=1`); no default-run check. Needs Docker + Dapr runtime in a documented release gate.
  triage: skipped 2026-12-13 (blocked). Requires Docker + Dapr runtime in a documented release gate.
- Live fixture never asserts `callbackObserved`; declarative mode drops all programmatic `[Topic]` endpoints. Unverified medium; settle by asserting a non-wildcard projection callback.
  triage: skipped 2026-12-13 (blocked). Requires live Docker + Dapr fixture run and external EventStore topic contract decision.
- Live evidence bypasses Platform-composed Aspire sidecars (direct `daprd` + stubs). Unverified medium; settle with a signed Builds source smoke that asserts invocation and delivery.
  triage: skipped 2026-12-13 (blocked). Requires a live signed Builds source smoke run with Docker + Dapr runtime.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-exact-target-runtime-qualification.md`
  summary: Verify the independently installed caller authenticator accepts the exact serialized Dapr qualification request and current isolated scope.
  evidence: Unverified medium concern from R2-B4; the source exposes HttpContext authentication but no installed owner implementation or returned credentials/identity mechanism exists. Only an independent owner enrollment and serialized transport proof can settle it. Live remains blocked; the user requested the source candidate and provisioning blockers.
  triage: skipped 2026-12-13 (blocked). Requires independent external owner caller authenticator enrollment and live serialized transport proof.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Per-resource and invocation probes still fail at fixed 90-second and 45-second caps while the effective startup deadline can be longer.
  evidence: `RunReadiness` cancels each resource probe at 90 seconds and each invocation probe at 45 seconds. Those caps predate story 1.8, which replaced the engine and AppHost five-minute bounds. A resource that becomes ready after the probe cap but inside a declared override still fails.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Attaching startup-task output readers after the process starts may collapse a fast exit into HXR020.
  evidence: Unverified medium. `BeginOutputReadLine` and `BeginErrorReadLine` sit outside the start try, but the existing `exit 1` task test still names the task. A process that exits before those readers attach would settle whether `InvalidOperationException` escapes `RunAsync`.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionStartupTasks`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The offline owner-evidence plans say a tool status of none grants permission to execute.
  evidence: PLAN.md, PLAN-v2.md, and PLAN-v3.md line 142. Those files predate this provisioning run. The closed operational gate in the same plans contradicts that sentence.
  triage: skipped 2026-12-13 (blocked). Referenced offline owner-evidence handoff files (`PLAN.md`, `PLAN-v2.md`, `PLAN-v3.md`) are external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The owner-evidence handoff still asks for trust-root-establishment.json after the clarification said not to manufacture it.
  evidence: README.md, REVIEW.md, DOCUMENT-CHECKS.json, and PLAN-v3.md do not link OWNER-TRUST-CLARIFICATION-20261016t130702z.md. Pre-existing handoff text.
  triage: skipped 2026-12-13 (blocked). Referenced offline owner-evidence handoff files (`PLAN-v3.md`, `DOCUMENT-CHECKS.json`, `OWNER-TRUST-CLARIFICATION-20261016t130702z.md`) are external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The sole-owner clarification does not forbid the named producer from also being the independent reviewer.
  evidence: OWNER-TRUST-CLARIFICATION-20261016t130702z.md names Jérôme Piquot as proposed producer and leaves the reviewer unidentified. Pre-existing clarification.
  triage: skipped 2026-12-13 (blocked). Referenced `OWNER-TRUST-CLARIFICATION-20261016t130702z.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The sole-owner clarification cites historical signatures and public-material classes without identifiers or a file map.
  evidence: OWNER-TRUST-CLARIFICATION-20261016t130702z.md gives no path, fingerprint, or record id for the eight recovery signatures and does not map its four classes onto the plan's PEM and trust-root names. Pre-existing clarification.
  triage: skipped 2026-12-13 (blocked). Referenced `OWNER-TRUST-CLARIFICATION-20261016t130702z.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The clarification review calls an agent path an independent reviewer and records no digest.
  evidence: REVIEW-OWNER-CLARIFICATION-20261016t130702z.md names `/root/plan_edge_review` and stores no content digest. It also says the review establishes no owner authority. Pre-existing review note.
  triage: skipped 2026-12-13 (blocked). Referenced `REVIEW-OWNER-CLARIFICATION-20261016t130702z.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The owner-evidence plan does not separate authorization allow from HTTP 404 for selectors 20–23.
  evidence: PLAN-v3.md requires all 23 rights decisions to pass and separately requires typed 404 responses for selectors 20–23, without saying both results are required. Pre-existing plan.
  triage: skipped 2026-12-13 (blocked). Referenced `PLAN-v3.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: PLAN-v3's path-correction paragraph leaves the pronoun They without a clear subject.
  evidence: PLAN-v3.md line 571. The ENOENT sentence and REVIEW.md's rg exit 2 refer to the same missing file. Pre-existing wording.
  triage: skipped 2026-12-13 (blocked). Referenced `PLAN-v3.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: Owner-evidence role codes R, M, V, and H have no producer or reviewer in the role table.
  evidence: PLAN-v3.md uses those codes on the v4 blocker crosswalk. The common role table defines T, S, C, G, L, Q, P, A, and X only. Pre-existing plan.
  triage: skipped 2026-12-13 (blocked). Referenced `PLAN-v3.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The proposed owner-evidence implementation checks omit format, lifecycle, and request-budget limits already stated elsewhere.
  evidence: PLAN-v3.md items I1, I3, and I5, and dependency steps 7–10, do not restate those limits while later measurement remains described. Pre-existing plan.
  triage: skipped 2026-12-13 (blocked). Referenced `PLAN-v3.md` is external and absent from this repository.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-runtime-provisioning.md`
  summary: The owner-evidence preservation ledger and HTTP acceptance list omit the current HEAD delta and the named sanitizer and library inventory.
  evidence: PLAN-v3.md records HEAD b5e1caea in prose and tells P to include later commits, but the ledger table has no row for that delta. HTTP acceptance names sanitizer shapes and a nine-library inventory without listing them. Pre-existing plan.
  triage: skipped 2026-12-13 (blocked). Referenced `PLAN-v3.md` is external and absent from this repository.

## Deferred from: code review of spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics (2026-10-16)

- Startup task killed at the deadline may be reported as a task failure rather than a timeout (maybe-false, medium if true). Settle by running a task past a short deadline and reading the HXR021 text. CompositionStartupTasks.cs:160-165.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionStartupTasks.cs`).
- Startup task executable is resolved against the root manifest's repository root for every module (maybe-false). Settle by declaring a relative-path task in a dependency module. CompositionStartupTasks.Select.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionStartupTasks.cs`).
- Diagnostics directories (`state/diagnostics/<runId>`, `before-run/<guid>`) are created on every run and never pruned; needs a retention rule. CompositionEngine.StartAppHost.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionEngine.cs`).
- No test for debug-mode Package-to-Source coercion (ModuleCommandExecutionService.cs:85,968); reachable only via programmatic compositionOptions.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`ModuleCommandExecutionService.cs`).
- Debug attach to the app process rather than the `dotnet run` launcher: build in Debug and launch the output directly (RunTopology.cs:189). Separate story; decision 2C of the story 1.8 review.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunTopology.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Selected startup-task termination can exceed its selected-test stopping budget.
  evidence: R2-B4: the shared Kill helper can wait 10 seconds independently of the selected execution stopping timestamp; coordinate this with the selected-test lifecycle work.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (startup-task / selected-test lifecycle).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Selected-observation failure reports healthy services as unready and can suppress its real cause.
  evidence: R2-B6: RunReadiness passes accumulated healthy resources instead of CurrentUnready in the concurrent selected-observation failure branch.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness`).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Completed selected-test evidence accepts empty or unhealthy readiness observations.
  evidence: R2-B7: IsSelectedTestRun checks counts/reports/cleanup but does not require nonempty all-healthy resource observations.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`IsSelectedTestRun`).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Selected report cleanup can throw and leave raw report material in retained workspaces.
  evidence: R2-B8: unchecked File.Delete calls in finally can replace the intended refusal on IO/permission failure.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (selected-test report cleanup).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: OCI runtime verification omits opaque-directory whiteout semantics.
  evidence: R2-B10: an upper root .wh..wh..opq does not clear a prior daprd hash, unlike .wh.daprd.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionRuntimeArtifactVerifier`).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Concurrent selected-test assertions currently block module test compilation.
  evidence: R2-VO1: final solution build reports CS0841/CS0165 in ModuleTestSelectionTests before selectedRun/options are initialized; further analyzer errors are in SelectedObservationTests.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`ModuleTestSelectionTests` / `SelectedObservationTests`).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Functional observation object keys can retain exact handoff credentials.
  evidence: R2-VO2 (high): exact APP/DAPR credential comparison applies only to JSON string values. An inert reflection repro accepted a credential key and returned its raw bytes; script /tmp/story18-review-19m2i10g/observation-key-repro.ps1.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (selected-test observation credential sanitizer).

- source_spec: `_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Isolate the existing CLI version-metadata test's intermediate/reference outputs.
  evidence: `references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/Workspace/PlatformIdentityTests.cs:201` builds the real CLI project with `Version=9.9.9` and a temporary `OutputPath`, while updating its shared default `obj/Debug/net10.0/ref` assembly. After a full module suite, a subsequent `BuildProjectReferences=false` test-only rebuild compiled against CLI 9.9.9 while retaining the normal runtime DLL, producing 199 missing-assembly failures plus two consequent FIFO timeouts in `/tmp/story18-revision-final-tests.xml`. A normal complete solution build restores consistency; keep that build before verification and after the suite until the fixture also isolates intermediate outputs. Deferred as a pre-existing test-isolation issue; no source/pin change was made for it in Story 1.8.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`PlatformIdentityTests.cs`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Include nested build inputs in Works SDK producer qualification.
  evidence: R3-B3: adding src/Directory.Build.props to an inert selected SDK tree leaves runtime_source_snapshot's sourceFiles and inventory hash unchanged, although it changes compilation inputs. This is concurrent Works qualification work.
  status: superseded (2026-12-13)
  resolution: `eng/verify_works_producer.py:29-36` (`producer_source_files`) already walks `(root / "src").rglob("*")` and hashes every non-`bin`/non-`obj` regular file under `src/`, including nested `src/Directory.Build.props`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Resolve authoritative selected-test declarations before applying a provisional execution timeout.
  evidence: R3-B4: ModuleCommandExecutionService restricts ModuleTestExecutionBudget from the working-tree manifest before resolving its recorded direct-reference revision; Restrict only reduces the budget, so a stale short timeout cannot be restored after refresh.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`ModuleCommandExecutionService`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Bound selected terminal metadata reads and require regular files.
  evidence: R3-B6: CompositionEngine.CopySelectedMetadata uses synchronous File.ReadAllBytes on child-visible metadata paths; a FIFO can block terminal recording beyond the selected stopping budget.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionEngine.CopySelectedMetadata`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Reject special files and bound selected gate reads during renewal and closure.
  evidence: R3-B7: CompositionSelectedTestGate.Write rejects links and files above 4096 bytes but not FIFOs, then calls synchronous File.ReadAllBytes under _sync; cancellation and disposal can wait indefinitely.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionSelectedTestGate.Write`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Exercise selected-test observations at the real AppHost readiness boundary.
  evidence: R3-V1: the pre-verified review found no test registering ICompositionTestObservationProvider. Real RunReadiness tests therefore miss incomplete/foreign observation refusal and accepted serialization; selected command tests bypass the boundary with fixture readiness.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness` tests).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Verify the v2 Dapr app-channel invocation boundary during Platform readiness.
  evidence: R4-B2: the preserved baseline already probes /v1.0/healthz/outbound and direct module health separately. That does not exercise an authenticated app-channel invocation, so an incorrect app-channel credential can survive readiness. The protocol predates Story 1.8.
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness` readiness protocol).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Cover digest-only PostgreSQL requested image references in retention backend binding tests.
  evidence: R4-V1: pre-verified review found all four RetentionBackendBindsActualLoadedImageInsteadOfRequestedName cases use the tagged PostgresImage constant. No case exercises IsRequestedPostgres's supported digest-only branch; removing it leaves tests green and a supported backend observation incomplete.
  status: done 2026-12-13
  resolution: PlatformRetentionProfile.IsRequestedPostgres and BoundBackendImage already enforce both tagged (PostgresImage) and canonical digest-only (docker.io/library/postgres@sha256:<digest>) requested references while rejecting unapproved forms, so the gap was test-only; expanded PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName in tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs across tagged and digest-only requested forms (10 cases covering matching postgres@, library/postgres@, and docker.io/library/postgres@ RepoDigests plus wrong-digest, wrong-loaded-id, and missing-digest, asserting exact loaded image ID or null) and added RetentionBackendRejectsUnapprovedRequestedPostgresReferences (9 cases rejecting short/library digest-only refs, wrong digest, wrong repo, wrong registry, wrong tag, floating tag without digest, empty, and null), with removing the digest-only branch in IsRequestedPostgres failing all 3 positive digest-only cases (mutation-checked).

## Deferred from: code review of spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md (2026-10-17, chunk 1a)

- Debug rewrites only `mapping.Mode`; a package-origin mapping passed programmatically may fail in `Closure.Load` (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionDeclarationClosure.Load` / `ModuleCommandExecutionService`).
- Startup deadline is enforced between steps only; probes use their own timeouts (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness` / `CompositionEngine`).
- Startup task stdout/stderr discarded; failure reason lost (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`CompositionStartupTasks`).
- Dependency-module startup tasks resolve against the root manifest repository root (unverified).
  triage: skipped 2026-12-13 (blocked). Duplicate of earlier `CompositionStartupTasks.Select` item; owned by external Hexalith.Builds repository.
- Preserved diagnostics have no retention or cleanup policy.
  triage: skipped 2026-12-13 (blocked). Duplicate of earlier `CompositionEngine.StartAppHost` diagnostics retention item; owned by external Hexalith.Builds repository.
- Source-mode builds always use Debug; compare with baseline 5636b7f for plain `run` (unverified).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunTopology` / `ModuleCommandExecutionService`).

## Deferred from: code review of spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md (2026-10-17, chunk 1b)

- Control loop is sequential; stop/start-eventstore waits during a refresh poll (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (interactive run control loop).
- Refresh waits to the deadline for health-check-less non-sidecar runnable resources (unverified).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (`RunReadiness`).
- Infrastructure refresh test uses a Redis double, not Platform registrations (Platform test project blocked).
  triage: skipped 2026-12-13 (blocked). Owned by external Hexalith.Builds repository (Builds refresh test suite).

## Deferred from: code review of spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md (2026-10-17, group 2)

- `PlatformRetentionProfile.ObserveAsync` evidence logic is untested (Linux/Docker bound).
  status: done 2026-12-13
  resolution: Added minimal internal seams on PlatformRetentionProfile (`ProcRoot`, `ProcessRunner`, `RuntimeArtifactVerifier`) and PlatformMappedArtifact.Hash (`procRoot = "/proc"`), preserving exact production defaults, and added deterministic offline end-to-end tests in tests/Hexalith.Platform.Composition.Tests/PlatformRetentionObservationTests.cs covering happy-path observation (real Linux statx maps correlation, multi-hop procfs trees, real daprd symlinks, 0600 token-filtered access.json, Docker CLI/OCI verifier arguments, tagged and digest-only PostgreSQL bindings, TLSv1.3/TLSv1.2), deleted-mapping and statx-mismatch refusals, BoundBackendImage and uninspectable-image fail-closed paths before docker exec, unavailable/unapproved backend partial observations, negative runtime verification cases, and incomplete service/artifact observations.
- `eng/verify_works_host.py` `run_verification` tamper checks are untested.
  status: done 2026-12-13
  resolution: Added deterministic offline unit and end-to-end tamper/precondition tests in `eng/test_works_verifier_inputs.py` (`test_qualified_works_runtime_manifest_runtime_source_and_symlinks_are_rechecked`, `test_create_qualified_runtime_manifest_refuses_symlinks_missing_entry_and_source_mismatch`, `test_create_proof_runtime_manifest_refuses_symlinked_targets_and_incomplete_consumer`, `test_proof_runtime_manifest_and_managed_runtime_inventory_are_rechecked`) and `eng/test_verify_works_host.py` (`test_run_verification_refuses_non_empty_artifacts_directory_without_overwriting_evidence`, `test_run_verification_records_consumer_and_host_pin_failures_in_the_ledger`, `test_run_verification_refuses_rows_with_absent_published_producer_or_consumer`, `test_run_verification_verifies_and_forwards_platform_source_binding`, `test_run_verification_prepare_only_exits_zero_without_running_live_lanes`, `test_run_verification_records_called_process_error_in_the_ledger`, `test_run_verification_end_to_end_real_require_unchanged_inputs_rejects_mid_run_tamper`).
- Platform has no tests for the `CompositionDeclarationClosure` delegation (unverified medium).
  status: superseded (2026-12-13)
  resolution: `PlatformDeclarationSet` (`Load`, `Id`, `ValidateCompleteRunner`) delegation to `CompositionDeclarationClosure` is already covered across `PlatformCurrentPackageArtifactTests`, `PlatformMcpCliCatalogSelectionTests`, `PlatformAppModelReviewTests`, `PlatformCompleteEnvironmentTests`, `PlatformDaprBindingsTests`, and `PlatformAppModelTests`.
- Only `memories` waits for `telemetryPostgres` (unverified).
  status: superseded (2026-12-13)
  resolution: By design: `PlatformAppModel` matches module ID `memories` (so all `memories` servers wait for `telemetryPostgres`, verified in `PlatformRetentionProfileTests`), only `memories` declares `telemetry-state`, and `PlatformRetentionProfile.Select` activates exclusively for `memories/functional-retention`.

## Deferred from: code review of spec-1-8 (2026-10-17)

- Timeout report may have no resource names when no failure/progress document exists; unsafe names dropped from the list (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionEngine.ReportStartupTimeoutAsync` / `CompositionStartupFailure`).
- Engine `startup-failure.json` read skips run-id/schema/text re-validation (unverified).
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionStartupFailure` / `CompositionEngine`).
- Later `StartAsync` failure paths use `CleanupPreparedWorkspaceAsync` without preserving diagnostics (unverified medium).
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionEngine.CleanupPreparedWorkspaceAsync`).
- Retained-log writer is never disposed, uncapped, opened before the deadline check (concurrent retention work).
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionDiagnosticMirror` / `CompositionEngine` `AppHostLogPath` mirror writer).
- Cancelled-startup handler's `descriptorChildEntryAssemblyPath!` may be null (unverified).
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`ModuleCommandExecutionService` / `ModuleCommandApplication`).

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-provider-inventory-installation.md`
  summary: Preexisting authorized inventory HTTP receiver uses GetValue<string> on unvalidated JSON field types, yielding 500 for malformed authenticated requests. It is unchanged by this continuation; fix shape validation and HTTP regressions before enabling externally enrolled callers.
  evidence: Operational continuation review OB9. This source is unchanged from the previously reviewed registry/inventory installation.
  status: superseded (2026-12-13)
  resolution: Commit `9e863cf8` replaced every `GetValue<string>` call in `src/Hexalith.Platform.Secrets.Inventory/InventoryHttp.cs` with `QueryText(...)` using `JsonValue.TryGetValue(out string?)`, returning HTTP 503 on non-string JSON field types instead of HTTP 500.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-provider-inventory-installation.md`
  summary: Preexisting inventory/current-trust reads hardcode a 30-second server budget rather than shorter configured timeout. Existing custody adapter still bounds/releases no material after its deadline; enforce shorter source cancellation before enabling a shorter-budget authority.
  evidence: Operational continuation review OB10. This source is unchanged from the previously reviewed registry/inventory installation.
  status: done 2026-12-13
  resolution: Replaced hardcoded 30s server budgets with validated `(0, 30s]` `CallTimeout` budgets and end-to-end `CancellationToken` propagation across `DaprHmacCurrentTrust.ReadAsync`, `CurrentInventoryAuthority.GetCurrentProfileAsync`/`ResolveAsync`, `InventoryHttp` (`/query-profile`), `IDaprPlatformHmacAuthority.GetCurrentProfileAsync`, `DaprHmacAuthorityAdapter.GetCurrentProfileAsync`, `SecretsDaprSession.CallCoreAsync`, `DaprPlatformSigningProfileProvider.GetCurrent`, `DaprPlatformHmacKeyProvider.ResolveAsync`, and `CustodyBinding.ReadyAsync`, with `TimeProvider`-backed timers, late-fault observation, and post-deadline proof/key suppression; added offline unit tests in `IndependentHmacTrustTests`, `InventoryAuthorityTests`, `SecretsRuntimeAdapterTests`, `DaprPlatformHmacBindingTests`, and `CustodyTests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-isolated-provider-inventory-installation.md`
  summary: Preexisting repair_native_runtime.py can overwrite recorded nonzero writer replica counts on restart after scale-down. Preserve/reuse its original journal before any future repair invocation; the tool is not invoked in this continuation.
  evidence: Operational continuation review OE4. This source is unchanged from the previously reviewed registry/inventory installation.
  status: done 2026-12-13
  resolution: Serialized `repair_native_runtime.py` under `journal_lock` (`native-runtime-repair.lock`, refusing symlinks), added fail-closed `load_existing_journal` using `O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC` with regular-file/size/UTF-8/JSON/schema/writer-set/UID/non-negative-int-replica validation, preserved and reused existing journal writer counts across restarts after full or partial scale-down, switched first-run journal creation to `durable_write(..., create_only=True)`, and hardened `finally:` restore to attempt all preserved writers; added 12 offline unit test methods in `eng/ext-secrets-1/test_repair_native_runtime.py`.


- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Hosted metadata-token issuance lacks a durable pre-issuance recovery identity.
  evidence: R5-B1: create_metadata_credential issues an orphan token before durable_write and parses its response outside the cleanup block; a lost response or malformed success can leave an unrecorded token. Independent hosted-secret provisioning.
  status: done 2026-12-13
  resolution: Hardened `create_metadata_credential` in `eng/ext-secrets-1/install_current_inventory.py` under `journal_lock` (`metadata-credential-provisioning.lock`, refusing symlinks/non-regular files) with fail-closed existing-journal inspection (`O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC`, regular-file/size/UTF-8/JSON validation, refusing unresolved retries while archiving cleanly reconciled `RevokedAndPolicyRemoved` journals), durable pre-issuance recovery identity (`IssuanceStarted`, unique `issuanceId`, `displayName`, and OpenBao `meta` binding written via `durable_write` before `auth/token/create-orphan`), protected response parsing (`_parse_orphan_token_response`) inside the rollback block that revokes extractable `accessor` via `auth/token/revoke-accessor` (or `client_token` via `token revoke -self` when `accessor` is absent) and preserves `IssuanceUnknown` with recovery identity on lost/unparseable responses without leaking raw secrets, plus explicit `reconcile_pending_metadata_credential` recovery helper; added 12 offline unit test methods in `eng/ext-secrets-1/test_metadata_credential_provisioning.py`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Hosted Kubernetes resource creation needs intent journaling and identity reconciliation.
  evidence: R5-B2: Installer.create writes its resource ledger only after kube create returns, using non-atomic write_bytes. A lost create response or interrupted ledger write leaves an unrecorded resource. Independent hosted installation.
  status: done 2026-12-13
  resolution: Replaced non-atomic `Path.write_bytes` in `Installer.write` (`eng/ext-secrets-1/install_isolated_registry.py`) with `native_journal.durable_write` plus real-directory/filename/symlink/regular-file guards; hardened `Installer.create` under `journal_lock` (`resource-creation-journal.lock`) with fail-closed `O_NOFOLLOW` inspection of `resource-creation-journal.json` and `created-resource-references.json`, durable pre-create `CreationStarted` intent journaling with unique `hexalith.io/creation-intent-id` label (omitting Secret payloads/hashes), `CreationUnknown` preservation on lost/timed-out/malformed create responses without stdout leakage, and `CreationCommittedPendingLedger` -> atomic ledger write -> `Created` state transitions; added `Installer.reconcile_pending_creations()` to verify live Kubernetes ownership/identity (metadata-only `jsonpath` for Secrets), recover created resources into `created-resource-references.json`, mark non-committed `NotFound` intents `Absent`, and fail closed on conflicting/unowned live resources or missing committed resources; added 13 offline unit test methods in `eng/ext-secrets-1/test_install_isolated_registry_journaling.py`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Inventory readiness must enforce the same HMAC retirement invariants as key resolution.
  evidence: R5-B3: CurrentInventoryAuthority.Map accepts Active metadata with retiredAt and Retained metadata before notBefore, while PlatformHmacKeySnapshot rejects them. InventoryReadiness calls the former. Concurrent hosted inventory work.
  status: done 2026-12-13
  resolution: Added `PlatformHmacKeyMetadata.IsValid` as the shared structural/retirement invariant predicate matching `PlatformHmacKeySnapshot` (`VerifyUntil > NotBefore`, `Active => RetiredAt is null`, `Retained => RetiredAt is not null && NotBefore <= RetiredAt < VerifyUntil`), reused it across `PlatformHmacKeySnapshot`, `DaprPlatformHmacKeyProvider.Check` (denying before Dapr secret reads), `CurrentInventoryAuthority.Map`/`ResolveAsync`, `InventoryReadiness.CheckAsync`, `DaprHmacAuthorityAdapter.Inventory`, and `CustodyBinding.ReadyAsync`; added deterministic offline unit and HTTP `/ready` parity tests in `InventoryBoundaryTests`, `InventoryHttpTests`/`InventoryHttpFixture`, `DaprPlatformHmacBindingTests`, `SecretsRuntimeAdapterTests`, and `CustodyTests`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Configure the TenantRegistry request-body limit through Kestrel options before host construction.
  evidence: R5-B5: the host resolves KestrelServerOptions directly after startup; an isolated default WebApplication reproduction returned null for that registration. The promised 1 MiB limit is not installed. Concurrent hosted service work.
  status: done 2026-12-13
  resolution: Configured Kestrel's 1 MiB (`1_048_576`) `MaxRequestBodySize` before `builder.Build()` via `builder.WebHost.ConfigureKestrel(...)` in `src/Hexalith.Platform.TenantRegistry.Host/Program.cs`, removed the broken post-startup `app.Services.GetService<KestrelServerOptions>()` `ApplicationStarted` callback, added `BadHttpRequestException` HTTP 413 preservation after `app.UseExceptionHandler()`, aligned the host with `Hexalith.EventStore.Gateway` 6.0.0 HTTP host security (`UseRouting`, `UseEventStoreHttpHostSecurity`, `HumanPolicy`, `RequireEventStoreChannel`, bounded `30_000_000` actor callback metadata, source/package-compatible topic metadata binding, and `UseHexalithProjectReferences` parity in `Hexalith.Platform.TenantRegistry.Host.csproj`), added deterministic offline option and real Kestrel (`127.0.0.1:0`) boundary/413 tests (Content-Length and chunked) in `tests/Hexalith.Platform.Secrets.Inventory.Tests/TenantRegistryHostRequestLimitTests.cs`, and enrolled `TenantRegistryHostRequestLimitTests` in `eng/verify-ext-secrets-1.ps1` and `eng/ext-secrets-1/test_local_secrets_gate.py`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Verify the unique access-credential service set and bind it to selected readiness observations.
  evidence: R5-B8, unverified medium: ReadAccessSecretsAsync accepts six values without a unique service-set check. Settle reachability by substituting the private file before capture and demonstrating an actual handed-off credential escapes suppression; the native child starts only afterward. Concurrent selected-report work.
  triage: skipped 2026-12-13 (blocked). Owned by external `Hexalith.Builds` repository (`SelectedNativeTestReport.ReadAccessSecretsAsync` / `NativeTestExecutor`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Refuse unsupported retention host operating systems before resource creation.
  evidence: R5-B10: PlatformRetentionProfile.Select accepts non-Linux hosts while ObserveAsync requires /proc process/environment/image observations. The OCI artifact platform check does not establish host support. Independent retention work.
  status: done 2026-12-13
  resolution: Added fail-closed Linux host OS enforcement in `PlatformRetentionProfile.Select` (via a parallel-safe `internal` `Func<bool>? isSupportedHostOperatingSystem` overload defaulting to `OperatingSystem.IsLinux`, throwing `PlatformNotSupportedException` for `memories/functional-retention` on non-Linux hosts while returning `null` for non-retention runs) plus per-instance `IsSupportedHostOperatingSystem` / `EnsureSupportedHostOperatingSystem()` defense-in-depth guards in `PlatformRetentionProfile.Prepare`, `AddResource`, `ObserveAsync`, and `PlatformAppModel.Compose` (and threaded the test seam through `internal PlatformAppModel.ComposeRun`) so unsupported hosts are refused before creating retention files, PostgreSQL containers, or observation provider registrations; added deterministic offline unit tests in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` and `PlatformRetentionObservationTests.cs`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Define whether rejected pre-run startup attempts need a persistent attempt record.
  evidence: R5-E3: prerequisite refusals allocate no run identity and write no state, as baseline and existing no-artifact tests require. Allocated-run startup metadata does not record rejected attempts; any extension needs an attempt-identity policy.
  triage: skipped 2026-12-14 (blocked). Requires an approved attempt-identity policy decision and belongs to the external `Hexalith.Builds` startup engine (`CompositionEngine` / `CompositionRunStateStore`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md`
  summary: Exercise the retention provider actual process and loaded-image observation sequence.
  evidence: R5-V2 pre-verified regression gap: no test calls PlatformRetentionProfile.ObserveAsync; helper/model tests cannot detect a provider fallback that bypasses BoundBackendImage rejection. Add successful/mismatched observation integration in the Linux/Docker retention lane.
  status: superseded (2026-12-13)
  resolution: Duplicate of L1001; resolved in commit `2d0bfcce` (`PlatformRetentionObservationTests` exercises `PlatformRetentionProfile.ObserveAsync` directly across 31 tests including `BoundBackendImage` fail-closed rejection and actual Linux procfs/statx observation; live Docker/OCI lane remains separate qualification).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-runtime-delivery.md`
  summary: PostgreSQL readiness loads its CA with a synchronous read that the 5-second token cannot cancel, and an unreadable path can throw instead of returning Unhealthy.
  evidence: Story 1.8 `PlatformPostgresqlHealthCheck.cs` calls `File.ReadAllText` outside the linked token, and the Unhealthy filter omits `UnauthorizedAccessException`. This EXT-SECRETS-1 delivery did not edit that check.
  status: done 2026-12-14
  resolution: Updated `PlatformPostgresqlHealthCheck` to read the run CA asynchronously under the linked 5-second `bound.Token` (defaulting to `File.ReadAllTextAsync` with an internal timeout/reader seam for deterministic testing), expanded the `Unhealthy` filter to cover `UnauthorizedAccessException`, `SecurityException`, `NotSupportedException`, `ArgumentException`, and `FormatException` with constant messages (no path/detail leakage) while propagating caller `OperationCanceledException`, and added 25 deterministic offline unit tests in `tests/Hexalith.Platform.Composition.Tests/PlatformPostgresqlHealthCheckTests.cs`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-runtime-delivery.md`
  summary: A failed startup-task output drain can be reported as generic teardown instead of the verifier exit code, and no test injects that read failure.
  evidence: Pre-verified review of Builds `DrainAsync`: it catches `IOException` from the discarded stdout/stderr copy, and the existing bounded-output tests only cover a normal end of stream. This is Story 1.8 startup behavior.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`DrainAsync`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-runtime-delivery.md`
  summary: Story 1.8's spec is marked done while its sprint row still says review.
  evidence: `spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md` has `status: done`, and `sprint-status.yaml` still has `1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagno: review`. The secrets delivery did not write either field.
  status: superseded (2026-12-14)
  resolution: `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` already records `1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagno: done`, and v6 sprint tracking has been archived under `archive-v6/`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Add a repeatable Platform check that the pinned module tool satisfies the accepted version range.
  evidence: Story 1.9 manually restored and ran 4.33.0 against Platform HEAD, including a 4.32.0 HXW010 refusal, but Builds identity tests use synthetic records and the Platform pin verifier does not compare these two files. Story 2.8 owns the blocking CI tier.
  status: resolved
  resolution: Superseded by the merged pin/range/tag entry from the 2026-10-18 second-pass review of story 1.9.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Align Platform's EventStore reference declaration provenance (3.120.0) with the Builds catalog (3.124.0) so package mode can run from the Platform root.
  evidence: The accepted tool 4.33.0 `run --mode package --manifest src/Hexalith.Platform.Composition/Declarations/eventstore.json` passes identity and then exits 3 with only HXP020 (declaration 3.120.0 vs catalog 3.124.0).
  status: superseded (2026-12-14)
  resolution: `src/Hexalith.Platform.Composition/Declarations/provenance.json` and owner declaration snapshots are now generated by `eng/owner_packages_lock.py` (aligned to EventStore 6.0.0), and `hexalith-module` now requires owner manifests under `references/*/module/hexalith.module-manifest.v2.json`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Define how Platform release commits get `v<SemVer>` tags, so that module workspaces can run package mode against an accepted Platform.
  evidence: Platform has no local or remote tags, and Builds identity resolution refuses package mode in module workspaces with HXW011 when the Platform gitlink is untagged.
  status: superseded (2026-12-14)
  resolution: Platform automatic `v<SemVer>` release tagging is defined and active via `.github/workflows/source-release.yml` and `docs/source-releases.md` (tagged releases through `v2.22.0`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Add an automated check that the `.config/dotnet-tools.json` module tool pin satisfies `hexalith-platform.json` `toolVersionRange`.
  evidence: Pre-verified review gap: no Platform or Builds test reads the committed range together with the pin; Story 2.8 owns the blocking CI tier.
  status: resolved
  resolution: Duplicate of the entry above; superseded by the merged pin/range/tag entry from the 2026-10-18 second-pass review of story 1.9.

## Deferred from: code review of spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md (2026-10-18, second pass)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Add one automated Platform check covering the module tool pin, the accepted range and the Builds release tag.
  evidence: Pre-verified review gap. No Platform or Builds test reads `hexalith-platform.json` `toolVersionRange` together with the `.config/dotnet-tools.json` pin. Builds identity tests only use synthetic ranges, none with a `-0` bound.
    - Nothing would catch a regression of the human-decided `[4.33.0, 5.0.0-0)`: back to `5.0.0)`, which re-admits 5.0 prereleases; an inclusive bound; an exclusive floor that refuses the pin; or a pin outside the range.
    - Nothing checks that the Builds gitlink equals the `v<pin>` tag commit.
    - The check must parse with `NuGet.Versioning` directly. In-process `IdentityFindings` always carry HXW010, because the source-built Tooling assembly is `1.0.0-…`.
    - Story 2.8 owns the blocking CI tier.
  status: superseded (2026-12-14)
  resolution: Automated pin, `[pin, nextMajor.0.0-0)` range, and Builds release tag checks are implemented and enforced in CI by `DomainEnrollmentKitTests.AcceptedToolPinEqualsSupportedRangeFloorAsync` (parsing with `NuGet.Versioning` and checking `HEAD:references/Hexalith.Builds` against `v<pin>^{commit}`, enrolled in `eng/tuple-ci-current-suites.json`), `eng/builds_tuple.py` (`validate_owner_pins` / `tool_version_range`), and `PlatformPartiesValidationContext.IsPinnedRange`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-9-ratify-and-pin-the-first-platform-accepted-tool-version.md`
  summary: Make `hexalith-module` compare its embedded `PlatformVersionCatalog` with the catalog at Platform's Builds gitlink, and refuse in package mode or warn in source mode on a mismatch.
  evidence: Human-resolved review decision, 2026-10-18 (keep the 4.x range).
    - Under `[4.33.0, 5.0.0-0)`, any later 4.x tool passes identity. It reads Dapr CLI/runtime, Redis image/digest and AppHost SDK from its embedded snapshot (`CompositionToolchainPins`, `SupportedPlatformPins`), while package versions come from the gitlink catalog.
    - `PlatformIdentityResolver` only checks that the gitlink commit exists (`:193-196`), so a module that pins a newer tool mixes the two catalogs, and the Redis image drifts silently.
    - The same drift admits 4.33.x after a future pin move, because no floor rule exists.
    - Deferred because 1.9 must not change the Builds identity reader; owner is Builds or Story 2.8.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`hexalith-module` / `PlatformIdentityResolver`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Add the path-segment validation and root-containment check to `ResolveReferencedModuleProjectPath` in both `Hexalith.EventStore.Aspire` and `Hexalith.Memories.Aspire`, matching `GetProjectPath`.
  evidence: Review pass 1 of Story 1.10 (B6/E4). The method was rewritten but still combines `moduleDirectory` and the segments unchecked, so a rooted or `..` segment escapes the consuming root. This predates the story and is tracked as EventStore DW-207. Callers today pass only constant literals.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` and `Hexalith.Memories` repositories (`Hexalith.EventStore.Aspire` / `Hexalith.Memories.Aspire`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Make `hexalith-module run`/`debug` print the run id in human output, and stop stale failed-run states from making `down --manifest` refuse with HXR024.
  evidence: Review pass 1 of Story 1.10 (B11/E3). In `evidence/1-10/diagnostic-eventstore.txt:45-53`, `debug` reported only launcher ids, then `down --manifest` failed with HXR024 because earlier failed runs share the manifest hash. Only `down --run-id` worked. Run states persist as `~/.local/share/hexalith-builds/g4-runs/<runId>.json` (`CompositionRunStateStore.cs:27-28`). This is existing Builds Story 1.8 behaviour; 1.10 only documents the workaround.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`hexalith-module` CLI and `CompositionRunStateStore`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Update `Hexalith.Tenants.Aspire` `TenantsServerProjectMetadata` remarks, which still describe the removed seven-location probing, when Tenants takes the EventStore.Aspire release from Story 1.10.
  evidence: Review pass 1 of Story 1.10 (B5b). `references/Hexalith.Tenants/src/Hexalith.Tenants.Aspire/TenantsServerProjectMetadata.cs:11,21` say the helper "tolerates every layout" in the `Directory.Build.props` order. After the update it resolves only the self `.slnx` root or `references/<Module>` and throws otherwise. Consumer repositories are not edited in 1.10 (frozen decision); belongs to Tenants module adoption (AR-50).
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Tenants` repository (`src/Hexalith.Tenants.Aspire/TenantsServerProjectMetadata.cs`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Verify whether a stalled packaged-loader Aspire-path resolver needs its own bounded child process (medium severity, unverified).
  evidence: Review pass 2 R2-B10/R2-E2 found the new pwsh resolver is synchronous and outside Invoke-PackagedHostChild's timeout. No stall was reproduced; a deliberately delayed resolver plus a gate-duration assertion would settle the operational impact before adding timeout handling.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`Invoke-PackagedHostChild` packaged-loader PowerShell gate does not exist in Platform).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md`
  summary: Correct the Platform README claim that the default Agents host script expects a successful Release AppHost build.
  evidence: `README.md` "Verify Agents host contract" still says `./eng/verify-agents-host.sh` succeeds as a Release build. Default Full already exited at the verifier before any build, and this story's composition doc states that refusal. The README section predates the qualification pass path.
  status: done 2026-12-14
  resolution: Updated `README.md` ("Verify Agents host contract (clean checkout)") to document default `--mode Full` refusal (`DependencyNotAvailable: EXT-HOST-1`, exit `1`, no live effect, no Release AppHost build), `--mode Full --profile <path>` component qualification (`dependencyAvailable:false`, exit `1`), explicit `--mode LocalScaffold --artifacts-path <dir>` Debug scaffold checks, and the link to `docs/ext-host-1-agents-composition.md`; added a regression test in `eng/ext-host-1/test_verify_full.py`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md`
  summary: Give the EXT-PROTECTION custody diagram an explicit wait for permanent deletion, cancellation, and missing CloudTrail evidence.
  evidence: The separate custody design already in the working tree moves `Prepared` to `WaitingForAuthority` and back to `Reserved` without a deletion wait, while its prose requires permanent deletion of an abandoned successor before another arm. This story does not own that design.
  status: superseded (2026-12-14)
  resolution: `architecture-ext-protection-1-custody-2026-10-18.md` no longer contains the `Prepared`/`WaitingForAuthority`/`Reserved` state diagram (replaced by a structural flowchart), and approved change proposal `sprint-change-proposal-2026-12-08-remove-advanced-custody` (2026-12-08) withdrew advanced Agents custody from delivery scope.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md`
  summary: Turn a missing `dotnet` executable into the EXT-HOST-1 refusal instead of a traceback.
  evidence: `run_suite` calls `subprocess.run` and catches only `TimeoutExpired`. `FileNotFoundError` escapes. The helper is preserved from the previous verifier and was not introduced by the pass path.
  status: done 2026-12-14
  resolution: Caught `OSError` (including `FileNotFoundError` and `PermissionError`) in `eng/ext-host-1/verify_full.py` `run_suite`, logging a concise diagnostic (`_os_error_diagnostic`) to the suite log and returning `(1, [])` so default `--mode Full` emits the structured `DependencyNotAvailable: EXT-HOST-1` refusal with exit `1` and no traceback; also recorded the same `OSError` diagnostic to `build.log` in `component_inputs` and verified all remaining `subprocess.run`/`check_output` paths fail cleanly without tracebacks; added offline unit and CLI subprocess tests in `eng/ext-host-1/test_verify_full.py`.

## Deferred from: code review of spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md (2026-10-18, pass 3)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Add an automated Platform check that the module tool pin, `hexalith-platform.json` `toolVersionRange` and the Builds gitlink release tag agree.
  evidence: Review pass 3 verification gap. No Platform test reads `.config/dotnet-tools.json`, and source-mode `debug` only warns (HXW010). The range floor `4.33.1` set by `cf20db9` is now part of the invariant.
  status: resolved
  resolution: Duplicate of the Story 1.9 second-pass entry "Add one automated Platform check covering the module tool pin, the accepted range and the Builds release tag" (owner Builds or Story 2.8).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Give users a run-id lookup when no launcher id was reported, after a plain `run` or when `debug` reports "launcher process id is unavailable" (`CompositionEngine.cs:1068`).
  evidence: Review pass 3 (edge-case hunter). The documented recipe matches `projectProcessIds` with the reported launcher id, so it has nothing to match in these cases.
  status: resolved
  resolution: Duplicate of the Story 1.10 pass-1 entry "Make `hexalith-module run`/`debug` print the run id in human output…", which removes the need for the lookup.


## Deferred from: code review of spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md (2026-10-18, pass 4)

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Clarify mixed-revision revocation selection for EventStore published deletion trust.
  evidence: R4-B3: revoked entries are filtered before the unique live match; the owner must specify whether a newer revoked revision supersedes an older entry and test that mixed profile. Medium impact if confirmed; unverified. Independent owner commits 39b366bca3dbe508b4cf3c5afa69db1ddadb6dd2/993be1bcc03fea06b9cd451ad04d57783a119e83.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`PublishedTrustDeletionConsumptionAuthority`).

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Capture owned SubjectPublicKeyInfo bytes in the EventStore published-trust authority.
  evidence: R4-B4/R4-E3: PublishedTrustDeletionConsumptionAuthority copies the collection but retains caller-owned byte arrays that SignatureMatches later imports; caller mutation can replace accepted key material without a metadata revision. Independent owner security work.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`PublishedTrustDeletionConsumptionAuthority`).

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Reject incompatible actor implementations registered under EventStore protection actor names.
  evidence: R4-B6/R4-E4: InteractionPayloadProtectionServiceCollectionExtensions.RegisterActor returns on ActorTypeName alone, silently preserving a different CLR actor during explicit protection opt-in. Independent owner security work.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`InteractionPayloadProtectionServiceCollectionExtensions`).

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Define bounded recovery when an EventStore original writer task never settles.
  evidence: R4-B7: InteractionOccurrenceProtector.AwaitAsync and actor lifecycle tracking deliberately retain the original writer after cancellation; a permanently incomplete write holds the actor turn indefinitely. Preserve exclusion from unfinished mutations when designing quarantine or host recovery. Independent owner security work.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`InteractionOccurrenceProtector`).

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Capture the Docker health-probe result for a recurring Platform Sentry readiness failure.
  evidence: R4-B10: exact-cf20db9 class failed Memories with Sentry Running/Unhealthy; the same source and binaries passed a focused retry. The underlying HTTP/health result was lost at teardown. Capture health-check output and reproduce before attributing a medium runtime repeatability defect; unverified. Evidence: evidence/1-10/live-tests-final.txt and live-tests-final-retry.txt.
  triage: skipped 2026-12-14 (blocked). Unverified intermittent runtime repeatability defect requiring live Docker Sentry container reproduction and health-probe capture.

- source_spec: `spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Isolate ES256 rejection in EventStore published-trust authority regression tests.
  evidence: R4-V1: the altered-JWS test independently fails guard equality and the malformed-SPKI test fails before VerifyData. Preserve a valid matching request/guard but replace only the anchor with another well-formed P-256 key; assert dispatch denial. Independent owner security work.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`PublishedTrustDeletionConsumptionAuthority` tests).

## Deferred from: code review of spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md (2026-10-18, pass 5)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Refresh the Builds package-version audit for Commons 2.30.3 so Builds `main` CI passes again.
  evidence: Review pass 5 (blind hunter, acceptance auditor). Owner commit `1dfc39e` raised `HexalithCommonsVersion` to 2.30.3 in `Props/Directory.Packages.props` without refreshing `Tools/package-version-audit.json`. `Tools/validate-package-version-audit.ps1` reports a `catalogSha256` mismatch and 12 Commons packages with no accepted audit selection. Builds CI `39144143974` (`1dfc39e`) and `39157741848` (`5c04dab`) fail at "Validate package version audit"; the next Builds release is blocked. Independent of the 1.10 Builds fix, which released from `c6f56c0`.
  status: superseded (2026-12-14)
  resolution: External `Hexalith.Builds` CI and releases have progressed well past Commons 2.30.3 / Builds 4.x (Platform now pins Builds `6.17.6`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-1-10-run-and-debug-eventstore-and-memories-from-the-platform-workspace.md`
  summary: Make `ExplicitDeclarationKeepsItsWorkspaceAnchorAndValidation` independent of the test output location.
  evidence: Review pass 5 (blind hunter). The pass-3 full Composition rerun failed this absolute-path substring assertion when the test output was under `/tmp`; byte-identical output passed under `/home` (`evidence/1-10/failure-membership-final.txt`, `composition-tests-final-relocated-bin.txt`). It predates Story 1.10 and had no ledger entry. Developers running the suite from a `/tmp` worktree see a spurious failure.
  status: done 2026-12-14
  resolution: Hardened `ExplicitDeclarationKeepsItsWorkspaceAnchorAndValidation` in `tests/Hexalith.Platform.Composition.Tests/PlatformFileEntryMappingTests.cs` (building on `82877edf`) to match `PlatformManifestValidator.ValidateFile`'s exact forward-slash-normalized relative source (`Path.GetRelativePath(workingDirectory, Path.GetFullPath(declaration)).Replace('\\', '/')`), assert the exact diagnostic prefix and round-trip resolution back to `Path.GetFullPath(declaration)`, and verified both Debug and Release runs from the workspace and from relocated `/tmp` test output directories.

## Deferred from: code review of spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md (2026-10-20, pass 2)

- source_spec: `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md`
  summary: Release Builds with the run-scoped McpCli build, pin it in Platform, move the Builds gitlink to its tag, and rerun AC1 with the pinned tool.
  evidence: Review pass 2 (BH2, AA2, AA3). `.config/dotnet-tools.json` pins `4.33.1`, which builds no McpCli. The Platform Builds gitlink is at untagged `cf97810`. The only AC1 proof used `4.34.0-local.1` at `d7c828a`, before the review fixes, so the post-review `HXI010` text (DLL plus project) has no Platform record. This is tracked by the spec's open orchestrator task "release and pin". The rerun should use the README's function-breakpoint recipe as written.
  status: resolved
  resolution: Builds 4.34.0 was released and pinned with the Builds gitlink at its release tag; see [release-current.json](evidence/1-11/release-current.json). The pinned-tool AC1 proof reached ready, hit the README's function breakpoint, verified all four first-party PDB source origins, and removed the DLL and workspace with down; see [pinned-proof.json](evidence/1-11/pinned-proof.json).

- source_spec: `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md`
  summary: Restore Platform's `CentralPackageTransitivePinningEnabled` in the pinned-catalog Platform model build.
  evidence: Review pass 2 (BH6). `PlatformManifestCommand.BuildModelAsync` passes `PinnedCatalogArguments`, so `-p:ImportDirectoryPackagesProps=false` skips Platform `Directory.Packages.props:2`, which enables transitive pinning. The Builds catalog sets only `ManagePackageVersionsCentrally`, so the catalog's transitive security pins (for example GHSA-334f, `Props/Directory.Packages.props:224`) do not apply to the model build. Story 1.11 fixed this for the McpCli build only. Pre-existing. Pass 5 (P5-BH6): both builds now share `PinnedCatalogArguments`, so moving `-p:CentralPackageTransitivePinningEnabled=true` into it fixes both; this needs a Builds release and a check that the Platform model restore still succeeds.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`PlatformManifestCommand.BuildModelAsync` / `PinnedCatalogArguments`) and requires a new Builds release.

- source_spec: `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md`
  summary: Add one real-process cancellation and deadline test that covers `BuildMcpCliAsync` and `BuildModelAsync`.
  evidence: Review pass 2 (VG2). Both builders pass the remaining time and the startup token to `CompositionProcess.RunAsync`, but their tests replace the whole builder (`McpCliBuildOverride`, `PlatformModelBuildOverride`). Passing `CancellationToken.None` would fail no test. A fake project whose build blocks (an `Exec` that sleeps), with a cancelled token or a short deadline, should end within seconds with `OperationCanceledException`. The model-build gap is pre-existing.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`BuildMcpCliAsync`, `BuildModelAsync`, `CompositionProcess.RunAsync`).

## Deferred from: story 1.11 resumed review (2026-10-20, pass 3)

- source_spec: spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md
  summary: Make McpCli's existing test dependency gate handle approved MSBuild property-based Include expressions without rejecting their raw forms.
  evidence: Pass-3 P3-BH2/P3-EH1. references/Hexalith.McpCli/tests/Hexalith.McpCli.Manifest.Tests/DependencyPolicyTests.cs:892-901 concatenates raw Include values with evaluated items; the checker rejects an unresolved raw expression even when its evaluated package or project is approved. Introduced by McpCli story 4.7 commit f2242b76e117c93f3bcf77320ca5d133a61e9308, before this story's declaration change.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.McpCli` repository (`tests/Hexalith.McpCli.Manifest.Tests/DependencyPolicyTests.cs`).

- source_spec: spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md
  summary: Cover inactive conditional test dependencies declared in imported MSBuild props in McpCli's dependency gate.
  evidence: Pass-3 P3-BH3. references/Hexalith.McpCli/tests/Hexalith.McpCli.Manifest.Tests/DependencyPolicyTests.cs:892-901 reads literal declarations only from the csproj; Debug/Release evaluation also omits a forbidden imported reference whose condition is false in both configurations. Pre-existing story 4.7 behavior, outside the McpCli run-scoped build.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.McpCli` repository (`tests/Hexalith.McpCli.Manifest.Tests/DependencyPolicyTests.cs`).

- source_spec: spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md
  summary: Refresh the cached Epic 1 stack pins from the accepted tool/catalog and SDK configuration.
  evidence: Pass-3 P3-BH8. _bmad-output/implementation-artifacts/epic-1-context.md:47-52 says SDK 10.0.401/Aspire 13.5.4 with no upgrades, while global.json and the accepted-tool evidence use 10.0.402/13.6.1. Defer edits to agent context under the build review workflow.
  status: superseded (2026-12-14)
  resolution: Legacy v6 `_bmad-output/implementation-artifacts/epic-1-context.md` was archived under `_bmad-output/initiative-platform/archive-v6/epic-1-context.md`; active repo context in `AGENTS.md` and `global.json`/`aspire.config.json` reflects .NET 11.0.100 / Aspire 17.0.0.

- source_spec: spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md
  summary: Restore the Works preview Development-only condition in the cached Epic 1 technical decision.
  evidence: Pass-3 P3-BH9. _bmad-output/implementation-artifacts/epic-1-context.md:69 describes only Platform:Works:Enabled, while src/Hexalith.Platform.Composition/WorksPreviewModel.cs:55 enforces Development as well. Defer edits to agent context under the build review workflow.
  status: superseded (2026-12-14)
  resolution: Legacy v6 `_bmad-output/implementation-artifacts/epic-1-context.md` was archived under `_bmad-output/initiative-platform/archive-v6/epic-1-context.md` during the v6-to-v7 planning migration; `WorksPreviewModel.cs` and `README.md` document the Development preview boundary.

- source_spec: `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md`
  summary: Clarify the cached Epic 1 current/previous-major compatibility rule to retain the explicit v1 enrollment exclusion.
  evidence: Review pass 4 P4-BH6. epic-1-context.md:30 accepts current and previous majors without qualifying its preceding rule that v1 is never accepted for enrollment. The context wording can mislead later planning despite the explicit runtime/schema rejection; edits to agent context are deferred by the build review workflow.
  status: superseded (2026-12-14)
  resolution: Legacy v6 `_bmad-output/implementation-artifacts/epic-1-context.md` was archived under `_bmad-output/initiative-platform/archive-v6/epic-1-context.md` during the v6-to-v7 planning migration.

## Deferred from: code review of spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md (2026-10-20, pass 5)

- source_spec: `spec-1-11-run-and-debug-mcpcli-from-the-platform-workspace.md`
  summary: Add an automatic check that the `.config/dotnet-tools.json` pin is within `hexalith-platform.json`'s `toolVersionRange` and that the committed `references/Hexalith.Builds` gitlink equals the commit of tag `v<version>`.
  evidence: Review pass 5 (P5-VG3). No Platform test or CI reads the tool pin; the README's claim that only the pinned version is guaranteed to embed the catalog rests on hand-run evidence (`evidence/1-11/release-current.json`). The pin and gitlink drifted apart once during this story (pass-2 ledger entry: pin 4.33.1, gitlink untagged `cf97810`) with no test failing. Pre-existing Story 1.9 process rule; a Composition test comparing the pin with `git ls-tree HEAD references/Hexalith.Builds` and the tag would fit.
  status: superseded (2026-12-14)
  resolution: Implemented and enforced in CI by `DomainEnrollmentKitTests.AcceptedToolPinEqualsSupportedRangeFloorAsync` (enrolled in `eng/tuple-ci-current-suites.json`) and `eng/builds_tuple.py` (`validate_owner_pins` and `recorded_gitlink`).

## Deferred from: code review of spec-2-1-decide-the-candidate-and-attachment-policy.md (2026-10-20)

- source_spec: `spec-2-1-decide-the-candidate-and-attachment-policy.md`
  summary: Point downstream Epic 2/3 planning at the published `hexalith.platform.candidate-and-attachment-policy.v1` record.
  evidence: Code review of commit 8b7a1fe (Blind Hunter). epic-2-context.md says "planning does not already choose these values" with no link to `docs/contracts/candidate-and-attachment-policy-v1.md`; epics.md Story 2.2's descriptor field list lacks `policyId`, decision identity, reuse lineage, executed-suite/completion and tool-qualification bindings; Stories 3.1/3.9 still carry pre-C-01 wording ("policy from Story 3.1", reuse "under the policy's recorded reuse conditions"). Story spec authors reading planning context may miss the policy. Edits to planning/agent-context artifacts are deferred by the review workflow.
  status: superseded (2026-12-14)
  resolution: Legacy v6 `epic-2-context.md` and `epics.md` were archived under `_bmad-output/initiative-platform/archive-v6/`; active `AGENTS.md` and v7 ticket plans under `_bmad-output/initiative-platform/tickets/` directly cite `docs/contracts/candidate-and-attachment-policy-v1.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Repair the pre-existing EventStore release snapshot/catalog provenance mismatch in package composition tests.
  evidence: Story 1.12's normal composition build passes, but eight broad-test failures use unchanged EventStore snapshot 3.120.0 against accepted catalog 3.126.0; `evidence/1-12/coordinator-broad-failure-assessment.json` records the baseline comparison and `coordinator-composition-tests.txt` the failures.
  status: superseded (2026-12-14)
  resolution: EventStore declaration snapshots and `Declarations/provenance.json` are now synchronized to the pinned 6.0.0 catalog via `eng/owner_packages_lock.py`.
- source_spec: `_bmad-output/implementation-artifacts/spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Copy declared executable test entries into the pre-existing isolated owner-manifest fixtures.
  evidence: Two composition fixture cases fail because newer owner manifests reference test-entry files absent from copied fixture roots; implicated test bodies are unchanged from the 1.12 baseline, recorded in `evidence/1-12/coordinator-broad-failure-assessment.json`.
  status: superseded (2026-12-14)
  resolution: `tests/Hexalith.Platform.Composition.Tests/PlatformOwnerFixture.cs` now walks copied manifests and materializes/copies declared `entry` and `executable` files into isolated fixture roots.
- source_spec: `_bmad-output/implementation-artifacts/spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Isolate the pre-existing gateway seed test content root during parallel composition tests.
  evidence: The broad run reports one gateway-seed DirectoryNotFound failure; all four unchanged gateway seed cases pass in isolation (`evidence/1-12/coordinator-seed-tests.txt`), so the parallel fixture/content-root interference needs investigation.
  status: superseded (2026-12-14)
  resolution: `GatewaySeedSubscriptionTests` is now serialized in `[Collection("Platform file entry")]` alongside CWD-mutating composition tests (all 6/6 tests pass).
- source_spec: `_bmad-output/implementation-artifacts/spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Make the historical Parties catalog receipt independent of mutable git-describe tag selection.
  evidence: The unchanged receipt assertion expects `v4.33.1-49-g5d03f1db`, while the same catalog commit now has tag `v4.34.0`; owner run passes 2004/2005, with the exact failure and unchanged-method diff in `evidence/1-12/historical-receipt-failure.txt` and `receipt-test-diff.patch`.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Parties` repository (the historical receipt test does not exist in Platform `src/` or `tests/`).

## Deferred from: code review of spec-1-13-publish-the-domain-module-enrollment-kit.md (2026-10-21, pass 3)

- source_spec: `spec-1-13-publish-the-domain-module-enrollment-kit.md`
  summary: Remove programmatic subscription discovery and literal Dapr component names from Parties production code before its kit enrollment.
  evidence: Released `4.35.1` `validate --adoption` on real Parties `6d9e341` fails `dapr-subscriptions` on `src/Hexalith.Parties/Program.cs:75` (`app.MapSubscribeHandler()`), `src/Hexalith.Parties/Extensions/PartiesServiceCollectionExtensions.cs`, `HealthChecks/PartiesHealthCheckExtensions.cs`, `src/Hexalith.Parties.Security/ErasureVerificationService.cs` and `appsettings*.json` (`evidence/1-13/post-release-patch/release/released-package/real-parties-human.stdout.txt`). The Story 1.12 README says Platform renders the declarative tenant subscription; the epic requires programmatic discovery to be disabled. This is Parties-owned code, and Story 1.13 must not adopt another module. Feed it into the Story 1.12 review and Parties' kit enrollment.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Parties` repository.

## Deferred from: code review of spec-1-13-publish-the-domain-module-enrollment-kit.md (2026-10-21, pass 5)

- source_spec: `spec-1-13-publish-the-domain-module-enrollment-kit.md`
  summary: Gate Platform pushes on the pinned-tool ↔ Builds-gitlink identity, so that `/pushall` cannot silently advance a release-pinned submodule.
  evidence: `/pushall` checks out the default branch of every submodule and merges every local branch (`.github/skills/pushall/SKILL.md:74-86`). On 2026-10-21, Platform commit `37715f3` moved `references/Hexalith.Builds` from release tag `v4.35.1` (`f8599224`) to unreleased `359fee2`. `AcceptedToolPinEqualsSupportedRangeFloorAsync` fails at that HEAD, but Platform has no CI workflow, so nothing ran it. Fix: have `/pushall` skip advancing a submodule whose gitlink equals a pinned release tag, or add a Platform CI workflow that runs that test.
  note: 2026-10-22: it recurred. `/pushall` commit `10c50af` moved the gitlink to `v4.35.2` before the Platform pin moved. The owner declined adding Platform CI on 2026-10-22.
  status: superseded (2026-12-14)
  resolution: Platform CI (`.github/workflows/tuple-ci.yml`) now enforces `eng/builds_tuple.py` (`validate_owner_pins` and gitlink identity) and `DomainEnrollmentKitTests.AcceptedToolPinEqualsSupportedRangeFloorAsync` (enrolled in `eng/tuple-ci-current-suites.json`) on every push.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-protection-1-custody-guard-admission.md`
  summary: The Works proof gate can qualify a different Dapr runtime than the checked-in pin and the Works CI install.
  evidence: `eng/works_toolchain.py` hashes daprd without a timeout, `eng/test_verify_works_host.py` never fails `run_verification` on a mismatched pin, and `references/Hexalith.Works/.github/workflows/ci.yml` still installs runtime 1.18.3 while `config/works-proof-toolchain.json` pins 1.18.7. This landed outside the custody guard commit.
  status: done 2026-12-14
  resolution: Hardened `eng/works_toolchain.py` so `qualify(...)` verifies `daprd` is a regular file (`os.stat` + non-blocking `O_RDONLY | O_NONBLOCK` open + `os.fstat`), hashes it in 64 KiB chunks under a monotonic deadline (`TimeoutError`), and bounds `subprocess.check_output(["dapr", "--version"], text=True, timeout=...)` with an explicit timeout (`DEFAULT_TIMEOUT=30`) while preserving intentional `CLI version:` + exact `daprd` SHA-256 verification. Added deterministic unit tests in `eng/test_works_toolchain.py` and end-to-end `run_verification` refusal tests in `eng/test_verify_works_host.py` covering real Builds-catalog/pin mismatch, `daprd` hash mismatch, CLI mismatch, CLI/hash timeouts, non-regular `daprd` (directory/FIFO), `PermissionError`, and `FileNotFoundError` (recording failures in `ledger.json`, exiting 1, and running zero live/post-toolchain commands). Verified `references/Hexalith.Works/.github/workflows/ci.yml` no longer installs Dapr 1.18.3 (delegates to `Hexalith.Builds` CI and `./.github/actions/platform-parity`). See `_bmad-output/initiative-platform/plan-dw-1411-works-dapr-toolchain-pin-hardening.md`.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-protection-1-custody-guard-admission.md`
  summary: Works proof rows copy later target commands, and the linked-snapshot drift error still names only Identity or Parties.
  evidence: `eng/verify_works_host.py` stores `target_commands` on every proof row and raises "Identity or Parties" at the drift check. Those edits are not part of the custody guard.
  status: done 2026-12-14
  resolution: Scoped per-row `targetCommands` in `eng/verify_works_host.py` via `PHASE_COMMANDS`, `ROW_EXTRA_TARGET_COMMANDS` (`R10: ("platform-mtls",)`), `row_target_command_names(row)`, and `target_commands(commands, row=key)` so each R1–R11 proof row records only the live lanes producing its evidence (excluding unrelated later lanes and `retained-host-preflight`) while preserving unscoped `target_commands(commands)`. Updated `require_unchanged_inputs` to raise `"Explicit linked test-only fixture sources changed during execution"` for all `linked_fixture_snapshot` inputs (Identity, Parties, Composition, linked `<Compile>`/`<EmbeddedResource>`, and linked dependency revisions). Added/updated deterministic unit tests in `eng/test_verify_works_host.py` and `eng/test_works_verifier_inputs.py` (228/228 Works verifier tests passing). See `_bmad-output/initiative-platform/plan-dw-1414-works-proof-rows-and-drift-message.md`.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-ext-protection-1-custody-guard-admission.md`
  summary: The Story 1.13 real-module compare script drops every failing row.
  evidence: `real-module-compare.py.txt` ends the failing-row collection with `[:0]`, so `candidateFailing` is always empty. That file is Story 1.13 evidence, not the custody guard.
  status: resolved
  resolution: Only the informational `candidateFailing` field is affected. The baseline/candidate row comparison uses the `onlyBaseline`/`onlyCandidate` set differences, which are intact. Released `4.35.2` rechecked at compared Parties `61921f7c` passes `workspace` and `dependency-selectors` (`evidence/1-13/pass-5/real-module-compare-parties-recheck.json`). The pass-5 README records the correction, and the executed script stays as it ran.

## Deferred from: Story 1.13 release acceptance (2026-10-22)

- source_spec: `spec-1-13-publish-the-domain-module-enrollment-kit.md`
  summary: Parties `Directory.Packages.props` reintroduced sibling and ancestor Builds catalog fallbacks, which the enrollment conventions forbid.
  evidence: Parties commit `a8e52fdc` (2026-10-21) replaced `HexalithBuildsRoot` defaulting to `references/Hexalith.Builds` with `Exists`-guarded imports of `references/`, `../Hexalith.Builds` and an unconditional `../../Hexalith.Builds` catalog. Released `4.35.2` fails `dependency-selectors` on `Directory.Packages.props` at Parties gitlink `9cfeb6c6` (`evidence/1-13/pass-5/release/released-package/real-parties-current-gitlink-json.stdout.txt`). `4.35.1` hid this behind its asserted-probe false positive. Parties owns the fix during its kit enrollment: restore the tool-mapped `HexalithBuildsRoot` bootstrap and let release CI supply the Builds mapping. Story 1.13 must not adopt another module.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Parties` repository (`Directory.Packages.props`).

## Deferred from: code review of spec-1-12-adopt-parties-as-the-reference-domain-module.md (2026-10-22)

- source_spec: `spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Tenants' owner deploy ACL lacks the `parties GET /ready` grant that the Tenants manifest now declares.
  evidence: Story 1.12 added caller `parties` and `GET /ready` to `references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json` (Tenants `9a94131`, unchanged at HEAD). The owner ACL `deploy/dapr/accesscontrol.tenants.yaml` still grants only `eventstore`. The grant exists only in Parties' legacy `src/Hexalith.Parties.AppHost/DaprComponents/accesscontrol.tenants.yaml`. No check compares the Tenants manifest with the Tenants owner ACL; Platform's checker compares only `accesscontrol.eventstore.yaml`. Parties readiness under that owner ACL was already denied before this story. The Tenants owner decides whether to add the grant to the deploy ACL or record the manifest grant as local-only.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Tenants` repository (`deploy/dapr/accesscontrol.tenants.yaml`) and requires a Tenants owner decision.

- source_spec: `spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Platform's reference-declaration checker validates with `assert`, so its checks vanish under `python -O`.
  evidence: `scripts/test-reference-module-declarations.py` has 117 `assert` statements; Story 1.12 review finding B1 fixed only the Parties renderer copy (`references/Hexalith.Parties/scripts/render-platform-declaration.py`). This predates Story 1.12. Convert the checks to explicit raises with an optimized-process regression case, as Parties did.
  status: done 2026-12-14
  resolution: Replaced all 119 `assert` statements in `scripts/test-reference-module-declarations.py` with explicit `require(condition, detail)` checks raising `AssertionError` (preserving exact exception type, diagnostic payloads/args, and every check without weakening). Added `eng/test_reference_module_declarations.py` verifying zero `ast.Assert` nodes in `scripts/test-reference-module-declarations.py` and enforcing `require`, ACL mutation refusal, inventory/materialization/validated-document checks, and end-to-end `main()` pass/drift/build-failure/validator-bypass behavior under optimized Python (`python3 -O` and `python3 -OO`). Confirmed `python3 -B scripts/test-reference-module-declarations.py` and `python3 -O -B scripts/test-reference-module-declarations.py` now fail identically at `inspect_inventory` instead of `-O` silently skipping checks. See `_bmad-output/initiative-platform/plan-dw-1437-reference-declaration-checker-no-assert.md`.

- source_spec: `spec-1-12-adopt-parties-as-the-reference-domain-module.md`
  summary: Platform hardcodes each domain module's EventStore registration, so every domain enrollment needs Platform code.
  evidence: `src/Hexalith.Platform.Composition/PlatformAppModel.cs` sets `EventStore__DomainServices__Registrations__wildcard_party_v1__*`, `wildcard_tenants_v1__*` and `*|timesheets|v1__*` literally; the v2 declaration has no field for the EventStore domain name or method. The Parties project path is also duplicated in `PlatformServerBindings.ReferenceProjects` and `AgentsHostComposition.cs:20`. Owner-led Tenants/Folders/Projects enrollment through the Story 1.13 kit will need Platform edits that the enrollment guide does not mention. A fix needs a declaration-schema field.
  status: open
  triage: skipped 2026-12-14 (blocked). Requires a cross-owner v2 module declaration-schema field owned by `Hexalith.Builds` and domain module manifests before Platform can stop hardcoding EventStore domain registrations.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-ext-host-1-shared-delivery.md`
  summary: Custody manifest build still signs a later target whose tenant differs from the authority tenant.
  evidence: `CustodyBindingDaprCall.Build` compares only `targets[0].TenantId` with the authority. The previous `Build` also put every target on the consumption request. This story did not introduce that acceptance.
  status: done 2026-12-14
  resolution: Updated `CustodyBindingDaprCall.Build` in `src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs` to validate ordinal equality of every target's `TenantId` against `authority.TenantId` before signing the capability or binding the request (returning `null` with no authority state mutation on mismatch), and added a matching target-tenant check in `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync`. Added xUnit v3 + Shouldly regression tests in `tests/Hexalith.Platform.Secrets.Runtime.Tests/CustodyKeyLifecycleBindingTests.cs` covering cross-tenant rejection without signing/binding and valid multi-target acceptance for both `destroy-manifest` and `lookup-original`. See `_bmad-output/initiative-platform/plan-dw-1503-custody-manifest-tenant-match.md`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-ext-host-1-shared-delivery.md`
  summary: Custody manifest enrollment records only the first identity store.
  evidence: `CustodyBindingDaprCall.Envelope` uses `manifest.Targets[0].StoreTarget` for the whole request. The previous `Build` did the same. This story did not introduce that acceptance.
  status: done 2026-12-14
  resolution: Updated `CustodyBindingDaprCall.Build` (and `Envelope`) in `src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs` to validate that `manifest.Targets` is non-empty with valid `StoreTarget` (`CustodyBindingContract.Text`) and ordinal-uniform `StoreTarget` across every target before signing or binding (returning `null` with no authority mutation on mismatch), and added matching ordinal `StoreTarget` uniformity validation to `CustodyComponentStore.ValidManifest` in `src/Hexalith.Platform.Custody.Component/CustodyComponentStore.cs`. Added xUnit v3 + Shouldly regression tests in `tests/Hexalith.Platform.Secrets.Runtime.Tests/CustodyKeyLifecycleBindingTests.cs` and `tests/Hexalith.Platform.Custody.Component.Tests/CustodyComponentMatrixTests.cs`. See `_bmad-output/initiative-platform/plan-dw-1507-custody-manifest-uniform-store.md`.


- source_spec: `_bmad-output/implementation-artifacts/spec-epic-1-retro-remediation.md`
  summary: Reconcile the accepted Platform tool release with the integrated Builds gitlink before release and enrollment qualification.
  evidence: Medium, pre-existing concurrent integration issue from verification review. Platform e02fa5bf43ba9c2561dc2da940264de1c9da3242 records Builds 2d653b611c8efcffb4d27bd8715d5dbf24eaebfd while the restored/pinned 4.35.2 tool and release tag identify 4248b8c70cb35ba79fdd7e4dd63049d4c73211a0. Three enabled DomainEnrollmentKitTests fail on that exact comparison; see evidence/epic-1-retro-remediation/composition-full.txt and README.md. Accountable owners: Platform/Builds release coordination maintainers. Preserve the integrated user revisions and fail-closed checks; this build does not publish or repin a tool.
  status: superseded (2026-12-14)
  resolution: The Epic 1 `4.35.2` vs `2d653b61` mismatch is superseded; `.config/dotnet-tools.json`, `eng/builds-tool.lock.json`, `eng/builds-tuple.json`, `hexalith-platform.json`, and `HEAD:references/Hexalith.Builds` are aligned at Builds `6.17.6` (`b29ee6fa`) and enforced in CI by `DomainEnrollmentKitTests.AcceptedToolPinEqualsSupportedRangeFloorAsync` in `eng/tuple-ci-current-suites.json`.

## Deferred from: Story 4.11 approved Option A (2026-10-22)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-11-define-the-check-suite-contract-and-own-the-reference-suites.md`
  summary: Resolve Tenants positive reference-suite coverage before publication and Story 4.11 completion.
  owner: Platform `@jpiquot`; review with Tenants and EventStore maintainers.
  evidence: `checks/reference/registry.json` retains `tenant-management` and `global-administrator-management` as blocked critical-flow mappings, plus blocked `tenant-read-smoke`. Existing authorization requires authority unavailable in the synthetic-client contract. `tenants.admin-denied` is supplementary denial evidence and never substitutes for positive tenant creation/read or administrator coverage.
  prerequisites: Decide and implement authorization for declared run-scoped synthetic tenant lifecycle; decide positive administrator coverage without granting production administration; admit a safe read of an existing synthetic tenant. Preserve critical-flow declarations and authorization. Resolve source-to-check mappings and obtain matching hosted evidence through the trusted executor before closing 4.11.
  publication_gate: Builds reference coverage validation must refuse publication while any mapping is blocked; Story 4.12 must call it before publication.
  status: open
  triage: skipped 2026-12-14 (blocked). Requires cross-owner synthetic-client authorization design and implementation with Tenants and EventStore maintainers plus hosted trusted-executor evidence; `checks/reference/registry.json` intentionally retains the three blocked mappings.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Bound candidate command output while reading in the separate reference-check runner.
  evidence: BH-6: checks/reference/runner.py communicates into memory before enforcing 1 MiB; concurrent story 4.11 code, independent of Helm qualification.
  status: superseded (2026-12-14)
  resolution: `Context.run_candidate` in `checks/reference/runner.py` already reads `process.stdout` incrementally via `selectors.DefaultSelector()` and bounded `os.read(..., min(65536, 1024 * 1024 + 1 - len(output)))`, killing the child immediately on >1 MiB overflow; verified by `test_mcpcli_runs_a_real_controlled_candidate_with_bounded_output` in `checks/reference/test_reference_suites.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Derive the Parties synthetic aggregate identifier from the complete invocation identity.
  evidence: BH-10: checks/reference/parties.py truncates invocationId to 110 characters, so distinct accepted suffixes collide; separate story 4.11 work.
  status: superseded (2026-12-14)
  resolution: `checks/reference/parties.py` already derives `party_id = 'check-party-' + hashlib.sha256(invocation['invocationId'].encode()).hexdigest()`; verified by `test_distinct_long_invocations_create_distinct_synthetic_parties` in `checks/reference/test_reference_suites.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Attempt cleanup of every concurrent live-test session even when an earlier teardown fails.
  evidence: EH-5: PlatformConcurrentRunTests.cs exits its finally loop on the first cleanup failure; concurrent story 2.3 code, unchanged by story 4.5.
  status: superseded (2026-12-14)
  resolution: `tests/Hexalith.Platform.Composition.Tests/PlatformConcurrentRunTests.cs` already delegates `finally` teardown to `CleanupAllAsync`, catching per-owner failures, writing per-owner cleanup receipts, and throwing `AggregateException` only after attempting every owner; verified by `FinalCleanupAttemptsEveryOwnerAndSavesReceiptsBeforeReportingErrorsAsync`.

- source_spec: `spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Persist external issuer-child ownership for crash-safe runner lifecycle cleanup and leftover reporting.
  evidence: Story 2.3 creates a private child under an explicitly selected external certificate parent, with normal AppHost-disposal cleanup. Forced termination bypasses disposal and workspace-only runner cleanup cannot discover that external child. Verify by terminating an owned AppHost before disposal; resolve with the runner lifecycle retention/cleanup work without touching foreign parent contents.
  triage: skipped 2026-12-14 (blocked). Crash-safe runner lifecycle discovery, teardown, and leftover reporting are owned by the external `Hexalith.Builds` repository (`CompositionEngine` / `Scanner`), which has no external-directory ownership schema yet.

## Deferred from: code review of spec-2-2-define-the-test-environment-descriptor-and-result-contract.md (2026-10-22)

- source_spec: `spec-2-2-define-the-test-environment-descriptor-and-result-contract.md`
  summary: Test the HXT105 refusal for non-seekable contract input.
  evidence: `TestEnvironmentContractReader.Read` refuses `!stream.CanSeek` with HXT105, but every test reads a regular temporary file. Without that check, `stream.Length` would throw `NotSupportedException` and the input would surface as HXT106, and no test would fail. Needs a platform-specific FIFO harness; the opening FIFO hang itself was rejected as low.
  status: open
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`TestEnvironmentContractReader.cs` and `TestEnvironmentContractReaderTests.cs`).

- source_spec: `spec-2-2-define-the-test-environment-descriptor-and-result-contract.md`
  summary: Run the Platform canonical/Builds mirror schema parity unittest automatically.
  evidence: `tests/contracts/test_test_environment_contract_mirrors.py` only runs manually with `-s tests/contracts`. Plain `python3 -m unittest discover -s tests` finds zero tests because there is no `__init__.py`, and Platform has no workflow or script that invokes it. A Builds-only mirror edit or a Platform-only canonical edit would diverge unnoticed. Wire it into the contract verification script once one owns `docs/contracts`.
  status: done 2026-12-14
  resolution: Added `tests/contracts/__init__.py` so plain `python3 -B -m unittest discover -s tests` discovers `contracts.test_test_environment_contract_mirrors` without triggering unintended discovery of other `tests/` folders. Wired `python3 -B -m unittest discover -s tests/contracts -p 'test_*.py' -v` into `.github/workflows/tuple-ci.yml` in the `tuple` job (immediately after direct submodule initialization + gitlink verification and Parties checkout recheck, before `.NET` setup and preflight) and into `eng/run_tuple_ci.py` `suite_controls("current")` as `test-environment-contract-mirror-controls` (before `dotnet restore`, retaining evidence in `tuple-ci-result.json`). Extracted `verify_test_environment_contract_mirrors(...)` and added regression tests in `tests/contracts/test_test_environment_contract_mirrors.py`, `eng/test_builds_tuple.py`, and `tests/source-release/tuple-workflow.test.mjs` covering repo parity, synthetic canonical/mirror drift and missing-file refusal, root `tests` discovery, preflight failure gating, and workflow step ordering. See `_bmad-output/initiative-platform/plan-dw-1549-automate-contract-mirror-parity.md`.

## Deferred from: code review of spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md (2026-10-22)

- source_spec: `spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Scope configuration inputs and secrets per server instead of per module.
  evidence: `runtime.extensions[].configurationInputs` is module-scoped, so `PlatformHostedPublishing.Describe` and `PlatformLocalProfile.Bind` give every enabled server the full list. Each of the three Memories workloads gets 48 inputs, including `Conversation:ProviderApiKey` and the JWT signing key; `tenants-api` gets every Tenants domain secret. This is pre-existing declaration shape, and story 4.5 forbids altering module declarations. It needs a declaration-contract change before real staging Secrets bind, for least-privilege exposure.
  status: open
  triage: skipped 2026-12-14 (blocked). Requires a cross-owner v2 module declaration-contract schema change (`runtime.extensions[].configurationInputs`) before Platform can bind inputs per server.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Zero every owned custody binding secret buffer on both success and exceptions.
  evidence: BindingService decodes wrap input twice; its first RootKey is never cleared and exceptions bypass success-only byte-array clearing.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr/BindingService.cs` and `SemanticProvider.cs` already zero `data`, `responseBytes`, `decoded?.WrapInput?.RootKey`, and `result?.KeyDelivery?.RootKey` in `finally` blocks, and `CustodyBindingContract.ValidateDecoded` zeros rejected `WrapInput.RootKey`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Implement custody delivery completion before allowing deletion closure.
  evidence: KeyExchange records deliveries, ClosureRules requires Closed deliveries, and SemanticProvider does not implement advertised complete-key-use.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr/SemanticProvider.cs` already implements `complete-key-use` via `KeyExchange.CompleteAsync`, verifying observer `KeyCompletion` over all admitted holders before transitioning deliveries and native intents to `Closed`; verified by `Keys`, `Lifecycle`, and `DeliveryTuples` in `Hexalith.Platform.Custody.Dapr.Tests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Persist a value-free durable completion and recovery path for custody unwrap intents.
  evidence: Unwrap leaves its intent SendCommitted while CloseNativeIntentAsync requires ResultDurable, preventing native closure.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr/KeyExchange.cs` already persists value-free `Delivery` status (`Phase = ResultDurable`, no `RootKey`) via `PutCompletionImmutableAsync` and commits `NativeIntents`/`Deliveries` as `ResultDurable` before returning `KeyDelivery`, while `CompleteAsync` closes uncertain unwraps from value-free observer evidence; verified in `Hexalith.Platform.Custody.Dapr.Tests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Allow custody completion writes to consume reserved completion capacity.
  evidence: AwsAuthorityStore subtracts CompletionReserveBytes from the ceiling for admissions and completions alike, so the reserve cannot be used.
  status: superseded (2026-12-14)
  resolution: Both `AwsAuthorityStore.CommitAsync` and `NativeDaprAuthorityStore.CommitAsync` in `infrastructure/Hexalith.Platform.Custody.Dapr/` already subtract `profile.CompletionReserveBytes` from the 32 MiB ceiling only when `admission` is true, allowing completion writes to consume the reserve; verified by `NativePhysicalCapacityTests` and `NativeReservedWrapTests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Compare canonical public keys when enforcing independent custody signing roles.
  evidence: ComponentProfile checks PEM string inequality, allowing the same cryptographic key under distinct whitespace or encodings.
  status: superseded (2026-12-14)
  resolution: `ComponentProfile.Validate` in `infrastructure/Hexalith.Platform.Custody.Dapr/ComponentProfile.cs` already imports each PEM into P-256 `ECDsa`, hashes canonical `ExportSubjectPublicKeyInfo()` DER bytes, and requires distinct fingerprints across all trust keys and `ComponentPublicKeyPem`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Encode custody lease and delivery-attempt identifiers unambiguously.
  evidence: Colon concatenation maps (a:b,c) and (a,b:c) to the same delivery/native-intent identity; contract text validation allows both.
  status: superseded (2026-12-14)
  resolution: `CustodyJson.DeliveryId` and `IntentLocator` in `infrastructure/Hexalith.Platform.Custody.Dapr/AuthorityModel.cs` already hash `PlatformCanonicalBytes.Components(...)` tuples; verified with `("a:b","c")` vs `("a","b:c")` in `ReviewRegressionTests.DeliveryTuples`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Retain sanitized local composition failure diagnostics without retaining generated credential material.
  evidence: PlatformAppModel writes composition-failure.txt and PlatformCompositionWorkspace preserves the entire marked directory after failure.
  status: done 2026-12-14
  resolution: Sanitized composition-failure.txt in PlatformCompositionWorkspace (redacting runtime secrets, PEM blocks, credentials, tokens, URL userinfo, query/CLI/KV secrets, JWTs, and opaque keys with 0600 permissions) and purged all non-diagnostic files, nested credential directories, and external owned mTLS certificate directories on failure and disposal across PlatformCompositionWorkspace, PlatformAppModel, PlatformDaprEndpointSubscriber, and PlatformGatewayStartup; see _bmad-output/initiative-platform/plan-dw-1585-sanitize-composition-failure-diagnostics.md.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Test the new custody Dapr binding exact-proof rejection boundary.
  evidence: Verification review found no tests of the new executable; older local-component tests do not execute SemanticProvider authorization.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/ServiceBoundaryTests.cs`, `Program.cs` (`Frames`), `PublicLifecycleTests.cs`, and `IndependentRoleReceiverTests.cs` already test `BindingService.Init`, `BindingService.Invoke`, exact-proof, profile-digest, operation-mismatch, and zero-mutation invariants (`passed=33 failed=0`).

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Test custody worker uncertainty and restart behavior across native I/O failures.
  evidence: Verification review found no RecoverableLifecycle test proving the durable SendCommitted intent survives a lost native acknowledgement and prevents resend.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/Program.cs` (`Lifecycle`, `SuccessorRetirement`, `LostWrap`), `NativeDurabilityOwnershipTests.cs`, and `RegistrationPublicationTests.cs` already inject `FailScheduleAck`, `FailIntentResultAck`, and `FailRegistrationCommit`, verifying durable `SendCommitted` survives lost acknowledgements without resending (`Schedules == 1`) and recovers cleanly.

## Deferred from: code review of spec-4-6-encode-release-attempt-qualification-and-administrator-records.md (2026-10-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Define which attempt kinds may issue qualification and production-promoted records, and enforce it in `RecordTransitionValidator.ValidateIssuer`.
  evidence: `ValidateIssuer` (Builds `RecordTransitionValidator.cs:253`) accepts any `AttemptKind`, so a `rotation` or `in-place-restore` attempt can issue either record. The spine's Production profile rule legitimately lets release, environment-layer and shared-infrastructure attempts issue qualification (and renew production-promoted in production), so the allowed-kind matrix needs lifecycle design. Deferred to Story 4.7 or the lifecycle work by the Administrator decision of 2026-10-23 (review decision D2). Story 4.7 kept the matrix open and fail-closed under its Never rule, so the lifecycle work owns it.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`RecordTransitionValidator.ValidateIssuer`) and blocked on lifecycle design decision for the allowed `AttemptKind` matrix (Administrator decision D2).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Attest the selected native runtime version for direct file AppHost runs.
  evidence: R2-B4: direct entry historically selects the configured Dapr home without comparing native daprd --version to the catalog; the current local proof uses catalog-verified 1.18.7. Preserve existing source/package pins.
  status: done 2026-12-14
  resolution: Extended PlatformAmbientDaprPreflight to attest `{selectedDaprHome}/.dapr/bin/daprd[.exe] --version` against `CompositionToolchainPins.DaprRuntimeVersion` for direct file AppHost runs (`options.RunPlan is null`) across `PlatformAppModel`, `WorksPreviewModel`, and `AgentsHostComposition` before workspace, certificate, port, or resource creation while keeping runner-owned runs (`options.RunPlan is not null`) and all source/package pins unchanged; see `_bmad-output/initiative-platform/plan-dw-1603-attest-direct-apphost-native-runtime.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Reject FIFOs before opening test-environment contracts.
  evidence: R2-B7: independent Builds TestEnvironmentContractReader.Read uses File.OpenRead before CanSeek and cancellation checks, so opening a Unix FIFO can block; use the owner nonblocking-open primitive and add the refusal test.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`TestEnvironmentContractReader.cs` already uses `SelectedNativeTestReport.OpenWithoutBlocking`, while FIFO refusal test coverage belongs in Builds `TestEnvironmentContractReaderTests.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Allow Custody lifecycle workers while their component serves its existing socket.
  evidence: R2-B8: independent infrastructure/Hexalith.Platform.Custody.Dapr/Program.cs checks socket absence before branching to --worker, rejecting that invocation whenever --serve owns its UDS. Limit listener prerequisites to serving.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr/Program.cs` already delegates to `StartupGuard.Validate(args[0], profile.SocketPath)`, which returns immediately whenever `mode != "--serve"`; verified by `ReviewRegressionTests.StartupAndProfiles`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Zero Custody request, decoded key and delivery buffers on exceptional paths.
  evidence: R2-B9: independent BindingService.Invoke clears arrays only after successful decode/provider/serialization; a finally path must clear every produced key-bearing buffer.
  status: superseded (2026-12-14)
  resolution: `infrastructure/Hexalith.Platform.Custody.Dapr/BindingService.cs` and `SemanticProvider.cs` already zero `data`, `responseBytes`, `decoded?.WrapInput?.RootKey`, and `result?.KeyDelivery?.RootKey` inside `finally` blocks on both success and exception paths.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Bound independent EventStore qualification snapshots for future reviews.
  evidence: R2-B10: the all-baseline review artifact is 599335081 bytes across 9271 diff sections; repeated 20–61 MB EventStore source evidence snapshots dominate it. Preserve immutable existing evidence; consider bounded manifests for future owner receipts.
  triage: skipped 2026-12-14 (blocked). Existing evidence artifacts are immutable and future EventStore receipt formatting is owned by external `Hexalith.EventStore` / cross-owner evidence conventions.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Record a cleanup outcome if releasing independent Builds resource claims fails.
  evidence: R2-E2: CompositionEngine.TearDownAsync calls Claims.ReleaseOwned outside its teardown catches; CompositionResourceClaimStore.OpenTransaction throws IOException after a lock remains held for two seconds. Introduced by independent test-environment commit db5abf96d730d82fd6c1ccfa20ffd9c2262b9838.
  status: superseded (2026-12-14)
  resolution: Already fixed in `Hexalith.Builds` (`CompositionEngine.TearDownAsync` wraps `StateStore.Claims.ReleaseOwned(runId)` in `try/catch (Exception exception) when (IsTeardownFailure(exception))` and records `failures.Add("claim-release")`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Verify startup acquires all persisted listener claims and teardown releases them.
  evidence: R2-G1: the verification-gap reviewer traced ReadyRunRecordsDeadlineAndDebugProcessIdsAsync and confirmed it does not assert ownership of Session.Plan.Ports; manually seeded teardown/store tests cannot detect removal of startup acquisition. Independent Builds claim lifecycle work.
  status: resolved
  resolution: Resolved by Story 2.4 round-2 ReadyRunRecordsDeadlineAndDebugProcessIdsAsync: actual primary ports are claimed after readiness and released by down; passing coverage is retained in evidence/2-4/review-round-2/builds-affected.xml and builds-coverage-union.json.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Verify parent translation and validation of child HXR031 blocking-owner failures.
  evidence: R2-G2: the verification-gap reviewer found only direct AppHostRunner serialization coverage; removing HXR031 from CompositionEngine.ReadStartupFailuresAsync passes existing tests. Add public parent startup assertions including malformed BlockingRunId to independent Builds claim lifecycle tests.
  status: resolved
  resolution: Resolved by Story 2.4 round-2 ParentStartupTranslatesExclusiveClaimFailuresAsync: public startup reads actual child HXR031 documents and checks both valid and malformed blocking owners; see evidence/2-4/review-round-2/builds-affected.xml.

## Deferred from: code review of spec-2-3-make-local-composition-resources-run-scoped.md (2026-10-23, round 3)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Confirm the Works preview starts now that its sidecar endpoints are forced proxyless.
  evidence: Unverified (maybe-false; high if true). `PlatformDaprEndpointSubscriber.Apply` with `servers=[]` now sets `TargetPort = Port` and `IsProxied = false` on every Works sidecar http/grpc/metrics endpoint, and Works sets no Dapr ports. Aspire 13.6.1 contains both proxyless port allocation and the "needs to specify a port ... since it isn't using a proxy" refusal. Settle by starting the Works preview once (`Platform:Works:Enabled`) or running the explicit Works Platform-target lane; if refused, skip endpoints without explicit ports.
  status: resolved
  resolution: False positive (2026-10-23, round-3 follow-up). Aspire 13.6.3 `DcpExecutor.PrepareServices` calls `EnsureProxylessEndpointPort`, which allocates and assigns `Port` and `TargetPort` for a proxyless executable endpoint that has none, before the "needs to specify a port" check runs. A live AppHost on the pinned Aspire 13.6.3 and CommunityToolkit Dapr 13.6.1-beta.935 applied the same mutation to a port-less sidecar: its http/grpc/metrics endpoints were allocated distinct ports, the CLI reached Running, and daprd answered `/v1.0/healthz/outbound` with 204 on the allocated port. See evidence/2-3/proxyless-sidecar-check-20261023/.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Verify `ComposeRun` claims its secondary ports when the plan carries a claim directory.
  evidence: Story 2.4 resource-claim work. `SecondaryClaimsOnlyTheAcceptedNonOverlappingAllocation` calls `AllocateOwnedSecondaryPorts` directly; the signed isolation test's plan sets no `ResourceClaimStateDirectory`. Reverting `PlatformAppModel.cs:138` to `AllocateSecondaryPorts` passes every test. Add a `ComposeRun` assertion that a peer `Acquire` of the composed Sentry gRPC port throws `CompositionResourceClaimConflictException` with `OwnerRunId == plan.RunId`.
  status: resolved
  resolution: Resolved by Story 2.4 round-2 signed IdenticalSelectionsOwnPortsCredentialsDiscoveryAndStorageAsync: ComposeRun owns the composed Sentry port and a peer Acquire names that run; see evidence/2-4/review-round-2/platform-affected.xml.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Preserve a runner workspace when owned resource removal leaves survivors or cannot verify absence.
  evidence: R4-B2; CompositionEngine.TearDownAsync currently invokes workspace deletion after Scanner.RemoveAsync regardless of Remaining, risking bind-mounted data for surviving owned containers; lifecycle policy is excluded from Story 2.3.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionEngine.TearDownAsync`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Bound the reference check payload's local deadline against actual invocation time.
  evidence: R4-B5; validate_invocation bounds deadlineAt minus startedAt but Context.remaining and SIGALRM use deadlineAt against current time, so a future startedAt enlarges the payload-local budget; retain the independent executor deadline.
  status: done 2026-12-14
  resolution: Bounded `Context` local deadline and `SIGALRM` budget in `checks/reference/runner.py` to `min(executor_deadline, invoked_at + min(duration, max_budget))` with monotonic tracking while retaining the independent executor `deadlineAt`, with 27 passing tests in `checks/reference/test_reference_suites.py`; see `_bmad-output/initiative-platform/plan-dw-1657-bound-reference-runner-local-deadline.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Require exactly one enrolled KEK for each tenant in the hosted Custody component profile.
  evidence: R4-B7; ComponentProfile.Validate permits two different protector ARNs attached to one tenant, while AwsKeyAccess.ReadTenantKekAsync later refuses the uncovered tenant; hosted Custody is excluded from Story 2.3.
  status: superseded (2026-12-14)
  resolution: `ComponentProfile.Validate` in `infrastructure/Hexalith.Platform.Custody.Dapr/ComponentProfile.cs` already enforces `Keks.Count(k => k.TenantId == tenant) == 1` for every tenant; verified in `ReviewRegressionTests.StartupAndProfiles`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Exercise the real AwsKeyAccess adapter's rejection of a mismatched KMS decrypt response ARN.
  evidence: R4-V1; the verification review found only production wiring references the adapter and key tests use FakeNative, so deleting DecryptResponse.KeyId validation would pass the existing suite; use a native API double in the hosted provider's conformance harness.
  status: done 2026-12-14
  resolution: Extended `AwsKeyAdapterTests` (and added `Fixture.UseNative` in `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/Program.cs`) to exercise the real `AwsKeyAccess` adapter directly and through the hosted `SemanticProvider`/`KeyExchange` conformance path over `ApiDouble<IAmazonKeyManagementService>` with valid `DescribeKeyAsync` metadata and mismatched/empty/null/case-variant/bare-id `DecryptResponse.KeyId` (plus null/short `Plaintext` guards in `AwsKeyAccess.cs` and plaintext buffer zeroing checks); verified by mutation check and full standalone runner (`passed=33 failed=0`); see `_bmad-output/initiative-platform/plan-dw-1665-aws-key-access-decrypt-arn-mismatch-test.md`.

## Deferred from: code review of spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md (2026-10-23, round 2)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Confirm `RunEndpoints.Observe` cannot throw for a healthy resource with an unallocated endpoint.
  evidence: Unverified (maybe-false; medium if true). `RunReadiness.Observe` now calls `RunEndpoints.Observe` for every healthy resource on all run paths, including `CurrentUnready`, `ReportObservedFailureAsync` and progress writes; any unallocated endpoint throws `InvalidDataException`, which would suppress the failure document for run/debug/test. Settle by confirming whether Aspire 13.6 can report a resource `Healthy` before every endpoint is allocated (proxyless or sidecar endpoints); if it can, return only allocated endpoints from `Observe` and refuse unallocated ones only in `TestEnvironmentDescriptorWriter`.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`references/Hexalith.Builds/src/hosts/Hexalith.Builds.Module.AppHost/RunEndpoints.cs` and `RunReadiness.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Reject special files before opening test-environment contracts.
  evidence: R3-B7: the independently delivered Story 2.2 TestEnvironmentContractReader.Read opens File.OpenRead before CanSeek/cancellation, so a Unix FIFO can block. Reuse its owner nonblocking primitive and add refusal coverage.
  status: superseded (2026-12-14)
  resolution: Already fixed in pinned external `Hexalith.Builds` `6.17.6` (`TestEnvironmentContractReader.Read` now opens via `SelectedNativeTestReport.OpenWithoutBlocking` before checking `CanSeek` and size, covered by `ResultReaderRejectsWriterlessFifoWithoutBlockingAsync`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Suppress native diagnostic PEM blocks across independently emitted lines.
  evidence: R3-B8: concurrent PlatformDaprDiagnosticRedactor has no multiline state; short body lines below its opaque-value threshold survive after the PEM header is redacted. Define and test block suppression in the diagnostics change.
  status: done 2026-12-14
  resolution: Added stateful `PlatformDaprDiagnosticRedactor.Redact(string, ref bool inPemBlock)` using linear-time `PemMarker()` matching and per-resource, per-`(instance, isErrorMessage)` PEM suppression tracking in `PlatformDaprDiagnosticResource.RedactLine` so short PEM body lines across separate `LogLine` entries are redacted without cross-resource/stream state leakage; verified by 14 passing tests in `tests/Hexalith.Platform.Composition.Tests/PlatformDaprDiagnosticsTests.cs` (0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Bound aggregate checkpoint payload memory before reconstructing custody state.
  evidence: R3-B9: independent CheckpointArchive.DecodeAsync keeps every loaded byte array after bounded concurrent reads; 21,001 individually valid payloads can exceed process memory. Add an aggregate budget and exhaustion test in the custody owner.
  status: done 2026-12-14
  resolution: Added `CheckpointArchive.MaximumAggregatePayloadBytes` (256 MiB) checked preflight accounting for both distinct `ObjectVersion` bytes and expanded `Payloads` bytes in `CheckpointArchive.DecodeAsync` (failing closed with `AuthorityUnavailableException` before any `read` call) and `CheckpointArchive.Prepare` (failing before immutable writes), while preserving existing capacity bounds and legal manifest/transition fixtures; added distinct, expanded, invalid-size, exact-boundary, and `Prepare`/`EncodeAsync` exhaustion assertions in `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/CheckpointCapacityTests.cs` and verified with Release build (0 warnings) and full standalone runner (`passed=34 failed=0`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Verify whether native-result response streams can exceed advertised object length.
  evidence: R3-B10: unverified, medium if true. Independent AwsAuthorityStore.FindIntentResultAsync copies its response stream before comparing ContentLength. Establish whether the supported AWS transport permits oversized stream reads, then use bounded streaming if needed.
  status: done 2026-12-14
  resolution: Extracted shared `AwsAuthorityStore.ReadBoundedResponseAsync` (64 KiB chunked reads capped to `Math.Min(buffer.Length, maximumBytes - output.Length + 1)`, failing closed with `AuthorityUnavailableException` as soon as bytes exceed `maximumBytes` without buffering excess) and wired both `FindIntentResultAsync` and `ReadObjectAsync` to bound reads to `result.ContentLength` (`<= CustodyBindingContract.MaximumOriginalBytes`), closing the HTTP/2 and HTTP/1.1 chunked+Content-Length overrun vector; verified with `aws-store-bounded-intent-result-stream` in `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/NativeStoreTests.cs` (covering 1 GiB overrun, 1-byte overrun, `MaximumOriginalBytes` overrun, truncation, invalid `ContentLength`, null stream, 404, and `ReadImmutableAsync` overrun), Release build (0 warnings), and full standalone runner (`passed=35 failed=0`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Exercise a successful package-mode suite descriptor handoff after v2 declaration publication.
  evidence: R3-V1: filed regression gap: successful provisioning fixtures use source mapping and package selection coverage stops before a ready session. Current authoritative DefaultReleaseSnapshotHashes is empty, so a valid package closure is unavailable; add the positive native-child/descriptor test when released v2 declarations and pins exist, without bypassing authority checks.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`ModuleCommandExecutionService`, `CompositionEngine`, `NativeTestExecutor`, and `internal` `CompositionEngineOptions.PlatformStartOverride` test seam); Platform already covers offline package-mode composition separately.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Assert retained diagnostics through the actual retention composition registration.
  evidence: R3-V2: filed regression gap in concurrent diagnostics work: dedicated tests register capture manually; the real ComposeRun retention test publishes BeforeStart but only checks arguments/environment. Observe console and final state files through production registration.
  status: done 2026-12-14
  resolution: Exposed read-only `Applications` and `RedactionSecrets` properties alongside `DiagnosticsDirectory` on `PlatformDaprDiagnostics` (snapshotting constructor inputs once) and added `RetentionComposeRunRegistersAndCapturesNativeSidecarDiagnosticsEndToEndAsync` (`useStateDirectory: false` and `true`) in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` (plus non-retention absence check in `NonRetentionComposeRunSucceedsWhenRetentionHostPredicateIsFalseAsync`), verifying production `ComposeRun` DI/eventing registration, exact directory/5-sidecar/secret inputs, real `ResourceLoggerService` and `ResourceNotificationService` capture across all 5 sidecars, secret redaction (both generic-regex-bypassing `>= 8`-char environment values and cryptographic tokens), `apphost.lifecycle.jsonl`, and `capture-stopped` receipts after `app.DisposeAsync()`; verified with `PlatformRetentionProfileTests` (`58/58`) and `PlatformDaprDiagnosticsTests` (`15/15`, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-recovery-execution-boundary.md`
  summary: Preserve a failed composition workspace even when its diagnostic marker cannot be written.
  evidence: Pre-existing concurrent composition change, outside Story 4.27 driver implementation. PlatformCompositionWorkspace.MarkFailed suppresses IOException/UnauthorizedAccessException, while Dispose checks only FailureMarker existence; an existing failed workspace with a failed marker write is therefore deleted. Retain failure state independently and cover a write-refused existing workspace.
  status: done 2026-12-14
  resolution: Tracked normalized existing non-symlink failed workspace paths in a thread-safe `PlatformCompositionWorkspace.FailedWorkspaces` dictionary (with OS path comparison and stale-entry pruning) inside `MarkFailed`, and updated `Dispose()` to preserve the workspace and purge non-diagnostic entries whenever either `FailureMarker` is a regular file or the normalized path is tracked (idempotently across repeated `Dispose()` calls, while non-existent and symlink paths remain untracked); added colliding-marker, read-only (`0500`) workspace, and missing/symlink non-leak regression tests in `tests/Hexalith.Platform.Composition.Tests/PlatformCompositionWorkspaceFailureDiagnosticsTests.cs` (`15/15` passed, plus `PlatformDaprToolchainTests` workspace methods `2/2`, `PlatformDaprDiagnosticsTests` `15/15`, `PlatformCompleteEnvironmentTests` `1/1`, and `Hexalith.Platform.Works.Tests` `193/193`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-recovery-execution-boundary.md`
  summary: Resolve the actual Platform checkout root when a nested Works AppHost also has normal AppHost markers.
  evidence: Pre-existing concurrent composition change, outside Story 4.27 driver implementation. WorksPreviewModel.LocatePlatformRoot chooses the nearest apphost.cs/aspire.config.json ancestor; nested markers can exclude only the nested host and permit certificate storage elsewhere inside the real checkout. Resolve checkout identity independently and cover the nested-marker case.
  status: done 2026-12-14
  resolution: Promoted `WorksPreviewModel.LocatePlatformRoot` to an `internal static` helper that walks the normalized ancestor chain to resolve the Platform checkout root independently of nested AppHost markers (`Hexalith.Platform.slnx` first, then `.git` directory/file, falling back to the outermost `apphost.cs` + `aspire.config.json` ancestor and finally the normalized `appHostDirectory`); added nested-marker refusal tests (`git-directory`, `git-file`, `solution-file`, `outer-apphost-markers`) and direct `LocatePlatformRoot` precedence/normalization tests in `tests/Hexalith.Platform.Composition.Tests/PlatformRunIsolationReviewTests.cs` (`10/10` passed, plus `Hexalith.Platform.Works.Tests` `193/193`, `PlatformAmbientDaprPreflightTests` `45/45`, and `eng/test_verify_works_host.py` `103/103`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

## Deferred from: code review of spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md (2026-10-23, round 3)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Same open item as the round-2 `RunEndpoints.Observe` entry above (healthy resource with an unallocated endpoint); re-raised by three layers, not a new defect.
  evidence: Unverified (maybe-false; medium if true). New corroboration toward false: the Story 2.3 round-3 live check showed Aspire 13.6.3 `DcpExecutor.PrepareServices` allocates every proxyless endpoint port before resources start. Settle by observing reference-composition progress snapshots under run/debug, or by confirming no 13.6 resource type can report `Healthy` with an unallocated endpoint.
  triage: skipped 2026-12-14 (blocked). Duplicate of round-2 `RunEndpoints.Observe` entry; owned by external `Hexalith.Builds` repository.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Avoid the inherited synchronous readiness.json open during terminal recording, which can hang on a child-created FIFO after stopping cancellation.
  evidence: Completion-review B1/E1; the read is present verbatim at Builds baseline 66b9136a0b223925e51177a51eb48852e2f12787. Parent reproduced cancelled=True and completed=False after 1200 ms with a 200 ms token against the current compiled assembly; see evidence/2-4/review-round-3/readiness-fifo-parent-reproduction.json. Use runner-held readiness or the existing nonblocking bounded input mechanism.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionEngine.cs`, `NativeTestExecutor.cs`, `RunReadiness.cs`); does not live in Platform `src/`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Define and enforce per-entry descendant completion for shared-environment batches without stopping shared run resources.
  evidence: Completion-review B2; CompositionProcess.RunCoreAsync is byte-equivalent to Builds baseline 66b9136a0b223925e51177a51eb48852e2f12787 and returns on a successful parent exit plus drained streams without descendant quiescence. Detached inherited children can remain while the next command runs. Final run ownership cleanup exists; stronger entry supervision needs a separate lifecycle/ownership policy and a detached-child regression.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Builds` repository (`CompositionProcess.RunCoreAsync` in `Hexalith.Builds.Tooling`); does not live in Platform `src/`.

## Deferred from: code review of spec-2-3-make-local-composition-resources-run-scoped.md (2026-10-23, final-state)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Make `AllocateOwnedSecondaryPorts` exhaustion reachable or remove its dead throw.
  evidence: Story 2.4 resource-claim code (`1622516`). At `src/Hexalith.Platform.Composition/PlatformAppModel.cs:417` the `when (attempt < 63)` filter lets the 64th `CompositionResourceClaimConflictException` escape, so the "No independent secondary runner port allocation is available." throw is unreachable; no test exhausts the claim retries.
  status: done 2026-12-14
  resolution: Removed the `when (attempt < 63)` guard in `PlatformAppModel.AllocateOwnedSecondaryPorts` so all 64 claim-conflict attempts are caught, captured `lastConflict`, and wrapped it in `InvalidOperationException("No independent secondary runner port allocation is available.", lastConflict)` to preserve blocking-owner diagnostics; added 64-attempt exhaustion (`SecondaryAllocationExhaustionWrapsFinalClaimConflict`) and 64th-attempt recovery (`SecondaryAllocationSucceedsOnFinalRetryAttempt`) tests in `tests/Hexalith.Platform.Composition.Tests/PlatformRunIsolationTests.cs` (`5/5` secondary-port tests and `9/9` non-EventStore-manifest isolation tests passed); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Remove retention diagnostics written into the real Memories checkout by the retention composition test.
  evidence: `RetentionSelectedComposeRunAdoptsGraphCallbacksReadinessAndIsolatedControlPortsAsync` publishes BeforeStart through the Story 4.27 `PlatformDaprDiagnostics` registration, which writes `references/Hexalith.Memories/artifacts/retention/<runId>/diagnostics/native-sidecars`; the test's `finally` deletes only its workspace. Nine gitignored run folders were present on 2026-10-23. Delete that run's diagnostics directory in the test cleanup.
  status: done 2026-12-14
  resolution: Relocated retention native-sidecar diagnostics out of `references/Hexalith.Memories` via `PlatformAppModel.RetentionDiagnosticsPath(PlatformCompositionOptions)` (`<ResourceClaimStateDirectory>/diagnostics/<runId>/native-sidecars` when set, else `<Workspace>/diagnostics/native-sidecars`), removed the 4 leftover gitignored run directories under `references/Hexalith.Memories/artifacts/retention/`, and asserted in `RetentionSelectedComposeRunAdoptsGraphCallbacksReadinessAndIsolatedControlPortsAsync` and new isolation tests in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` (`56/56` passed, plus `PlatformDaprDiagnosticsTests` `15/15`) that zero files are written into the Memories checkout; see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Prove the activated retention gate refuses access after `ExecutionDeadlineUtc` while the extended certificate is still valid.
  evidence: Unverified (maybe-false; medium if true). Story 2.4 `PlatformRetentionProfile.PreStartValidityCeiling` extends `AccessTelemetryLifecycle__CapabilityEvidence__ValidUntilUtc` and the server certificate past `ExecutionDeadlineUtc`; its comment relies on the gate deadline, but no Platform test exercises gate refusal with a still-valid certificate. Settle with a gate test past the execution deadline.
  triage: skipped 2026-12-15 (blocked). Gate activation/renewal lives in internal `Hexalith.Builds` (`CompositionSelectedTestGate.cs`, already tested by `SelectedObservationTests.RenewalAdvancesCapsAndFailsClosedAsync`) and gate access enforcement lives in external `Hexalith.Memories` (`AccessTelemetryQualificationGateFile.cs`).

## Deferred from: code review of spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md (2026-10-23, round 4)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Same open item as the round-2 and round-3 `RunEndpoints.Observe` entries (healthy resource with an unallocated endpoint). Re-raised again; not a new defect.
  evidence: Unverified (maybe-false; medium if true). Blind Hunter, Edge Case Hunter and Verification Gap raised it again, naming progress (`RunReadiness.cs:314,343,352`) and failure-report (`:412`) call paths. The settling evidence is unchanged: observe reference-composition progress snapshots under run/debug, or confirm that no Aspire 13.6 resource type can report `Healthy` with an unallocated endpoint.
  triage: skipped 2026-12-14 (blocked). Duplicate of round-2 `RunEndpoints.Observe` entry; owned by external `Hexalith.Builds` repository.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Add a regression for a healthy resource with an unallocated endpoint once the `RunEndpoints.Observe` behaviour is settled.
  evidence: Round-4 Verification Gap finding. `AppHostRunnerValidationTests.HealthyReadinessWritesMetadataAndFinalProgressAsync` covers only allocated endpoints, and no test reaches the `RunEndpoints.Observe` throw. If `Observe` is changed to return only allocated endpoints, the suite still passes. The descriptor would then silently omit that endpoint instead of refusing handoff. Assert no-launch at whichever layer the settled behaviour places the refusal: readiness, or `TestEnvironmentDescriptorWriter`.
  triage: skipped 2026-12-14 (blocked). Depends on external `Hexalith.Builds` repository (`RunEndpoints.cs`, `TestEnvironmentDescriptorWriter`, `AppHostRunnerValidationTests`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-4-provision-a-run-owned-environment-for-a-test-suite.md`
  summary: Same open item as the round-2 R3-V2 entry (retention `PlatformDaprDiagnostics` registration never asserted through `ComposeRun`). Re-raised; not a new defect.
  evidence: Round-4 Verification Gap finding. `PlatformAppModel.cs:364-371` (Story 4.27, `858d02c`) registers the directory, server application IDs and secret values of 8 or more characters. Deleting the block or emptying the secret list passes every composition test. Assert the registered instance after a retention `ComposeRun`.
  status: done 2026-12-14
  resolution: Duplicate of R3-V2 above (original L1754); `RetentionComposeRunRegistersAndCapturesNativeSidecarDiagnosticsEndToEndAsync` in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` now asserts both the registered `PlatformDaprDiagnostics` constructor inputs (`DiagnosticsDirectory`, all 5 `Applications`, exact `>= 8`-char `RedactionSecrets`) and behavioral redaction of `>= 8`-char environment values that generic regex rules alone would leave unredacted, so deleting the registration block or emptying the secret list fails the suite (`58/58` retention tests, `15/15` `PlatformDaprDiagnosticsTests`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

## Deferred from: Story 2.3 current-tree workflow review (2026-10-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Custody unpin authorization must bind the release revision to the attested current control revision.
  evidence: R5-B2, high: StatementVerifier.Authorize checks CurrentGuardRevision only against DispatchRevision; SemanticProvider unpin accepts ReleaseGuardRevision above the registered pin without an upper bound against that signed current state. An internally inconsistent enrolled signed claim can remove a pin before its claimed release revision exists. Independent Custody provider code, unchanged by local run isolation; add CurrentGuardRevision >= ReleaseGuardRevision and a signed refusal case in its owner work.
  status: done 2026-12-14
  resolution: `StatementVerifier.Authorize` now requires a positive `ReleaseGuardRevision` with `facts.CurrentGuardRevision >= releaseGuardRevision` for `unpin`, and `SemanticProvider` rejects null/non-advancing `ReleaseGuardRevision` explicitly; verified by `signed-unpin-release-revision-bound` in `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/ReviewRegressionTests.cs` (`passed=34 failed=0`) and a mutation check; see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Determine whether native-result streams can exceed their advertised length and enforce a streaming ceiling if needed.
  evidence: R5-B3, unverified medium: AwsAuthorityStore.FindIntentResultAsync uses CopyToAsync after a ContentLength check, unlike bounded ReadObjectAsync. Settle with an oversized injected native response plus the actual native SDK stream contract; no production overrun was demonstrated. Independent Custody provider work.
  status: done 2026-12-14
  resolution: Duplicate of R3-B10 above; fixed by extracting shared `AwsAuthorityStore.ReadBoundedResponseAsync` and using it in both `FindIntentResultAsync` and `ReadObjectAsync` bounded to `result.ContentLength`, verified by `aws-store-bounded-intent-result-stream` in `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/NativeStoreTests.cs` (`passed=35 failed=0`, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Resolve hosted Dapr component version selection for accepted providers requiring versions beyond v1.
  evidence: R5-B4, unverified medium: the Helm validator permits capability-prefixed provider types but templates/dapr.yaml always emits version v1. Establish an accepted hosted provider/version fixture before deciding whether to expose a version field or constrain supported bindings. Independent Story 4.5 export, not local composition.
  triage: skipped 2026-12-15 (blocked). Component rendering moved to `eng/helm-qualification/environment_components.py:_binding_spec`; still blocked on establishing an accepted hosted provider/version contract and fixture.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Assert composed retention diagnostics receive the intended retained directory and redaction inputs.
  evidence: R5-B9, medium: production PlatformAppModel.ComposeRun derives the directory and secrets, but existing composition tests do not inspect them; standalone helper tests cannot catch incorrect construction. Independent Story 4.27 diagnostics configuration.
  status: done 2026-12-14
  resolution: Exposed internal read-only `Applications` and `RedactionSecrets` alongside `DiagnosticsDirectory` on `PlatformDaprDiagnostics` and asserted exact directory, all 5 server resource IDs, and `>= 8`-char `servers.SelectMany(s => s.Environment)` redaction inputs (plus behavioral redaction) on the production `ComposeRun`-registered singleton in `RetentionComposeRunRegistersAndCapturesNativeSidecarDiagnosticsEndToEndAsync` (`tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs`, `58/58` passing); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Resolve the final secondary-port claim conflict diagnostic and unreachable exhaustion throw.
  evidence: R5-B10, low: attempt 63 escapes the attempt < 63 catch filter in PlatformAppModel.AllocateOwnedSecondaryPorts. The following generic throw cannot execute, although the concrete blocking-owner exception remains useful. Independent Story 2.4 claim lifecycle policy.
  status: done 2026-12-14
  resolution: Duplicate of the `AllocateOwnedSecondaryPorts` exhaustion entry above (original L1783); fixed by catching all 64 `CompositionResourceClaimConflictException` attempts in `PlatformAppModel.AllocateOwnedSecondaryPorts` and wrapping the final conflict in `InvalidOperationException("No independent secondary runner port allocation is available.", lastConflict)`, verified by `SecondaryAllocationExhaustionWrapsFinalClaimConflict` and `SecondaryAllocationSucceedsOnFinalRetryAttempt` in `tests/Hexalith.Platform.Composition.Tests/PlatformRunIsolationTests.cs` (`5/5` secondary-port tests and `9/9` non-EventStore-manifest isolation tests passed); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Verify production ComposeRun diagnostics emit retained native console and final capture-stopped receipts.
  evidence: R5-V1, medium, pre-verified: PlatformDaprDiagnosticsTests installs its own capture/eventing registrations, and PlatformRetentionProfileTests never asserts production capture output. Removing PlatformAppModel's production eventing registration leaves those tests passing. Independent Story 4.27 diagnostics wiring, distinct from constructor-input assertions.
  status: done 2026-12-14
  resolution: `RetentionComposeRunRegistersAndCapturesNativeSidecarDiagnosticsEndToEndAsync` (`tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs`) now exercises `PlatformAppModel.ComposeRun`'s production `IDistributedApplicationEventingSubscriber` registration through `BeforeStartEvent`, `ResourceLoggerService`, `ResourceNotificationService`, and `app.DisposeAsync()`, asserting all 5 `<sidecar>.console.jsonl` (normal lines + redacted secrets), `<sidecar>.state.jsonl` (`capture-started`, `Exited`/`ExitCode`/`LastObservedPid`, `log-stream-completed`, final `capture-stopped`), and `apphost.lifecycle.jsonl` (`58/58` retention tests and `15/15` `PlatformDaprDiagnosticsTests`, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Redact short PEM body lines across successive native console messages.
  evidence: R5-V3, medium: PlatformDaprDiagnosticResource.RecordLogs redacts each line separately; PlatformDaprDiagnosticRedactor is stateless and its opaque matcher starts at 40 characters. A short base64 body line after a redacted header survives. Existing coverage supplies the whole PEM block in one message. Independent Story 4.27 diagnostics redaction.
  status: done 2026-12-14
  resolution: Resolved alongside R3-B8 (L1733): `PlatformDaprDiagnosticRedactor.Redact(string, ref bool)` and per-resource/stream PEM suppression in `PlatformDaprDiagnosticResource` now redact short base64 PEM body lines across successive `LogLine` entries; verified by `PlatformDaprDiagnosticsTests` (`14/14` passed, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.

## Deferred from: code review of spec-2-3-make-local-composition-resources-run-scoped.md (2026-10-24)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Move retention native-sidecar diagnostics out of the Memories checkout.
  evidence: Medium, pre-existing Story 4.27 code (`858d02c`). `PlatformAppModel.ComposeRun` registers `PlatformDaprDiagnostics` at `Path.GetDirectoryName(Path.GetDirectoryName(RetentionArtifactsPath(...)))/diagnostics/native-sidecars`, i.e. `references/Hexalith.Memories/artifacts/retention/<runId>/diagnostics/native-sidecars`, for every retention run (not only the test). Story 2.3 requires mutable runtime files outside checkouts and documents only the retention build-output carve-out. Distinct from the final-state test-cleanup entry.
  status: done 2026-12-14
  resolution: Added `PlatformAppModel.RetentionDiagnosticsPath(PlatformCompositionOptions)` to target `<ResourceClaimStateDirectory>/diagnostics/<runId>/native-sidecars` (falling back to `<Workspace>/diagnostics/native-sidecars` when `ResourceClaimStateDirectory` is unset), validating `RunId` via `CompositionRunPlanFactory.IsRunId` and refusing any logical or symlink-resolved path inside `PlatformRoot` or mapped checkouts with `InvalidOperationException` before claiming ports or creating run state, while keeping `RetentionArtifactsPath` build isolation untouched; exposed `PlatformDaprDiagnostics.DiagnosticsDirectory`, cleaned leftover gitignored directories in `references/Hexalith.Memories/artifacts/retention/`, and verified with `PlatformRetentionProfileTests` (`56/56`) and `PlatformDaprDiagnosticsTests` (`15/15`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md`
  summary: Confirm the file-entry smoke's path-targeted `aspire wait`/`aspire stop` cannot select a same-path developer AppHost.
  evidence: Unverified (maybe-false; medium if true). `PlatformAppModelTests` starts `aspire start --apphost apphost.cs --isolated` but waits/stops with `--apphost <path>` only. Recorded smokes had no same-path Platform AppHost running. Settle by running the stop command against one non-isolated developer instance plus one isolated instance of the same `apphost.cs`; if ambiguous, target the started instance by its reported PID/identity.
  triage: skipped 2026-12-15 (blocked). Settling requires a live two-instance Docker/Aspire run (one non-isolated + one `--isolated`), and pinned Aspire CLI `17.0.0` exposes `--pid` only on `aspire stop`, not on `aspire wait`/`logs`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-native-client-certificate-delivery.md`
  summary: Register a failed peer startup RunId before readiness assertions in the Story 2.5 live lifecycle proof.
  evidence: PlatformLocalRunLifecycleTests.cs:47-50 asserts success before adding the returned run identity; incomplete startup teardown therefore misses the final cleanup retry. Observed in concurrent Story 2.5 work, not caused by certificate delivery.
  status: done 2026-12-15
  resolution: Extracted `PlatformLocalRunLifecycleTests.RequireStartedPeer` (`tests/Hexalith.Platform.Composition.Tests/PlatformLocalRunLifecycleTests.cs`) to record non-empty `startedPeer.RunId` in `owned` before asserting `ToolExitCode.Success` and non-null `Session` so `finally` cleanup retries incomplete peer startups; verified with offline tests `FailedPeerStartupTracksIssuedRunIdBeforeReadinessAssertion` and `PeerStartupTrackingIgnoresMissingRunIdAndTracksRunIdWhenSessionMissing` (`3` passed, `1` live test skipped without `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1`, build succeeded with `-p:TreatWarningsAsErrors=true`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-native-client-certificate-delivery.md`
  summary: Attempt final cleanup independently for every owned lifecycle-test run and aggregate failures afterward.
  evidence: PlatformLocalRunLifecycleTests.cs:119-124 awaits down and asserts emptiness inside an unguarded foreach; the first exception or leftover assertion bypasses all later owners (B68 and E61). Concurrent Story 2.5 fixture, outside native certificate implementation.
  status: superseded (2026-12-15)
  resolution: Already fixed by commit `cfd8de08`: `PlatformLocalRunLifecycleTests.cs` delegates `finally` teardown to `CleanupOwnersAsync` with per-owner `try/catch` across up to 2 attempts, writes `cleanup-audit.json`, and asserts failures only afterward; verified by offline `FinalCleanupAttemptsEveryOwnerDespiteFailuresAsync`.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-native-client-certificate-delivery.md`
  summary: Select the Redis peer by explicit resource identity in the Story 2.5 live lifecycle proof.
  evidence: PlatformLocalRunLifecycleTests.cs:53-54 calls redis-cli on peerBefore.ContainerIds.First(), while CompositionRunResourceScanner returns all containers bearing the run label; eng/test-environment-provisioning/suite.py already selects resourceId=redis. Concurrent Story 2.5 fixture, outside native certificate delivery.
  status: superseded (2026-12-15)
  resolution: Already fixed since initial commit `a7184d68`: `PlatformLocalRunLifecycleTests.cs` selects `peer.Plan.RedisContainerName` explicitly rather than `peerBefore.ContainerIds.First()`.

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md (2026-10-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Off-Linux process discovery is never marked unverified by a normal test.
  evidence: Pre-verified medium. `CompositionRunResourceScanner.FindAsync` sets `Unverified` and discovery failure `processes` when the OS is not Linux. The normal lane is Linux and there is no OS seam, so a Windows-only assertion would be skipped the same way the existing Windows skips are.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionRunResourceScanner.cs`), and non-Linux OS runtime is unqualified on Linux CI.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: The post-initialize state read is null-forgiving.
  evidence: Unverified, medium if true. `CompositionEngine` line 301 assigns `TryReadAsync` with the null-forgiving operator immediately after `InitializeStateAsync`. Settle by confirming whether a null read is recorded as a startup failure or escapes as a null dereference.
  status: superseded (2026-12-15)
  resolution: Already fixed in pinned `references/Hexalith.Builds` (`CompositionEngine.cs`): `InitializeStateAsync` returns `CompositionRunState` directly with no null-forgiving `TryReadAsync(...)!`.

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md (2026-10-25, committed-state review)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Keep claim transaction contention within the original cleanup stopping allowance (D1).
  evidence: Medium, pre-existing. `CompositionResourceClaimStore.OpenTransaction` synchronously waits up to two seconds for `transaction.lock` without a stopping token; `CompositionEngine.TearDownAsync` calls `ReleaseOwned` after runtime/workspace deletion. Both the call and implementation predate the reviewed Builds baseline `3052386abb54ff111f498a8f6424300ea7cdda93`, so this is deferred separately from the story's 13 patch findings.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionResourceClaimStore.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Make workspace tree deletion observe the stopping allowance throughout traversal.
  evidence: Final workflow review CB3 verified that synchronous recursive Directory.Delete can exceed cancellation; the exact deletion predates Story 2.5 at Builds baseline 3052386abb54ff111f498a8f6424300ea7cdda93.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Preserve Linux process-discovery uncertainty when a live owned process makes its environment unreadable.
  evidence: Final workflow review CE1 reproduced PR_SET_DUMPABLE=0 causing an owned tagged process to be omitted with verified emptiness; the Linux exception handling and scan behavior are unchanged from Builds baseline 3052386abb54ff111f498a8f6424300ea7cdda93.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionProcessEnvironmentReader.cs`).

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md (2026-10-25, full-story review)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Let Windows cleanup reach verified absence when same-user processes cannot be inspected (Q3).
  evidence: Medium, unverified on this Linux host. `CompositionProcessEnvironmentReader.ReadWindows` (Builds `b215213`, lines 91-95) treats an `OpenProcess(0x410)` denial as unverified unless the process has a foreign SID or has exited. On UAC hosts, an elevated process of the same user is likely unreadable from a medium-integrity runner, so `down` never completes, claims are never released, and tracking persists. Deferred by owner decision: Windows/macOS native runtime is explicitly unqualified, and the dev lane is Linux/WSL. Candidate fixes: exclude processes whose token integrity is higher than the runner's, or scope discovery to descendants or the job object of the recorded AppHost. Settle during Windows/macOS native qualification.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionProcessEnvironmentReader.cs`) and deferred to Windows/macOS native qualification (owner decision Q3).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Validate process creation identity before deleting discovered PIDs so PID reuse cannot terminate an independent peer.
  evidence: The baseline CompositionRunResourceScanner discovers bare PIDs and later reopens them in TryKill without creation-time or held-handle verification; the new unverified-observation merge can prolong the existing race. Workflow review B3/E3, 2026-10-25.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionRunResourceScanner.cs`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Apply exact captured secret filtering or trusted snapshots to optional retained plan/readiness metadata.
  evidence: Baseline CopySelectedMetadataAsync already rereads child-writable JSON and relies only on ManifestSecretDetector; arbitrary captured token values under innocuous properties can pass SafeMetadata. Workflow review B4, 2026-10-25.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine.cs:CopySelectedMetadataAsync`).

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md (2026-10-25, delta review)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Run the Windows no-follow, shared-read metadata open path on Windows (W10).
  evidence: Medium, unverified on this Linux host. In Builds `7116b16`, `SelectedNativeTestReport.OpenWithoutBlocking` opens Windows files with `CreateFileW` (`FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_OVERLAPPED`) and rejects any reparse point through `GetFileInformationByHandleEx(FileAttributeTagInfo)` (lines 203-221). Every workflow runs on `ubuntu-latest`, so `FinalComponentSymlinksRefuseAtomically`, `ExclusiveLocksRefuseUntilReleased` and every runner metadata read take only the Unix branch. Dropping the reparse check, or the overlapped flag while `isAsync: true` stays, would ship with CI green. CI workflow changes are out of scope for story 2.5, and Windows native runtime qualification is deferred by owner decision Q3. During that qualification, also check two Windows-only defects: non-link reparse tags (cloud placeholders, dedup) are refused, and the raw path has no `\\?\` prefix for paths of 260 or more characters.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`SelectedNativeTestReport.cs`) and requires Windows CI / Q3 qualification.

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md (2026-10-26)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: `ClaimedPorts` still opens every claim with `File.OpenRead`.
  evidence: Pre-existing. `CompositionResourceClaimStore.ClaimedPorts` (`CompositionResourceClaimStore.cs:148`) still uses `File.OpenRead` for every `*.json` claim, so one link, oversized file, or unreadable claim fails port discovery for every owner. The story's new receipt and owner reads use `OpenWithoutBlocking`. This method was not introduced by the five story commits.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionResourceClaimStore.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: One bad Windows session SID aborts owned-process discovery.
  evidence: Not actionable now. `CompositionProcessEnvironmentReader.ForeignWindowsProcesses` (`CompositionProcessEnvironmentReader.cs:213`) constructs `SecurityIdentifier` inside the WTS loop with no per-entry catch, so `ArgumentException` leaves `Find` and is not one of `RemoveAsync`'s teardown exceptions. Owner decision Q3 leaves Windows/macOS native qualification out of story 2.5, and the dev lane is Linux/WSL. Settle with that qualification.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionProcessEnvironmentReader.cs`) and deferred under owner decision Q3.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Windows metadata reads ignore `respectSharing`.
  evidence: Not actionable now. `SelectedNativeTestReport.OpenWithoutBlocking` (`SelectedNativeTestReport.cs:203`) returns on the Windows branch before the Unix `flock` check, so `respectSharing: true` does not refuse an exclusive writer. Same Q3/W10 boundary as the existing Windows open-path deferral. The Unix interruption bug is a separate patch.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`SelectedNativeTestReport.cs`) and deferred under owner decision Q3/W10.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-custody-current-inventory-binding.md`
  summary: B04 — KV2 metadata publication has no CAS in this path.
  evidence: KV2 metadata publication has no CAS in this path. Whether another authorized writer can interleave during the restricted provisioner window is unverified; before future publication the provider owner must establish exclusive writer authority or a native conditional-publication mechanism. Current exact original/readback metadata was independently verified.
  status: superseded (2026-12-15)
  resolution: Already hardened in `eng/ext-secrets-1/bind_isolated_custody.py:421-424` to fail closed with `provider-native-metadata-fence-required-no-publication` before any future write (already-completed publication still reconciles).

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-custody-current-inventory-binding.md`
  summary: B07 — Earlier preload helper fails closed if cleanup succeeded before its completion marker was retained.
  evidence: Earlier preload helper fails closed if cleanup succeeded before its completion marker was retained. This pre-existing operational recovery gap repeats no key operation; retain exact original UID cleanup reconciliation as follow-up.
  status: superseded (2026-12-15)
  resolution: Already fixed in `eng/ext-secrets-1/preload_isolated_image.py` (`reconcile_completion` reconciles completed cleanup from retained create-response identities and confirmed pod/secret absence as `CompletedCleanupReconciled`), covered by `eng/ext-secrets-1/test_preload_isolated_image.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-secrets-1-custody-current-inventory-binding.md`
  summary: B09 — Earlier administration helper caps state reads at 1 MiB while repository capacity is 16 MiB.
  evidence: Earlier administration helper caps state reads at 1 MiB while repository capacity is 16 MiB. Current state is small and verified; align client bounds before retained audit reaches that cap.
  status: superseded (2026-12-15)
  resolution: Already fixed in `eng/ext-secrets-1/install_hmac_authority.py` (`ADMINISTRATION_RESPONSE_LIMIT = 16 * 1024 * 1024`, matching `AuthorityRepository.MaximumStateBytes`), verified by `eng/ext-secrets-1/test_install_hmac_authority.py`.

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs (2026-10-28)

- Live lifecycle test and `suite.py` `lifecycle-*` profiles run only with `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1`; add a Python unit test for the profile branches or a scheduled live job.
  status: done 2026-12-15
  resolution: Added deterministic non-live `unittest` suite `eng/test-environment-provisioning/test_hooks.py` covering `suite.py` (`lifecycle-success`, `lifecycle-failure`, `lifecycle-timeout`, two-peer `descriptor-isolation` with isolated and shared fake RESP TCP servers, and invalid descriptor/run-ID/non-loopback refusals) and `startup-verify.sh` (valid/invalid `HEXALITH_G4_RUN_ID`, normal exit `0`, `--fail-after-readiness` exit `42`) without modifying `manifest.v2.json`, `suite.py`, or `startup-verify.sh`; verified via `python3 -B -m unittest discover -s eng/test-environment-provisioning -p 'test_*.py' -v` (`11/11` passed); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.
- AC2 live proof does not resolve `diagnostics[].reference`/`contentIdentity` or scan for credentials; confirm Builds `TestResultWriterTests` cover it.
  triage: skipped 2026-12-15 (blocked). Confirmed Builds `TestResultWriterTests.cs:250-296` covers `diagnostics[].reference`/`contentIdentity` and secret refusal; Platform live-proof assertions require `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1` Docker+Dapr execution.
- Unverified (medium if true): late `WriteStateAsync` resurrecting state after concurrent `down`; fabricated identities in `RecordTestOutcomeAsync` without owner state; `down` of an unknown run id leaving diagnostics dir + `cleanup.lock`; `onOutcome` failure skipping archival; removed archive-failure downgrade of a passing result; unscreened `justification`/leftover ids in `test-result.json`.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine.cs`, `TestResultWriter.cs`).

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs (2026-10-28)

- `down` on an unknown well-formed run ID may create diagnostics dir and locks (unverified, medium if true).
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine.cs:DownCoreAsync`).
- `list` `FailureRunIds` vs `TestResultWriter` `failureRunIds` can disagree for unretained failures (unverified).
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`TestResultWriter.cs`, `CompositionRunListingEntry`).
- Live lifecycle test lacks diagnostics-reference existence/hash assertions (AC2) and a cancellation scenario; skipped without `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1`.
  triage: skipped 2026-12-15 (blocked). Requires `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1` live Docker+Dapr execution environment to verify.
- `CompositionDurableFlush` fsync failure path and directory fsync after rename untested.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionDurableFlush.cs`).
- Platform edge cases unverified: macOS argv empty arg, Windows OpenProcess denial, Windows OpenWithoutBlocking absence, owner receipts never deleted, `Directory.Move` onto empty dir.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` and unqualified macOS/Windows paths on Linux CI.
- `suite.py` / `startup-verify.sh` lifecycle hooks have no non-live test.
  status: done 2026-12-15
  resolution: Covered by deterministic non-live `unittest` suite `eng/test-environment-provisioning/test_hooks.py` exercising all `suite.py` profile branches and `startup-verify.sh` exit paths (`11/11` passed via `python3 -B -m unittest discover -s eng/test-environment-provisioning -p 'test_*.py' -v`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-3 (medium) — AuthorityRepository writes its durable initialized marker before genesis Save; an interruption can leave a marker-only directory that conservatively refuses forever.
  evidence: AuthorityRepository writes its durable initialized marker before genesis Save; an interruption can leave a marker-only directory that conservatively refuses forever. Safe recovery must distinguish first initialization from lost previously committed state. This separately delivered isolated HMAC repository is absent from source22 owned paths and unchanged by all21 source23 paths; it was introduced at695b08853e726a1e8d95c51a0a59b7b4c25c89fe, outside this shared-target build implementation.
  status: done 2026-12-15
  resolution: Reordered `AuthorityRepository.LockedAsync` in `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs` to durably commit genesis `authority.json` via `Save` before atomically creating, fsyncing, and directory-flushing the `initialized` marker via `WriteAtomicFile`, and to self-heal a missing `initialized` marker on valid existing `authority.json` load before returning or mutating while preserving fail-closed `IOException` when `authority.json` is missing after `initialized` exists; added 8 crash-window/self-heal/post-commit-deletion regression test cases in `tests/Hexalith.Platform.Secrets.Authority.Tests/AuthorityRepositoryTests.cs` (`111/111` passed, `0` warnings with `-p:TreatWarningsAsErrors=true`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-4 (high) — The separate AuthorityRepository retains every exact audit receipt in the same16MiB envelope; Save rejects overflow before any further update, including revocation.
  evidence: The separate AuthorityRepository retains every exact audit receipt in the same16MiB envelope; Save rejects overflow before any further update, including revocation. Rollover must preserve exact originals and retention rather than discard audit. Same independently delivered695b08853e726a1e8d95c51a0a59b7b4c25c89fe module, absent from source22 ownership and unchanged in this build.
  status: done 2026-12-14
  resolution: `AuthorityRepository` now rolls older audit receipts into durable, atomic, SHA-256-verified immutable archive segments (`audit-archive-<seq>-<guid>.json`) indexed by the envelope hash before `authority.json` can exceed its bound, preserving all exact original receipts, idempotency/conflict checks across archives, and revocation under high audit volume while keeping `AuthorityState` backward-compatible; verified by 102 passing tests (including 17 in `AuthorityRepositoryTests`) in `tests/Hexalith.Platform.Secrets.Authority.Tests`; see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-5 (medium) — The separate operational authority repository creates an arbitrary directory, uses a permanent FileShare.None writer lock and fsync, and /ready reports local storage readiness without independently enrolled persistence/restore-domain/held-inode evidence.
  evidence: The separate operational authority repository creates an arbitrary directory, uses a permanent FileShare.None writer lock and fsync, and /ready reports local storage readiness without independently enrolled persistence/restore-domain/held-inode evidence. That does not qualify the full independent authority; all qualification flags remain false. Storage eligibility hardening belongs to the existing695b08853e726a1e8d95c51a0a59b7b4c25c89fe isolated authority delivery, unchanged by this build.
  triage: skipped 2026-12-15 (blocked). Independently enrolled persistence/restore-domain evidence requires an approved deployment and enrollment contract decision beyond local single-replica PVC storage (`eng/ext-secrets-1/README.md:287`).

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-6 (high) — AuthorityHttp maps channel middleware before JWT auth and reads AdministratorChannelTokenFile with unbounded ReadAllTextAsync on every /admin request.
  evidence: AuthorityHttp maps channel middleware before JWT auth and reads AdministratorChannelTokenFile with unbounded ReadAllTextAsync on every /admin request. A stalled/special/oversized input can retain unauthenticated work. This is the independently delivered isolated HMAC HTTP server introduced at695b08853e726a1e8d95c51a0a59b7b4c25c89fe, not the changed independent qualification receiver; source22/source23 do not own or alter it.
  status: superseded (2026-12-14)
  resolution: Already fixed in `src/Hexalith.Platform.Secrets.Authority/AuthorityHttp.cs` (pre-auth middleware bypasses `/admin`, JWT auth + `"authority-administrator"` policy run before endpoint filter) and `AdministratorChannelTokenReader.cs` (bounded Linux `open(O_NONBLOCK|O_CLOEXEC)` + `statx` 8192-byte limit + non-queuing semaphore + timeout), covered by `tests/Hexalith.Platform.Secrets.Authority.Tests/AdministratorChannelTests.cs`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-7 (medium) — The separately delivered custody Program synchronously File.ReadAllText loads the public permitted-reference file before startup; there is no size/type/deadline gate.
  evidence: The separately delivered custody Program synchronously File.ReadAllText loads the public permitted-reference file before startup; there is no size/type/deadline gate. Source23 changes the shared runtime-reference loader but never invokes or changes this independent allowlist startup path. Existing custody source at695b08853e726a1e8d95c51a0a59b7b4c25c89fe needs bounded acquisition separately.
  status: superseded (2026-12-15)
  resolution: Already fixed by commit `30cb12bd`: `src/Hexalith.Platform.Secrets.Custody/Program.cs` registers `PermittedReferencesStartup` (`PermittedReferencesFileReader`: `O_NONBLOCK|O_CLOEXEC`, `statx` regular-file + 1 MiB bound, 2s deadline, non-queuing semaphore), verified by `PermittedReferencesStartupTests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-8 (medium) — The standalone custody AuthenticatedSecretsInvoker uses an explicit http://127.0.0.1:3500 base address although its DaprClientBuilder uses injected SDK settings.
  evidence: The standalone custody AuthenticatedSecretsInvoker uses an explicit http://127.0.0.1:3500 base address although its DaprClientBuilder uses injected SDK settings. A legitimate nondefault Dapr port can split those clients and refuse operations. This operational workload was independently delivered at695b08853e726a1e8d95c51a0a59b7b4c25c89fe and is not one of this build's seven composed sibling resources; unchanged source is deferred.
  status: done 2026-12-15
  resolution: Added `src/Hexalith.Platform.Secrets.Custody/CustodyDaprEndpoint.cs` to resolve the Dapr HTTP endpoint once via `Dapr.DaprDefaults.GetDefaultHttpEndpoint(configuration)`, strictly validate it as a loopback HTTP URI ending in `/` (refusing non-loopback hosts, non-HTTP schemes, userinfo, non-root paths, query/fragment, invalid ports, and malformed URIs with `InvalidOperationException`), and updated `src/Hexalith.Platform.Secrets.Custody/Program.cs` so both `AuthenticatedSecretsInvoker`'s `HttpClient` (preserving `AllowAutoRedirect = false` and 30s timeout) and `DaprClientBuilder().UseHttpEndpoint(...)` share that identical endpoint; added 66 test cases in `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyDaprEndpointTests.cs` (`158/158` passed, `0` warnings with `-p:TreatWarningsAsErrors=true`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-9 (medium) — CustodyBinding.ReadyAsync creates a new uncancellable Task.Run for its synchronous profile port per public ready request.
  evidence: CustodyBinding.ReadyAsync creates a new uncancellable Task.Run for its synchronous profile port per public ready request. WaitAsync bounds callers but there is no finite admission bound for lingering actual work; the normal HTTP timeout does not bound concurrent requests. This separate695b08853e726a1e8d95c51a0a59b7b4c25c89fe operational custody binding predates and is unchanged by the current build.
  status: done 2026-12-15
  resolution: Added a finite non-queuing `SemaphoreSlim` admission bound (`DefaultMaxConcurrentReadyProbes = 4`, configurable via validated `>= 1` optional constructor/`Compose` parameter) to `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` in `ReadyAsync`: saturated callers fail fast via `Wait(0)` returning `false` (`503`) without invoking `GetCurrentProfileAsync`, while admitted slots remain held until the underlying `GetCurrentProfileAsync`/`ResolveAsync` task actually finishes (even after caller timeout or cancellation), releasing exactly once with late-fault observation and synchronous release on pre-task throws or already-completed faults; added 15 deterministic regression cases in `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyTests.cs` (`173/173` passed in Debug and Release, `0` warnings with `-p:TreatWarningsAsErrors=true`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: R23B-10 (high) — DaprSelfHostedMtls exports Sentry issuer.crt/issuer.key in each sidecar environment.
  evidence: DaprSelfHostedMtls exports Sentry issuer.crt/issuer.key in each sidecar environment. Possession of that intermediate-CA private key undermines isolation against a compromised sidecar. This follows documented self-hosted Dapr bootstrap, so a hardened replacement must assess its host trust boundary and supported independent workload enrollment. The wiring was separately introduced by story2.3 commitf187f346bb2a1136f4be7221af82136f779c2928, absent from source22 ownership and unchanged by this build; defer to that source owner. Primary source for the self-hosted bootstrap and intermediate issuer: https://docs.dapr.io/operations/security/mtls/ .
  triage: skipped 2026-12-14 (blocked). Local-run-only self-hosted Dapr Sentry mTLS bootstrap (`DaprSelfHostedMtls.cs`; production K8s template already injects `DAPR_TRUST_ANCHORS` only); removing `DAPR_CERT_CHAIN`/`DAPR_CERT_KEY` requires a design decision on the local trust boundary and live verification against pinned Dapr 1.18 standalone `daprd` workload enrollment.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: Reconcile the four pre-existing CustodyRegistrationPublicationTests save/index-count failures without weakening original-publication or capacity assertions.
  evidence: Current Runtime run843/847 and authenticated-before7-case reproduction both fail the identical4 named tests. None of these test or publication source files changed in source23. Exact names/assertions and retained source/binary/reference evidence are in /tmp/story54-round23-m5osbjqz/verification-summary-final.json and baseline-runtime-before/result.xml; diagnose accepted intended publication semantics before changing tests or production code.
  status: superseded (2026-12-15)
  resolution: Already fixed by commits `39c3337d` and `c4515587` (`CustodyRegistrationPublicationTests` asserts `fixture.MutationSaves`); verified `7/7` passing in `Hexalith.Platform.Secrets.Runtime.Tests`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-shared-target-completion.md`
  summary: Diagnose the pre-existing isolated provisioning cleanup test failure while preserving uncertain-issuance reconciliation and original credentials.
  evidence: Broad current Python466/467 and authenticated-before replay both fail test_review_provisioning.ReviewProvisioningTests.test_failed_secret_creation_revokes_only_new_token_and_policy with the same final native-call mismatch. Provisioning source/tests are unchanged by source23. Retained exact failure is /tmp/story54-round23-m5osbjqz/preexisting-provisioning-before.log; do not relabel the aggregate green or weaken safe cleanup.
  status: superseded (2026-12-15)
  resolution: Already fixed by commits `bfdead96` and `4a482885` in `eng/ext-secrets-1/test_review_provisioning.py`; verified `15/15` passing (`571/571` across `eng/ext-secrets-1/test_*.py`).

## Deferred from: code review of spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs (2026-10-28)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-5-apply-outcome-retention-and-cleanup-rules-to-local-runs.md`
  summary: Live lifecycle proof (`PlatformLocalRunLifecycleTests.cs:113`) does not assert failure retention, cleanup status or referenced reports after explicit `down`; read the written result first to learn the expected post-down values (medium, unverified).
  triage: skipped 2026-12-15 (blocked). Requires `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1` live Docker+Dapr proof execution to inspect and verify post-`down` report fields.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-6-attach-a-run-to-a-compatible-environment.md`
  summary: Artifact-identity compatibility for attach is refused as unverifiable until owners record expected/loaded identities.
  evidence: Owner run state records no artifact identities (Epic 3 populates reserved fields); any --artifact-identity in an attach request is refused.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` / Epic 3 owner artifact-identity recording.

## Deferred from: code review of spec-2-6-attach-a-run-to-a-compatible-environment (2026-10-29)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-6-attach-a-run-to-a-compatible-environment.md`
  summary: Explicit `down`/cleanup while holds are live leaves them `live`; `EndReason: cleanup` is never written (medium, unverified).
  status: resolved by Story 2.7 (2026-10-30).
  evidence: Exact down records `developer-stop` withdrawals under `attachments.lock` after recording cleanup in-progress and before stopping resources. Unrecordable withdrawal returns retryable `HXR037` without teardown; passive listing projects expired holds as withdrawn.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-6-attach-a-run-to-a-compatible-environment.md`
  summary: Attach racing the start of cleanup; cleanup start never takes `attachments.lock` (medium, unverified).
  status: resolved by Story 2.7 (2026-10-30).
  evidence: Owner cancellation/cleanup state is recorded before taking `attachments.lock` to withdraw holds. Admission rechecks the latest owner state under that same lock, so an admission racing cleanup is withdrawn or refused.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-6-attach-a-run-to-a-compatible-environment.md`
  summary: Corrupt `attachments.json` makes `TestResultWriter` throw `InvalidDataException` via `ReadContractBinding` (medium, unverified).
  evidence: Confirm the caller catches it and the first terminal result is still retained.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`TestResultWriter.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md`
  summary: Make data-service TLS NetworkPolicies per-service (pod labels and own tlsPort) and allow data-namespace peer traffic for replication.
  evidence: Current rules select all pods and union ports; per-service labels and topology are unknown inputs. Unverified for replication (medium if true).
  triage: skipped 2026-12-15 (blocked). Depends on unresolved per-service pod labels and replication topology from Stories 4.15–4.16 (`eng/staging-foundation/MISSING-INPUTS.md`).
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md`
  summary: Add an admission policy (VAP/Kyverno) restricting staging PVCs to the staging StorageClass; quota only denies the production class.
  evidence: ResourceQuota cannot allow-list; an unencrypted other class remains claimable. Admission mechanism is not chosen.
  triage: skipped 2026-12-15 (blocked). Admission mechanism (VAP vs Kyverno) is undecided; VAP claims are withdrawn in `eng/staging-foundation/README.md:8`.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md`
  summary: Verify the Timesheets boundary policy and workload egress (Gateway, Dapr, OpenBao) under default-deny with a real policy evaluation.
  evidence: Compatibility test only greps template text; workload allowances belong to 4.15, 4.16 and 4.18.
  triage: skipped 2026-12-15 (blocked). Depends on Stories 4.15/4.16/4.18 workload definitions and live CNI policy evaluation.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-complete-coupled-secrets-host-delivery.md`
  summary: Bind separately approved recovery invocation to exact tested executor and helper hashes before any future application.
  evidence: B6; the pre-existing sealed metadata-correction commands invoke a mutable sibling-worktree executor, while this offline reconciliation hashes sealed tested-source copies. The executor records its own source hash at process start without comparing it to that sealed copy. Preserve historical command bytes; review and pin any future separately scoped invocation. No executor was adopted or invoked by this reconciliation.
  triage: skipped 2026-12-15 (blocked). Governance gate for future separately approved recovery invocation; no executor invoked.

## Deferred from: implementation of spec-2-7-withdraw-attached-runs-and-keep-failure-retention (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md`
  summary: Stop attached-run owned work and end its environment access at expiry in Story 2.9.
  target_story: 2.9
  evidence: Approved 2026-10-30 decision limits Story 2.7 withdrawal to durable outcome recording. The runner currently owns no attached-run processes/tasks, so it does not terminate them. Environment teardown on cancellation or explicit down ends access; expiry records `withdrawn` without stopping independently owned attached work. Fixture migration must establish work/access ownership and preserve stopping failures without extending the hold.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` / Story 2.11 supervised attached execution.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md`
  summary: Harden pre-existing attachment timestamp consistency checks for externally edited metadata.
  evidence: Review B07: the baseline IsConsistent validator accepted terminal end times at/after expiry and expired end times differing from ExpiresAtUtc. Current EndAsync and ObservedAt writers enforce the correct exclusive boundary; stricter validation of forged/foreign records must preserve valid legacy records and immutable v1 reader semantics.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`IsConsistent` attachment timestamp validation).

- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Implement supervised attached test execution and expiry enforcement in follow-up attached-test-execution-and-expiry-enforcement.
  target_story: 2.11 (user decision 2026-11-10; Story 2.10 qualification is blocked on it)
  evidence: User chose split on 2026-10-30. This reassigns the still-open work/access termination obligation previously targeted at Story 2.9 by Story 2.7; it does not resolve or waive it. Fixture migration can ship independently, while Builds currently rejects attached declared-suite execution. The follow-up must establish owned child work and per-attachment access, stop both at original hold expiry or withdrawal, preserve first outcomes and immutable expiry across retries, publish attached result/termination observations, and report stopping failures without extending holds or granting qualification to withdrawn runs.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` follow-up story.

## Deferred from: implementation of spec-5-1-decide-the-staging-evidence-policies (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Complete the proposed service-surface eligibility matrix before Story 3.3 implementation approval.
  target_story: 3.3
  evidence: Blind review B7 verified that the independent evidence/3-3/investigation.md proposal names ui, agent and service but defines eligibility only for UI and agents. A service-gate implementer could diverge. This routing proposal is outside Story 5.1 and was not changed by it.
  triage: skipped 2026-12-15 (blocked). Planning/governance decision required before Story 3.3 implementation approval.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Include the canonical Builds vulnerability policy and exact owner revision when recording or delivering Story 5.2 adoption.
  target_story: 5.2
  status: resolved by Story 5.2 (2026-10-30).
  evidence: Blind review B8 verified that docs/contracts/image-and-dependency-vulnerability-policy-v1.md links the on-disk Builds docs/vulnerability-policy-v1.md, which is untracked and absent from the recorded Builds commit. A parent-only patch does not reproduce that independent owner record; Story 5.2 owns its delivery, not the staging-evidence policy.
  resolution_evidence: Recorded Builds commit bdd369c9544af78b1b975c0230f75a753fa4433b contains docs/vulnerability-policy-v1.md. Its bytes match canonical commit 64949791383203c358a685d3b132b1fceed67742 and SHA-256 553102bcddc3a1198fa8e81091821d13e6e99d62fd43efb710782b6b4b9d5a7b retained by the Platform adoption record at docs/contracts/image-and-dependency-vulnerability-policy-v1.md.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Correct the independent protection delivery note's loop-6 coordinates and historical status labels.
  evidence: Blind review B10 verified that docs/implementation/ext-protection-1-erc-component-delivery-2026-10-29.md points to loop-6 isolated worktrees below without providing coordinates and retains adjacent superseded Current status labels. This is a pre-existing independent handoff, outside Story 5.1.
  triage: skipped 2026-12-15 (blocked). Historical delivery note (`docs/implementation/ext-protection-1-erc-component-delivery-2026-10-29.md`) superseded by loop-7/review-8 escalation; requires owner disposition.

## Deferred from: code review of spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: `CandidatePolicyValidator.ValidateArtifacts` does not check non-candidate expected artifacts against Builds catalog pins (AD-4 "other modules remain pinned to the Builds catalog").
  evidence: references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/CandidatePolicy/CandidatePolicyValidator.cs:237 checks candidate-module items for Release, revision and repository, and checks expected/loaded set equality, but never checks dependency items against the catalog. Story 3.9 owns the loaded-artifact producers; the unconditional `tool-qualification-authentication-unavailable` refusal prevents acceptance meanwhile.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CandidatePolicyValidator.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: A candidate artifact loaded by only one consumer kind (for example only tests, never the composed host) still passes artifact validation (medium, unverified).
  evidence: v1 expected items carry no consumer binding, and `SameArtifact` ignores `consumerKind`. To settle it, Story 3.9 must define which consumers must load which candidate-module artifacts.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CandidatePolicyValidator.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: Candidate CI trust root. The approved workflow must supply `HEXALITH_CANDIDATE_GATE_CONFIG` and the read-only token to selection and validation independently of consumer scripts (high).
  evidence: Decision 2026-10-30 adopts Builds-owned per-repository enrollment read at the approved workflow's own `job.workflow_sha`. It is deferred to live issuer enrollment because the candidate CI wiring was removed from `domain-ci.yml` (it broke `@main` callers). The new opt-in consumer workflow must also replace the hard-coded `/domain-ci.yml@` consumer proof reference in `CandidateGateClient.AuthenticateAsync`.
  triage: skipped 2026-12-14 (blocked). Requires live GitHub Actions issuer enrollment and changes in external `Hexalith.Builds` (`domain-ci.yml` and `CandidateGateClient.AuthenticateAsync`).
- source_spec: `_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md`
  summary: The stalled-provisioning cleanup exit classifies a recorded bookkeeping failure (HXT008) as `TopologyOrLifecycle`, while its `IncompleteDown` sibling exit classifies the same failure as `EvidenceSchemaOrPolicy` (low).
  evidence: In `CompositionEngine.DownOwnedCoreAsync`, the provisioning-lock timeout exit (internal 5 s bound, outer bound still live) returns HXR023 with exit `TopologyOrLifecycle`, but the cancelled-bound exit derives `recordingFailed` from bookkeeping and exits `EvidenceSchemaOrPolicy`. This is pre-existing: Builds `184a79a` had the same split, and Story 2.7 only made HXT008 visible on the stalled exit.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine.cs`).

## Deferred from: code review of spec-5-1-decide-the-staging-evidence-policies (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Reconcile staging's own promotion-stop semantics with "a staging failure blocks only that candidate" (medium).
  evidence: The architecture's Promotion stop row sets each environment's stop on every non-working terminal outcome and every recovery entry, so read literally one failed candidate or any reset blocks all later staging work; the Staging gate row and policy L189-191 say a staging failure blocks only its candidate and resets affect only staging's stop. The policy restates the frozen Story 5.1 wording; define what staging's stop blocks, who clears it and whether a verified reset clears it in the architecture or Stories 5.6/5.10.
  triage: skipped 2026-12-15 (blocked). Epic 5 planning/policy reconciliation decision required.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Define Administrator reservation of an earlier staging candidate (medium).
  target_story: 5.10
  evidence: Policy L156-157 and the architecture's Staging reset row let an Administrator record reserve an earlier candidate when a later attempt starts, but neither states whether the reserved candidate's incompatible writes are still reset before the later attempt, how long the reservation lasts, or whether its existing evidence stays admissible.
  triage: skipped 2026-12-15 (blocked). Epic 5 planning/policy definition required.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Reconcile Story 5.7's "fresh-install proof serves only a first installation" with the architecture's empty/degraded fresh-install requirement (medium).
  evidence: The architecture's Empty or degraded production row says staging proves a fresh install plus the candidate for that approved path, with precondition 9 still applying to retained data; policy L205/L212 follow it. epics.md Story 5.7 says the proof serves only a first installation with no retained data, and no consumer story qualifies the degraded-branch rehearsal. Needs an epics.md correction (correct-course), not a policy change.
  triage: skipped 2026-12-15 (blocked). Epic 5 planning/policy reconciliation decision required.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Reference `hexalith.platform.staging-evidence-policy.v1` from epics.md Stories 5.3 and 5.6 so the epic-context pointer survives regeneration (low).
  evidence: epic-5-context.md is compiled from planning artifacts; its hand-added policy paragraph will be lost on regeneration because epics.md cites only "the policy from Story 5.1".
  triage: skipped 2026-12-15 (blocked). Planning artifact / Epic 5 context housekeeping (legacy `epics.md` archived under v6-to-v7 migration).
- source_spec: `_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md`
  summary: Module.Tests live-process tests share the fixed run id `CompositionTestFiles.RunId`, and run-process discovery is machine-wide. Any teardown for that id, from another test class or another checkout's test run, can stop a different test's live AppHost (medium).
  evidence: `CompositionRunResourceScanner` enumerates `/proc/*/environ` for the run-id variable. `AttachAdmissionTests.CancellationPublicationRefusalPreservesLiveAppHostAsync` failed in both Story 2.7 fourth-pass seven-class runs at the same position, but passed in 3 isolated reruns, with its class alone (121/121) and in three bisect combinations (Builds `evidence/2-7/fourth-pass-*.xml`). The fix is to give live-process fixtures unique run ids, or to scope discovery to the test's own process tree.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`Hexalith.Builds.Module.Tests`).

## Deferred from: resumed build review of spec-5-1-decide-the-staging-evidence-policies (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Qualify the trusted latest-accepted declaration/mapping predecessor source and advancement authority in Story 5.3 (medium if divergent, unverified).
  evidence: Resumed review R1 questioned whether enrollment, staging success or production adoption advances the latest accepted predecessor. The policy requires an authoritative accepted predecessor plus a separate production-baseline comparison, but the future validator selection path is not implemented here. Inspect its trusted source, acceptance event and authority and qualify that callers cannot choose another predecessor before accepting removal/remap evidence.
  triage: skipped 2026-12-15 (blocked). Story 5.3 planning/policy qualification decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Give the two pre-existing Story 2.7 ledger entries their own Story 2.7 headings (low).
  evidence: Resumed review R7 verified that the stalled-provisioning cleanup exit-classification entry sits below the Story 3.1 review heading and the fixed-run-id live-process-test entry sits below the Story 5.1 review heading. Both source_spec fields correctly identify Story 2.7; neither entry was introduced or moved by this resumed Story 5.1 implementation. Preserve their evidence while correcting ownership grouping in the owning ledger-maintenance work.
  triage: skipped 2026-12-15 (blocked). Ledger heading cosmetic housekeeping only; skipped in favor of substantive defects.

## Deferred from: code review of spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract (2026-10-30, follow-up)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: The opt-in consumer workflow must also run `candidate_workspace.py`. This extends the candidate CI trust-root item (low).
  evidence: The `domain-ci.yml` revert removed the only step that called `Github/governed-provenance/candidate_workspace.py`, and `governed_provenance.py:427` maps the helper only when `domain-ci.yml` mentions it. The clean-checkout check still needs the workflow-owned output exclusion (B11) once the consumer workflow exists.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` / consumer workflow rollout.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: "One candidate invocation per job attempt" is enforced only within one local state directory (medium).
  evidence: The producing RunId comes from the signed payload, and `CompositionEngine.InitializeStateAsync` reserves it through the local state and diagnostics directories only. Matrix legs share `GITHUB_JOB`, so they pass the `jobId`/`ConsumerJobName` checks. A second state directory on the same runner is not checked either. The opt-in consumer workflow must guarantee a single invocation or bind the numeric GitHub job.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`CompositionEngine` / candidate runner state).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: A setup timeout after candidate issuance may discard the issued RunId (medium, unverified).
  evidence: `CompositionEngine.ReportSetupTimeoutAsync` always passes a null run ID, and `ModuleCommandExecutionService` (around line 1260) sets `ownedRunId = expired.RunId`. To settle it, check whether `startupToken` can be cancelled while a session exists and `session.Plan.ExecutionTiming` is null (for example, batch entry two after the per-entry reset). If it can, the issued owner never gets a terminal result.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`ModuleCommandExecutionService`).

## Deferred from: code review of spec-5-1-decide-the-staging-evidence-policies (2026-10-30, fourth pass)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Define how staging unblocks when no usable pre-write recovery point exists, including the no-baseline reset (medium, partly unverified).
  target_story: 5.10
  evidence: Policy L176-185 require a reset for no-baseline or unproven-readability writes from the earliest pre-write point, and L230-231 keep later candidates blocked on missing points or failed restores, with no escape path. Without a production baseline that point is an empty pre-install state, which may not meet the architecture's usable-recovery-point definition (compatible release and configuration identity). Settle in Stories 5.7/5.10 whether an empty-state point is usable or a fresh-install rehearsal serves as the no-baseline reset, and which Administrator-authorized path re-establishes staging.
  triage: skipped 2026-12-15 (blocked). Epic 5 staging policy decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Bind retained-data branch proof (named-recovery qualification) to the qualifying E2E attempt and its age (medium if true, unverified).
  target_story: 5.9
  evidence: Policy L62-79 age only E2E attempts, and L132-134 make named-recovery qualification separate recovery evidence with no stated age or binding to the latest E2E attempt. The architecture's precondition 9 and Release modes row refuse stale compatibility evidence. Settle in Stories 5.9/5.11 whether the named-recovery rehearsal must come from, or bind to, the qualifying attempt's recovery point and 24-hour age.
  triage: skipped 2026-12-15 (blocked). Epic 5 staging policy decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Define when a staging candidate counts as adopted while its production attempt is running (medium).
  target_story: 5.10
  evidence: The architecture's Staging reset row, restated at policy L187-190, makes an earlier candidate non-adoptable once a later candidate's staging attempt starts. If that happens while the earlier candidate's production attempt runs, the policy would close its decision as superseded and could reset its staging writes behind production's new baseline. Stories 5.10/5.11 must define whether admission or an in-flight production attempt counts as adoption.
  triage: skipped 2026-12-15 (blocked). Epic 5 staging policy decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Align epics.md Stories 5.4, 5.10 and 5.11 acceptance criteria with the staging evidence policy v1 (medium).
  evidence: epics.md Story 5.10 restores "the recovery point cut at the start of the unadopted candidate's attempt" and keeps only points a pending staging reset references. The policy restores the earliest pre-write point since the last verified reset, retains it while a reset may still be required, and adds same-candidate rerun resets. Story 5.11 lacks refusal of superseded decisions. Implementers working only from epics.md would build the narrower behavior. This extends the existing epics.md policy-reference deferral; needs correct-course.
  triage: skipped 2026-12-15 (blocked). Epic 5 planning/ticket alignment decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Cover a reserved candidate's rerun after a later candidate has started in the Administrator reservation definition (medium).
  target_story: 5.10
  evidence: Extends the existing "Define Administrator reservation of an earlier staging candidate" entry. If reserved candidate A reruns after candidate B's staging attempt has started, policy L187-190 does not say whether A's rerun start supersedes B, or how a reservation expires or is revoked.
  triage: skipped 2026-12-15 (blocked). Epic 5 staging policy decision required.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-7-withdraw-attached-runs-and-keep-failure-retention.md`
  summary: Release or cancel OwnerRun's native barrier during failure-path fixture disposal.
  evidence: Existing blockNative scenarios and the added ordering tests can fail before native-release; DisposeAsync ends the attachment and waits 20 seconds while the native child remains blocked until its execution timeout. This fixture behavior predates the fifth-pass change.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/AttachAdmissionTests.cs`).

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Apply the Story 5.1 immutability fix to the candidate and attachment policy v1 (low).
  target_story: 2.1
  evidence: docs/contracts/candidate-and-attachment-policy-v1.md calls itself immutable, but `8b7a1fea` reached origin/main and `642b5bdb` then rewrote it under the same identifier (+77/−50) with no pinned revision. Story 5.1 adopted wording (decision 2026-10-30) stating when the text becomes fixed and requiring adopters to bind the exact Platform revision; apply the same wording in the owning story.
  triage: skipped 2026-12-15 (blocked). Policy contract amendment to `docs/contracts/candidate-and-attachment-policy-v1.md` requires owner approval.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Qualify the evidence-freshness evaluation boundary for stable McpCli publication in Story 5.11.
  evidence: Unverified, medium if true (fourth-pass corrections build review F4). The policy requires all applicable staging validation before stable publication, but its freshness timestamp is the production attempt's precondition 4 admission. Story 5.11 forbids stable publication on stale evidence; no local publication/evaluator workflow exists to show whether that path can accept stale evidence. Establish the publication evaluation boundary and qualify refusal at the exclusive expiry without relying on a later production admission or an earlier reserved pass.
  triage: skipped 2026-12-15 (blocked). Story 5.11 planning/policy qualification decision required.

## Deferred from: code review of spec-5-2-decide-the-image-and-dependency-vulnerability-policy (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-2-decide-the-image-and-dependency-vulnerability-policy.md`
  summary: Carry vulnerability-evidence and exception-lifecycle consumption into Story 5.11's planning ACs and the Epic 5 context (low).
  target_story: 5.11
  evidence: The Platform adoption record and canonical Builds policy v1 assign promotion acceptance of scan evidence and current exception state to Story 5.11. epics.md Story 5.11 (L2879-2905) names only staging evidence, and epic-5-context.md L29 says only that findings block promotion, so 5.11's evaluator could omit vulnerability evidence.
  triage: skipped 2026-12-15 (blocked). Story 5.11 planning artifact / Epic 5 context decision required.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-2-decide-the-image-and-dependency-vulnerability-policy.md`
  summary: Decide vulnerability coverage for images that run in production but are not in the release inventory, such as injected sidecars and shared infrastructure (unverified, medium if true).
  target_story: 5.5
  evidence: Policy v1 scans "every included" release image and reconciles against the release inventory. Settle by confirming whether production pods for a release run images outside the release record (e.g. Dapr sidecar injection from the cluster installation) and whether Epic 6's shared-infrastructure procedure scans them.
  triage: skipped 2026-12-15 (blocked). Security/release policy decision required.


## Deferred from: EXT-PROTECTION-1 review 11 (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Unissued replacement evidence may not match the outcome the guard stores.
  evidence: Unverified, high if true. Settle by reading `UnissuedReplacementProof` against the `UnissuedReplacementBlocked` reducer branch and one successful unissued commit.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Security/GovernanceScopeGuardReducer.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: The unissued authority branch may accept a refusal that is not Blocked or Stale.
  evidence: Unverified, high if true. Settle by reading the unissued return in `VerifyBlockedReplacementAsync` for refusal status and `VerifyCurrentBlockedReplacementAsync`.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Security/PublishedTrustDeletionConsumptionAuthority.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Registry restore may persist a snapshot and then return null.
  evidence: Unverified, high if true. Settle by reading `InteractionOccurrenceRegistryActor.ReadAsync` after `PersistTargetAsync` when post-write validation fails.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Security/InteractionOccurrenceRegistryActor.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Published-trust original reads may ignore the returned scope id.
  evidence: Unverified, medium if true. Settle by reading `ReadAdmittedOriginalAsync` and `ReadCurrentOriginalAsync` for a `ScopeId` comparison.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.EventStore` (`PublishedTrustDeletionConsumptionAuthority.cs:367-377`); Platform's `ErasureRootTransitionAuthority.cs` already verifies `ScopeId`.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: The evidence journal may accept a permitted proof for another tenant.
  evidence: Unverified, high if true. Settle by reading `DaprErasureRootEvidenceJournal.VerifyTransitionAsync` for `proof.TenantId`.
  status: done 2026-12-14
  resolution: `DaprErasureRootEvidenceJournal.VerifyTransitionAsync` now extracts the expected tenant from `transition.TargetBytes` bound to `transition.ScopeId` (failing closed on malformed/unbound transitions) and enforces ordinal equality with `proof.TenantId`; verified by 17 new tests in `tests/Hexalith.Platform.Protection.Tests/DaprErasureRootEvidenceJournalTests.cs` and the full Release `Protection.Tests` suite (`579` passed, `0` failed, `8` pre-existing disposable-harness skips); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Erased source reads may skip the identity checks used by resolve.
  evidence: Unverified, high if true. Settle by comparing `ResolveAsync` with `ResolveErasedStoredAsync` and `ReadErasedSnapshotSkeletonAsync`.
  status: done 2026-12-14
  resolution: Aligned erased source read validation across `DaprErasureRootOccurrenceSource`, `ErasureRootOccurrenceBindings`, `ErasureRootAuthorityOperationHandler`, and `ErasureRootNativeOccurrenceSource` to enforce `ValidEnrollment`, `owner.TenantId`, `keyReference`, permanent-loss tenant/store binding, and strict snapshot skeleton target/schema checks; verified by 67 new tests in `tests/Hexalith.Platform.Protection.Tests/DaprErasureRootOccurrenceSourceTests.cs` (`116/116` targeted tests passed, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Overlapping unwraps may share one write holder id and leave the loser held.
  evidence: Unverified, high if true. Settle by reading `ErasureRootOccurrenceKeyProvider.ResolveRootAsync` when `TryAdd` fails.
  status: done 2026-12-14
  resolution: `ErasureRootOccurrenceKeyProvider.ResolveRootAsync` now reserves an in-flight holder slot and checks live `_holders` before `custody.UnwrapAsync`, retires (or queues in `_untrackedDisposedHolders` for retry by `CompleteDisposedUsesAsync`) any unwrapped holder whose `_holders.TryAdd` collides or fails, and makes `CompleteDisposedUsesAsync` race-safe; verified by 8 new tests in `tests/Hexalith.Platform.Protection.Tests/ErasureRootOccurrenceKeyProviderTests.cs` (`118/118` targeted tests passed, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Null qualification bindings may throw instead of refusing a lifecycle or manifest check.
  evidence: Unverified, medium if true. Settle by reading the three `QualificationBindings` branches in `ErasureRootAuthorityOperationHandler`.
  status: superseded (2026-12-15)
  resolution: Already fixed in `src/Hexalith.Platform.Protection/ErasureRootAuthorityOperationHandler.cs`: all `QualificationBindings` accesses use null-safe pattern matching (`is { }` / `is not { }`) and fail closed.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Head-config resume may post over an unreadable existing config.
  evidence: Unverified, medium if true. Settle by reading the bootstrap head-config branch when the existing response has no data.
  status: superseded (2026-12-15)
  resolution: Already fixed in `deploy/erasure-root/bootstrap.py` (`ensure_config` refuses pre-existing mount configs with missing/null `data` before any POST), covered by `PreexistingHeadConfigReadbackTests` in `eng/ext-protection-1/test_bootstrap.py`.
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: An unissued proof with a nonzero issued revision may be accepted.
  evidence: Unverified, high if true. Settle by reading the unissued branch for `CommittedIssuedGuardRevision`.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.EventStore` repository (`references/Hexalith.EventStore/src/Hexalith.EventStore.Server/Security/PublishedTrustDeletionConsumptionAuthority.cs` and `GovernanceScopeGuardReducer.cs`).
- source_spec: `_bmad-output/implementation-artifacts/spec-ext-protection-1-production-engine.md`
  summary: Two OpenBao stores on one async flow may adopt each other's CA pin.
  evidence: Unverified, high if true. Settle by reading `ValidatePinnedCa` for an `AsyncLocal` handoff.
  status: done 2026-12-14
  resolution: Removed `PendingPinnedCertificate` (`AsyncLocal`) from `OpenBaoErasureRootStore` and replaced it with a direct `(HttpClient Client, X509Certificate2 PinnedCa)` tuple factory (`CreateProductionTransport`) chained into a private constructor with leak-free cleanup on failure; verified by 20 new tests in `tests/Hexalith.Platform.Protection.Tests/OpenBaoErasureRootStoreCaPinIsolationTests.cs` (`20/20`), `OpenBaoErasureRootStoreTests` (`26/26`), and the full Release `Protection.Tests` suite (`674` non-skipped tests passed, `8` pre-existing harness skips, 0 warnings); see `_bmad-output/initiative-platform/plan-dw-batch-7-high-priority.md`.

## Deferred from: code review of spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract (2026-10-30, follow-up resolution)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-1-apply-the-candidate-selection-policy-to-the-runner-contract.md`
  summary: The required full Builds Module.Tests Debug build fails with seven EventStoreHost API errors (medium). Story 3.1 is accepted on focused verification, by owner decision.
  evidence: Builds `b8d1952` ("materialize source-mapped platform catalogs for module hosts") added `UseRouting`/`UseEventStoreHttpHostSecurity`, `RequireEventStoreChannel` and `EventStoreActorCallbackEndpointMetadata` calls to `src/hosts/Hexalith.Builds.Module.EventStoreHost/Program.cs`. The pinned `HexalithEventStoreVersion` 3.128.4, unchanged on `origin/main`, does not provide them. Resolve this in the host/pin work: consume an EventStore release that ships those APIs, or adjust the host. Stories 2.7 and 3.1 both verified with `-p:BuildProjectReferences=false` in the meantime.
  triage: skipped 2026-12-15 (blocked). Owned by external `Hexalith.Builds` (`Hexalith.Builds.Module.EventStoreHost/Program.cs`).

## Deferred from: fifth-pass corrections build review of spec-5-1-decide-the-staging-evidence-policies (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Settle whether a later candidate's environment-layer attempt removes objects declared only by an additive unadopted candidate that needed no reset (medium if true, unverified).
  evidence: Build review EC4. The architecture's Staging reset row and policy decision 5 skip resets for proven baseline-readable additive writes, and only a reset candidate's declared-only environment-layer objects are removed by the later candidate's environment-layer attempt. If an additive candidate's declared-only objects remain, a later candidate could pass staging while relying on objects production lacks. Settle in Story 5.10, or in the architecture, by confirming whether environment-layer application prunes objects the applied release does not declare.
  triage: skipped 2026-12-15 (blocked). Staging promotion/environment-layer policy decision required.

## Deferred from: code review 5 of spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition (2026-10-30)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Bound the post-kill `communicate()` in the Helm qualifier's command runner (medium if true, unverified).
  evidence: BH-13/EH-10. After a timeout or interruption, `eng/helm-qualification/qualify.py` `run()` calls `os.killpg(...)` and then `process.communicate()` with no timeout. A descendant that left the command's process group while still holding stdout/stderr would block the qualifier indefinitely, contradicting "Every wait is bounded". No such descendant has been observed (MSBuild node reuse is disabled; the passing run completed). Settle by timing out a native build under the qualifier and inspecting `ps -o pid,pgid,sid,comm` for out-of-group pipe holders; if found, bound the second `communicate` and close the pipes.
  status: superseded (2026-12-15)
  resolution: Already fixed in `eng/helm-qualification/qualify.py` (`Qualification.run` replaced `process.communicate()` with `selectors.DefaultSelector`, non-blocking `os.read`, `PR_SET_CHILD_SUBREAPER`, `SIGKILL`, and bounded 1s `waitpid` reap loop), covered by `eng/helm-qualification/test_qualify.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Fresh hosted OpenBao bootstrap rejects a just-created KV mount default configuration.
  evidence: B7: ensure_config refuses existing defaults; distinguish a mount created in this invocation. Official API: https://openbao.org/docs/api/secret/kv/kv-v2/ . Concurrent hosted custody work, outside routing catalog activation.
  status: superseded (2026-12-15)
  resolution: Already fixed in `deploy/erasure-root/bootstrap.py` (`ensure_mount` returns `head_mount_created`; `ensure_config` accepts OpenBao KV-v2 native defaults when `newly_created=True`), covered by `eng/ext-protection-1/test_bootstrap.py`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Hosted custody policy cannot complete a native trim beyond epoch 64.
  evidence: B8: render_policy enumerates 1..64 while ErasureRootCustody advances successor epochs. Add an owner-supported policy/admission solution before that boundary.
  triage: skipped 2026-12-15 (blocked). OpenBao ACL `allowed_parameters` enumeration (`deploy/erasure-root/bootstrap.py:73-98`, paired with `TrimAsync` and `OpenBaoShippedPolicyRenderer.cs`) requires an owner-approved policy/admission design beyond epoch 64.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Hosted McpCli setup can review a different operator subject from the private seed membership subject.
  evidence: B9: prepare.validate calls seed.validate with namespace/tenant only; the profile and seed subjects are never compared.
  status: done 2026-12-15
  resolution: Updated `eng/mcpcli-operator-setup/seed.py` (`validate`, `verify_review`, and CLI `--operator-subject`) and `eng/mcpcli-operator-setup/prepare.py` (`validate_profile`) to enforce `operatorSubject` alignment across profile, private seed plan, and review packet, refusing mismatches fail-closed with constant refusal code `operator-subject-mismatch` without interpolating untrusted values; added regression tests across `eng/mcpcli-operator-setup/test_prepare.py` (`11/11`), `test_seed.py` (`7/7`), and `test_guard_matrix.py` (`11/11`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Hosted operator packets omit validation of environment secret dependencies.
  evidence: B10: prepare references(docs) excludes environment documents and only handles secretKeyRef, leaving volumes and envFrom references unresolved.
  status: done 2026-12-15
  resolution: Updated `eng/mcpcli-operator-setup/prepare.py` (`validate_secret_references`) to traverse `docs`, `components`, and `environment` documents across `secretKeyRef`, `volumes[].secret`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef`, and `imagePullSecrets[]`, failing closed with constant refusal code `undeclared-secret-reference` (without interpolating secret names/keys) on undeclared secrets, missing required keys, or malformed reference shapes; added regression tests across `eng/mcpcli-operator-setup/test_prepare.py` (`15/15`), `test_seed.py` (`7/7`), and `test_guard_matrix.py` (`12/12`); see `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Hosted operator environment ConfigMaps can expose credential values under generic keys.
  evidence: B11: credential screening checks key names only before copying raw ConfigMaps into environment.yaml.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Hosted operator seed response reads can exceed the promised deadline or memory bound.
  evidence: B12: response.read() is unbounded; the outer deadline is checked only before the blocking response read.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Story 2.9 needs a production native endpoint-credential producer/consumer contract test.
  evidence: V1: concrete PlatformNativeTestPreparation writer is not exercised by tests; reader tests construct independent JSON, so a writer headerName regression reaches HXT008 only at execution. Concurrent credential grant excluded from story 3.3 qualification.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Port the remaining Tenants and McpCli legacy fixtures before publishing the replacement EventStore testing API.
  evidence: Tenants source fixtures still override removed bootstrap members; McpCli retains the generic published-package consumer. The approved breaking API migration and epics.md:1520–1541 target EventStore/Parties, while these legacy consumers need their own descriptor port before an SDK publication/cohort qualification. No successful Tenants/McpCli fixture qualification is claimed.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Enforce and verify owner-restricted Windows runner-workspace and credential-file ACLs before Windows qualification.
  evidence: CompositionWorkspace.CreatePrivateDirectory already creates Windows directories with inherited ACLs and documents privacy only where supported; it is unchanged by this story. The new private channel relies on that existing owner workspace policy. A broadly readable Windows override can expose runner secrets, so owner ACL enforcement/validation remains required before Windows qualification; this run qualifies Linux source only.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Move the private Platform host Swagger surface ahead of the HTTP unmatched-endpoint boundary while preserving its human policy.
  evidence: The private Platform host installs its 404-for-unmatched-endpoints boundary ahead of Swagger middleware, so Swagger cannot run. This is real, but belongs to preserved independent host/security changes (host commit6346018797bb0b2ecff470cd7aa701923510297a), not this fixture migration; its native flow uses the Builds-owned seed. Reorder middleware and verify human Swagger access in that owner work.

## Deferred from: code review of spec-5-1-decide-the-staging-evidence-policies (2026-10-31, sixth pass)

- source_spec: `_bmad-output/implementation-artifacts/spec-5-1-decide-the-staging-evidence-policies.md`
  summary: Define the "trusted gate" and the signing writer of promotion-decision records (medium).
  target_story: 5.6
  evidence: Sixth-pass Blind BH10. Policy L137, L146, L153 and L251 make the trusted gate open pending decisions, issue attempt order and record completed and superseded closures, and L159-160 make admission verify the decision's authoritative state. The ownership paragraph (L10-13) names only Builds tools and Platform's staging executor and promotion evaluator. The architecture's Records and writers rule accepts a record only when signed by its writer and lists no promotion-decision record. The candidate and attachment policy (Story 2.1) and the vulnerability policy (Story 5.2) use the same undefined term. Settle in Story 5.6, with an architecture correct-course that adds the record and names its writer, before Stories 5.6 and 5.11 implement decision state.

## Deferred from: code review of spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor (2026-10-31)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Compile and run the Parties Platform.IntegrationTests project in CI once the migrated EventStore testing API is published (medium).
  evidence: Fix B1 marks the project `<Build Project="false" />` in both Parties solutions and `scripts/test.ps1` only inventories it, so compile errors and the `MemoriesTenantObservationTests` assertion controls surface only in live native runs. CI workflows may not change under this story.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Add the consumer refusal codes HXT108–HXT110 to the test-environment v1 diagnostic table (low).
  evidence: EventStore `TestEnvironmentDescriptor`/`TestEnvironmentEndpointCredentials` refuse with HXT108 (unready/attached), HXT109 (selection/hosted) and HXT110 (credential/transport/bounds) inside the contract's HXT1xx range; `docs/contracts/test-environment-v1.md:244` lists only HXT101–HXT107, so future contract codes can collide.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Assert the catalog-cohort startup wiring in a Compose-only test (medium).
  evidence: Verification-gap VG9. `PlatformAppModel.cs:373-389` uses `WaitForStart` between catalog participants, skips waits on non-participants and binds parties `Tenants__ReadinessBaseAddress` (`:353`); only a name-level wait assertion exists (`PlatformAppModelReviewTests.cs:549`). Reverting to `WaitFor` would deadlock live startup unnoticed. Story 3.3 cohort wiring.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Cover the `UsePrebuiltProjects` guard and its `--no-build --no-restore` launch args (medium).
  evidence: Verification-gap VG10. `PlatformAppModel.cs:115` refuses non-Development/non-source use and `:256` appends the args; only skipped live lanes set `Platform__UsePrebuiltProjects`. Introduced by story 2.7/3.3 commit 63460187.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Refuse or support `UsePrebuiltProjects` combined with a selected-test or retention `--artifacts-path` (medium if true, unverified).
  evidence: Edge-case ECH2. With both set, owner projects launch `dotnet run --no-build` against an empty run-private artifacts path. Settle by composing a runner plan with `Platform__UsePrebuiltProjects=true` and observing the owner launch. Story 2.7/3.3 code.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Select `O_NOFOLLOW` per architecture in Builds `SelectedNativeTestReport` (medium).
  evidence: `references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Runtime/SelectedNativeTestReport.cs:223` uses `0x800 | 0x20000 | 0x80000` on every non-macOS Unix; on Linux arm/arm64 `0x20000` is `O_LARGEFILE` and `O_NOFOLLOW` is `0x8000`, so selected reports follow final symlinks. Pre-existing since 2026-10-16; the EventStore copy is a story 2.9 patch.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-9-migrate-eventstore-and-parties-fixtures-to-the-environment-descriptor.md`
  summary: Make Platform's native owner preparation available to package-mode compositions so the declared Parties `platform-package` suite can pass (medium).
  evidence: Review decision 2026-10-31 (document + defer). `src/Hexalith.Platform.Composition/PlatformNativeTestPreparation.cs` and its registration (`PlatformAppModel.cs` ~line 165) compile only under `HEXALITH_PLATFORM_SOURCE_CATALOG` (`UseHexalithProjectReferences=true`, source mode only), because they reference the Tenants and Memories contracts as source projects. Package runs therefore publish no Memories `dapr-invocation` binding, native scope or synthetic tenant/membership; `PlatformEnvironmentFixture` refuses HXT110 and the runner requires the suite's functional observations. The Parties README now states the limitation. Settle by referencing the published contracts packages in package mode (or an owner-neutral preparation contract) and running `hexalith-module test --profile platform-package --mode package` once the migrated EventStore testing packages are published.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: R6-BH-5: The independently committed campaign environment topology validates only regular containers in supplied provider/reporter workloads. Init containers can bypass image, filesystem and resource checks
  evidence: The independently committed campaign environment topology validates only regular containers in supplied provider/reporter workloads. Init containers can bypass image, filesystem and resource checks; qualify this environment-owned campaign boundary separately from the application chart.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: R6-BH-7: The concurrent v1 operator preparer and verifier use lexical is_relative_to checks without resolving dot segments or parent symlinks. A fresh apparent external path can resolve inside a repository and receive generated credential files. This independently authored operator custody path is outside Helm export qualification.
  evidence: The concurrent v1 operator preparer and verifier use lexical is_relative_to checks without resolving dot segments or parent symlinks. A fresh apparent external path can resolve inside a repository and receive generated credential files. This independently authored operator custody path is outside Helm export qualification.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: R6-BH-8: The concurrent v1 phase runner checks receipt absence before an ordinary write, with no execution lock in the caller. Two processes can both submit a supposedly single-attempt activation or seed phase
  evidence: The concurrent v1 phase runner checks receipt absence before an ordinary write, with no execution lock in the caller. Two processes can both submit a supposedly single-attempt activation or seed phase; the separate operator runner needs serialization.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: R6-BH-9: The concurrent v1 gateway path waits for Pod Running then polls HTTP, but request propagates connection-refused/timeouts and the attempted receipt prevents retry. A normal listener startup delay can permanently stop that operator phase
  evidence: The concurrent v1 gateway path waits for Pod Running then polls HTTP, but request propagates connection-refused/timeouts and the attempted receipt prevents retry. A normal listener startup delay can permanently stop that operator phase; the read-only observation loop needs bounded transient retry.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: R6-BH-10: The concurrent v1 main calls verify before every phase, and verify rejects an expired review before cleanup can inspect namespace ownership. Cleanup after the 24-hour authority window is therefore unavailable through that runner
  evidence: The concurrent v1 main calls verify before every phase, and verify rejects an expired review before cleanup can inspect namespace ownership. Cleanup after the 24-hour authority window is therefore unavailable through that runner; its separate lifecycle needs an ownership-bound cleanup path.

## Deferred from: code review of spec-3-3-generate-the-run-scoped-routing-catalog (2026-10-31, second pass)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Parties internal identity commands may be refused under the catalog for lack of an acting subject (A9; medium if true, unverified).
  evidence: `PartiesCatalogDeclarations.cs:97,103,110,111` declare `EstablishHumanActorBinding`, `RebindHumanActorBinding`, `RevokeHumanActorBinding` and `RotatePartyKey` with `Command<T>(true)`, although they are internal workload-only. For plain `/workload` submissions, EventStore `CommandsController.cs:266` sets `AuthenticatedSubject` to the bound principal or actor-binding claim, with no workload fallback. `DeclaredIdempotencyIntentAdapter.cs:104` then throws "An authenticated acting subject is required." Settle this by tracing which endpoint `HttpPartiesIdentityClient.SubmitAsync` posts to, and whether it supplies a bound principal.

## Deferred from: code review 6 of spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition (2026-10-31)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Admit finite-campaign and independent-calibration capacity for the current eight-workload reference graph (low; BH-7).
  evidence: `eng/helm-qualification/campaign_capacity.py` `configure_application` requires exactly seven workloads and refuses the current graph with `application-graph-drifted` (regression `test_current_eight_workload_graph_requires_new_campaign_capacity_admission`). The `memories/domain` workload is new, so the `applicationPods` budget and the chart's capacity-profile branch have no allocation for it. The capacity tests now use a derived seven-workload fixture. The campaign owner needs a new capacity admission before any campaign can run against the current application.
  status: open

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: The per-server input scoping deferral (2026-10-22, module-scoped `configurationInputs`) now also covers the internal-only `memories/domain` workload (medium; BH-8).
  evidence: `PlatformHostedPublishing.Describe` (`src/Hexalith.Platform.Composition/PlatformHostedPublishing.cs:23-27`) gives `memories/domain` all Memories inputs, including `Conversation:ProviderApiKey`, `Authentication:JwtBearer:SigningKey` and `Clock:SourceAuthenticationTokens`, although it consumes only `statestore`. This is the same pre-existing declaration shape; the fix remains a declaration-contract change.
  status: open
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-harden-offline-foundation-gates.md`
  summary: Bind the future staging foundation apply plan to the exact guarded-render manifest bytes and authenticated target.
  evidence: The preserved renderer accepts any manifest directory, so a blocked plan can name absent or unrelated files; full exact-byte and target binding belongs to the later authorized live procedure.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-harden-offline-foundation-gates.md`
  summary: Add a positive denied-peer health and resolution control before treating a live CNI probe result as enforcement evidence.
  evidence: The existing probe treats any denied connection failure, including missing DNS or endpoints, as a blocked connection; the current offline evaluator cannot establish runtime policy enforcement.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-harden-offline-foundation-gates.md`
  summary: Bind live CNI result evaluation to the observed client Pod UID and authenticated log collection for a unique attempt.
  evidence: The existing evaluator accepts caller-supplied text, and an attempt ID can be reused after deletion; old logs could be replayed without a live source binding.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-14-harden-offline-foundation-gates.md`
  summary: Qualify the actual pod DNS path and validate the selected DNS namespace and label syntax for the future live probe.
  evidence: Existing probe input checks allow nonempty but invalid Kubernetes selectors, while the current CoreDNS observation does not establish the pod resolver path.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-record-drain-publisher-absence.md`
  summary: Find out who emptied the McpCli 4.18 private root `/tmp/mcpcli-4-18-41307182275/environment-private-20261101T124621Z` and restore or re-record its backups and journals.
  evidence: The 2026-11-01 cleanup receipt says the private backups and journals were preserved, but on 2026-11-02 the folder held only `clients/` (mtime 08:59:58Z). No Codex tool call explains the removal. Unverified medium; checking the other agents' session logs and the 4.18 evidence index would settle it.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-27-record-drain-publisher-absence.md`
  summary: Make McpCli operator-environment approvals, and any other EventStore-publishing workflow, check for an open 4.27 recovery window before deploying.
  evidence: The 4.18 environment was approved and deployed 53 minutes into recovery attempt `20261101t131121z`. Its EventStore Pod then failed the global `dapr.io/app-id=eventstore` drain predicate.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Qualify the package-mode EventStore extension bindings once the EventStore and Builds releases carrying the extension API exist.
  evidence: Unverified medium. Three things are untested: the run-plan snapshot (`catalog-versions.json`) branch of `CompositionDeclarationOptions.CatalogPackageVersion`, whether the generated `PackageVersion Update` matches an item under the composed host's central package management (else NU1010 or another version), and conditioned or repeated catalog items. The 3.2 package tests set no `RunPlan` and never restore the props. A restored package-mode host build with a snapshot-pinned extension would settle all three.
  status: resolved
  resolution: 2026-11-22 review of the 3.2 landing: the EventStore 5.4.0 and Builds 6.6.0 releases carry the API, and `EventStoreExtensionCompositionTests.SnapshotPinnedPackageRestoresAndBuildsWhenTheLiveCentralItemIsAbsentOrDifferentAsync` (hosted extension suite) restores and builds a host-scoped snapshot pin with the live central item absent or different. Conditioned or repeated catalog items stay open as W1.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Add a CI path that compiles and runs `EventStoreExtensionCompositionTests`.
  evidence: Tuple CI builds with `-p:UseHexalithProjectReferences=false`, which compiles out every `HEXALITH_PLATFORM_EXTENSION_SDK` test. `eng/tuple-ci-suites.json` (hash-pinned for legacy equivalence) also selects no `EventStoreExtension` suite. The 3.2 tests ran only in a local source-mode run.
  status: resolved
  resolution: 2026-11-22: `eng/tuple-ci-extension-suites.json` selects the released-SDK `EventStoreExtensionCompositionTests` methods in the hosted tuple `extensions` lane (PR #55 run, 468 required executions).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Decide which gateway a parties selected-test run uses once Parties declares EventStore extensions.
  evidence: Unverified medium. `PlatformServerBindings` replaces the runner-owned Builds seed (`privateRunnerGateway`) with `src/Hexalith.Platform.EventStoreHost` whenever any extension is declared. Nobody declares one today, so whether the selected-test runner should keep its verified seed is settled in the Parties adoption story.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: After an EventStore release carrying story 3.2, enable package-mode extensions.
  evidence: `HEXALITH_PLATFORM_EXTENSION_SDK` is defined only in source mode, so a package-built Composition or host refuses declared extensions (`eventstore-extension-api-unavailable`) until it is also defined for the released `HexalithEventStoreVersion`. The same switch gates the package catalog lookup, so the composition also builds against published Builds tools that predate it. The pinned-tool adoption expectation (11 rows) was updated when Platform pinned the Builds release that carries story 3.2.
  status: resolved
  resolution: 2026-11-22: the Composition, EventStoreHost and test projects define `HEXALITH_PLATFORM_EXTENSION_SDK` for `HexalithEventStoreVersion` 4.2.0 or later, and the signed fixture 2.2.5 loads in the package-mode host (`fixture225-protected-native-reviewed-196f4310.json`).

## Deferred from: code review of spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages (2026-11-08, iteration 1)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Record the composed gateway's extension set in `selected-closure.json` (Story 3.9 candidate artifact identity).
  evidence: `PlatformRoutingCatalogBootstrap.cs:118-126` records the gateway as `artifact = ProjectPath` with `artifactSha256` over the Platform host csproj only. The extension package ids, project paths or versions and the generated `bindings.props` are absent, so two runs with different extension sets record the same gateway identity. Hashing only the csproj is the existing rule for every mapped project.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Test that an extension's generated AD-9 secret equals the owner servers' secret when Memories adopts extensions.
  evidence: `AdmittedAd9ExceptionBindsOnlyItsOwnSharedSecret` seeds `secretValues` by hand with `memories/PlatformTestExtension:Marker` and never runs `PlatformLocalProfile.Bind`. Nothing ties the extension identity (`<module>/<key>`) to the owner-side `id + "/" + key` format.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: When enabling package-mode extensions, also admit the composed host in the package qualification gate.
  evidence: `PlatformPackageCatalogQualification.cs:47` accepts a gateway only when `server.ProjectPath == options.EventStoreSeedProject`. With a declared extension, `ProjectPath` is `src/Hexalith.Platform.EventStoreHost`, so a qualified package cohort would refuse it. This adds to the package-mode qualification and enablement entries above.
  status: resolved
  resolution: 2026-11-22: `PlatformPackageCatalogQualification.cs:72` compares the composed host and its `EventStoreHost.ServerProject` against the declared binding.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Decide which path registers a module's adapters once it declares an EventStore extension that 3.3's Development bootstrap already loads.
  evidence: Medium. `RunScopedRouteCatalogGateway.cs:61-68` registers every `EventStore:RouteCatalog:DevelopmentBootstrap:AdapterAssemblies` adapter as `IIdempotencyIntentAdapter`, and the qualified catalog cohorts list `Hexalith.Parties.EventStoreExtensions` and `Hexalith.Memories.EventStoreExtensions` there. `AddEventStoreExtensions` registers the same adapters again, and the shared registry refuses overlapping adapters at host start (see EventStore's `DuplicateAdaptersAcrossExtensionsFailTheSharedRegistry`). Deferred by the maintainer on 2026-11-08: it fails loudly, nobody declares an extension today, and the owner of registration is decided in the Parties/Memories adoption story.
  status: resolved
  resolution: Superseded by the maintainer's subsequent extension-loader ownership decision and the source fixes in EventStore PR #399 plus the companion Platform branch; package rollout remains separate.

## Deferred from: code review of spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages (2026-11-08, iteration 2)

These entries retain or refine existing follow-ups; they do not claim a working released package-mode extension cohort. Review scope was local Platform 769507aa, EventStore b13271ba1, Builds 27145e52. Builds v4.45.0 is now published and EventStore remote main contains the extension API; Platform's reviewed local tool/tuple selected 4.44.13 at that time. Upstream PR #37 subsequently merged the published Builds 4.45.0 alignment and is integrated into the companion fixes branch.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W1 — Qualify conditions, imports and property evaluation in extension package pin lookup (medium, unverified; BH4).
  evidence: CompositionDeclarationOptions.ReadCatalogPackageVersion reads the first raw XML PackageVersion/property. The current extension pins are unconditional, so no active incorrect selection was demonstrated. A supported package-mode host build with conditioned/repeated/imported pins would settle whether the lookup disagrees with the effective catalog. Refines the earlier package qualification follow-up.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W2 — Qualify generated PackageVersion Update against the host's central package items (medium, unverified; BH5).
  evidence: PlatformEventStoreExtensionBindings.Write updates existing central items without creating absent ones. A snapshot-pinned restore including a package absent from the live host catalog would demonstrate or disprove the proposed NU1010/wrong-version failure. Refines the earlier package qualification follow-up.
  status: resolved
  resolution: 2026-11-22: `EventStoreExtensionCompositionTests.SnapshotPinnedPackageRestoresAndBuildsWhenTheLiveCentralItemIsAbsentOrDifferentAsync` (hosted extension suite) covers the absent and different live central item through an actual restore and build.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W3 — Check the composed host's project-specific snapshot package view (medium, unverified; BH6).
  evidence: Extension lookup reads snapshot.Versions without selecting ProjectVersions. Current extension pins do not override the composed host's view. A valid host-conditioned snapshot followed by restore/resolved-version assertions would settle this additional package qualification boundary.
  status: resolved
  resolution: 2026-11-22: `EventStoreExtensionCompositionTests.SnapshotPinnedPackageRestoresAndBuildsWhenTheLiveCentralItemIsAbsentOrDifferentAsync` (hosted extension suite) pins the version only in the host's `ProjectVersions` and asserts that version, different from the default view.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W4 — Execute extension composition/readiness tests in CI (medium; BH7+VG2).
  evidence: Tuple CI uses package references and selects no EventStoreExtension suite, so source-only Platform feature tests do not run there. Retains the earlier CI follow-up: qualify/select the feature tests with a released package cohort. A source-mode CI job requires an explicit exception to repository CI guidance.
  status: resolved
  resolution: 2026-11-22: the hosted `extensions` lane runs the package-mode composition and readiness methods, including `PlatformHostLoadsTheTestExtensionAndReportsItInReadinessAsync`.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W5 — Exercise actual owner/extension generated-secret sharing when Memories adopts (medium; BH9).
  evidence: AdmittedAd9ExceptionBindsOnlyItsOwnSharedSecret seeds secretValues directly and never calls PlatformLocalProfile.Bind. Retains the earlier adoption follow-up: run both binders with empty admitted secrets and assert identical owner/gateway values.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: W6 — Verify snapshot-selected extension package versions through an actual restore/build (medium; VG3).
  evidence: PackageModeComposesThePlatformHostWithACatalogPinnedPackageReference sets no RunPlan and checks generated XML only. Ignoring Workspace would leave it green. Retains the earlier package qualification follow-up: choose a snapshot pin different from the live catalog, restore/build a supported host, and assert the resolved package version.
  status: resolved
  resolution: 2026-11-22: `EventStoreExtensionCompositionTests.SnapshotPinnedPackageRestoresAndBuildsWhenTheLiveCentralItemIsAbsentOrDifferentAsync` (hosted extension suite) chooses a snapshot pin different from the live catalog, restores and builds, and asserts the compiled version.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: VG2-1 — Execute the legacy domain-ci.yml allowed-not-runnable-tests allowlist in test-domain-workflow-test-platforms.ps1 (medium).
  evidence: The shim never emits NotRunnable TRX results. Deleting the allowlist predicate and env mappings in all four steps still passed 411 assertions. Origin cce084c4 (Works allowlist), not Story 2.8.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: ECH1-E5 — Map VerifyModelCommonProps InvalidDataException to its own diagnostic instead of generic HXR020 (low).
  evidence: SourceMappingMaterializer.cs:110-116 throws InvalidDataException, but CompositionEngine.cs:231 catches only InvalidOperationException, so the import-refusal message is lost. Origin e9b74ab2.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: ECH1-E10 — Archive the routing bundle once rather than three times inside the native stop budget (medium).
  evidence: NativeTestExecutor.cs:260-283 runs ArchiveRoutingAsync three times, each fsynced under min(StopTimeoutSeconds,30) (:536-541). Exhausting that budget adds HXT008. Origin 4d892075.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: VG1-1 — Add an engine-level --with-owner test covering closure selection, the plan binding and the AppHost required marker (medium).
  evidence: Deleting QualificationOwners forwarding at CompositionEngine.cs:101, or the marker at :369/:2213, breaks no test, because the tests call the closure, binder and loader directly. Origin 0b18cbde.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH1-R22 — Remove the leftover debug WriteLine in CompositionEngineTests and assert HXR033/qualification-owner-expansion in the expanded-owner tests (low).
  evidence: The WriteLine is at CompositionEngineTests.cs:725. AttachAdmissionTests.cs:37,59 assert only the message. Origins 26b9c1d1 and 0b18cbde.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH1-R21 — Align the new runtime declaration conventions (const vs static, final newlines) (low).
  evidence: CompositionEnvironment.QualificationOwnersRequired and CompositionCiOwnerReceipt.SupportedSchema are static properties, unlike their const siblings. CompositionProcessStartFailure*.cs lack final newlines. Origin c354a044.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P8 — Record the real artifact identity in selected-closure.json (image digest for released images; rename or replace the .csproj hash) (low).
  evidence: PlatformRoutingCatalogBootstrap.cs:125-126 hashes the .csproj and writes null for images, although ImageDigest is already bound. No consumer checks the field. Origin 74abb092.
  status: resolved
  resolution: 2026-11-24. Selected closure records the released OCI manifest SHA-256 and a separate project-file hash.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P9 — Report the probed digest reference rather than the tag when a digest-pinned image probe fails (low).
  evidence: PlatformAppModel.cs:154-166 prints server.Image while probing the @sha256 reference. Origin 4c7641b2.
  status: resolved
  resolution: 2026-11-24. Registry resolution names the attempted tag or immutable manifest reference. Refusal controls exercise both phases and malformed manifest JSON.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P10 — Distinguish package-reader build failures from "Mapped routing catalog owner build failed" (low).
  evidence: Package mode reaches the same throw (PlatformRoutingCatalog.cs:49-54,73-78). Origin 01948735.
  status: resolved
  resolution: 2026-11-24. A failed private package reader build names its mode. Startup failure and timeout are reported directly, and ordinary failures retain the build log path.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P11 — Test the current-owner parties --no-build/--no-restore/--artifacts-path arguments (low).
  evidence: PlatformAppModel.cs:293,296-297 have no test. The other new branches are covered. Origin a04df42f.
  status: resolved
  resolution: 2026-11-24. The current-owner composition control asserts both launch flags and the exact measured artifacts path.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P13 — Move the PackageModeRefusesChangedOwnerProvenance temp-tree setup inside try and drop the vacuous pre-Compose assertion (low).
  evidence: PlatformAppModelTests.cs:54-62 create the tree before try. The assertion at :73 runs before Compose. Origins 74abb092 and 87896d57.
  status: resolved
  resolution: 2026-11-24. The changed-provenance test cleans up a partially created fixture and checks resources after refusal.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P15 — Use Assert.Skip instead of return for the Windows parent-link case (low).
  evidence: PlatformNativeTestPreparationTests.cs:210 reports a pass on Windows. Latent: there is no Windows CI. Origin 74abb092.
  status: resolved
  resolution: 2026-11-24. The Windows parent-link case reports an explicit xUnit skip.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: BH3-P16 — Fix missing-space comment typos in the native preparation code ("old100ms", "A429", "default600") (low).
  evidence: Cosmetic only. Not Story 2.8 code.
  status: resolved
  resolution: 2026-11-24. Corrected the timing and response wording in the native preparation tests.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: VG3-1/VG3-2/BH3-P6 — Add negative tests for the retained selected-closure refusal and for file-level link, empty and oversized native inputs (medium).
  evidence: Deleting the closure check at PlatformNativeTestPreparation.cs:96-101, or the file-link checks at :440/:462, keeps every suite green. Only the parent-link and outside-root cases are tested. Origin 74abb092.
  status: resolved
  resolution: 2026-11-24. Native preparation refuses changed closure counts, identifiers or duplicate hosts, and linked, empty or oversized files, before retaining progress or credentials.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: VG3-3 — Assert ContainerImageAnnotation.SHA256 equals ImageDigest for digest-bound module containers (medium).
  evidence: Deleting PlatformAppModel.cs:325 keeps every test green, because the probes still use the digest reference. Origin 4c7641b2.
  status: resolved
  resolution: 2026-11-24. The current-owner composition control checks the actual Aspire image annotation against the selected manifest digest on each module container.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: VG3-5 — Cover the canonical-scope gateway call sites (namespace tenant, readback-bound headers) with a loopback gateway stub (medium).
  evidence: Every PrepareAsync test stops before the first application-model call. Reverting SubmitAsync's tenant to DefaultTenantId breaks no test. The fix needs a DistributedApplicationModel endpoint stub.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: ECH2-X20/ECH3-Y17 — Verify that the registry secrets mapped to v2 and the Parties lifecycle reader are pull-only (maybe-false; high if true, unverified).
  evidence: The workflows check only that the credentials are non-empty and that docker login succeeds. To settle it, inspect the registry.hexalith.com robot-account permissions for the mapped reader secrets, or add a read-only scope assertion.
  triage: skipped 2026-12-14 (blocked). Requires live administrative inspection of `registry.hexalith.com` robot-account credentials/policies outside this repository.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Verify output isolation for concurrent ordinary source compositions with different declared EventStore extensions (medium, unverified).
  evidence: Resumed review BH1 observes shared Platform host obj/bin paths outside selected-test artifact isolation; no incorrect loaded inventory has been reproduced. A bounded concurrent two-composition build/startup with distinct extension inventories and loaded-inventory assertions would settle whether this causes cross-run interference.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: ECHP2-5 — After Parties Q's tool-only partial-startup SIGKILL, the resumed AppHost may keep provisioning while the exact down runs (maybe-false; medium if true, unverified).
  evidence: Q now SIGKILLs only the muxer and tool, then resumes the paused AppHost before `down` (qualify-disposable-ci.py partial_startup). To settle it, confirm that Builds `down` stops run-tagged processes before its final discovery, or run the deferred L matrix on a patched Builds release and check the partial-startup inventories.

- source_spec: `_bmad-output/implementation-artifacts/spec-explicit-gateway-query-binding.md`
  summary: Add an optional positive private-reader successor-generation scenario that moves an existing actor-query binding from an owner AppId to the selected gateway.
  evidence: The reader already delegates predecessor validation to the versioned SDK builder; existing reader predecessor coverage exercises tampering, while generic positive successor coverage is a pre-existing verification improvement, independent of the canonical gateway mapping and its unchanged command policy semantics.

## Deferred from: scope split of Story 2.11 (2026-11-10)

- source_spec: none
  summary: Story 2.11 part 2 — record actual startup duration (with the original effective deadline and any override) for timed-out, partial or interrupted startup, and bind the executing tool identity and termination observation in local and hosted result records.
  target_story: 2.11 (user split 2026-11-10; build after part 1)
  status: done
  resolution: Implemented and reviewed in spec-2-11-report-lifecycle-observations.md; Builds local commit f118c2440101fe67be2c7f7a569cbe2257223a16. Parent verification passed 290 xUnit and 70 Python cases; part 3, release and Story 2.10 qualification remain separate.
  evidence: User chose to split Story 2.11 on 2026-11-10 and build supervised attached execution first. Result-record completeness is a separate Builds deliverable (startup report and result contract) that can be reviewed and shipped independently. Story 2.10 still needs it before its fresh qualification.
- source_spec: none
  summary: Story 2.11 part 3 — extend the Parties qualification caller to select a genuine exclusive-resource collision case (explicit conflict, unrelated resources preserved), CI startup-timeout, failure-followed-by-cancellation, owner-cancellation-before-attachment-end and attached-failure/hold-expiry cases.
  target_story: 2.11 (user split 2026-11-10; attached cases depend on part 1)
  evidence: User chose to split Story 2.11 on 2026-11-10. The Parties caller change is a separate repository deliverable. Its attached selectors need the Builds supervised attached execution from part 1, while the collision, timeout and failure-then-cancel selectors do not. Story 2.10 still needs all of them before its fresh qualification.

## Deferred from: review of spec-4-17-local-ci-broker-guarantee-dispositions.md (2026-11-10)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-local-ci-broker-guarantee-dispositions.md`
  summary: Platform `epics.md` Story 4.17 has no acceptance clause for the EventStore 3.21 local/CI qualification handoff that the 2026-11-09 course correction (P5.H) routed to Platform.
  evidence: P5.H requires the owning repository to accept its execution work. The 4.17 ACs (epics.md 2412-2432) cover only selection, staging qualification and Subscription rendering, unlike the 4.16 handoff's accepted note (PLAT-ES416-QH). The 2026-11-10 slice relied on the owner's direction instead. The fix is a planning edit.
  status: resolved (bounded candidate-01 planning/implementation scope only)
  resolution: On 2026-11-11 the owner selected the recommended manual hosted workflow. Story 4.17 now records Platform's bounded candidate-01 local/CI implementation and evidence ownership, with EventStore retaining harness/evaluation ownership. This planning acceptance supplies no general runner/tool acceptance or live result; original selection, staging and Subscription criteria remain open.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-local-ci-broker-guarantee-dispositions.md`
  summary: Execute the untested broker configuration candidates for RabbitMQ rotation, Kafka rotation and Kafka pressure. Candidates: RabbitMQ `reconnectWaitSeconds` and resiliency timeout; Kafka `initialOffset`, `consumeRetryInterval` and group rejoin; Kafka effective-principal and ACL-propagation diagnosis.
  evidence: EventStore's 1.19.1 `validate_profile` pins every component and harness byte to EventStore's lock, so Platform can run no candidate until EventStore's harness accepts Platform-owned configuration. See docs/implementation/story-4-17-local-broker-dispositions-2026-11-10.md.
  update: The pinned EventStore 02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213 admits the bounded schema-1 input, and candidate 01 passed offline admission. PR #40 was observed merged externally and the single approved run 43097161643 at published source 94001fad925fdf7fa03a90b507b8f8e19074f9e3 ended startup_failure before any job was allocated. GitHub reported an unexpected error; no artifact/packet exists, no verifier ran and 0/24 vectors were observed. The attempt is consumed; no automatic retry. See docs/implementation/story-4-17-broker-candidate-01-hosted.md. This does not resolve broader diagnosis, exact Kafka causality, broker selection or staging work. `initialOffset` and harness controls remain fixed.

## Deferred from: bounded candidate-01 CI implementation (2026-11-11)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-execute-the-first-platform-broker-candidate.md`
  summary: Publish the reviewed manual candidate-01 workflow, obtain live-dispatch authorization, execute on its verified fresh hosted VM and assess retained capture, integrity, technical, production-authority and cleanup evidence.
  target_story: 4.17 with EventStore 3.21 (both in-progress)
  evidence: `.github/workflows/broker-candidate-qualification.yml` and executable source-release controls are prepared. See docs/implementation/story-4-17-broker-candidate-01-ci.md. No commit, push, publication, dispatch, worker allocation or live qualification occurred during implementation. All five historical guarantees remain REJECTED; selection is null and production eligibility FAIL. Offline tests establish no general Platform runner/tool acceptance or staging/Subscription acceptance.
  update: On 2026-11-11 PR #40 was observed merged externally at 94001fad925fdf7fa03a90b507b8f8e19074f9e3, preserving the reviewed source tree; its reviews API remained empty, so no review/bypass history is inferred. A later main repin required assessed dedicated-branch binding to that already-published exact-input commit. The single approved run 43097161643, attempt 1, concluded startup_failure with zero allocated jobs/artifacts. All actual capture/verifier exits remain null, cleanup unobserved and 0/24 vectors observed. GitHub's unexpected-error annotation and request ID are retained; no retry occurred.

## Deferred from: first hosted candidate publication attempt (2026-11-11)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-run-and-assess-the-first-hosted-broker-candidate.md`
  summary: Diagnose GitHub's startup failure for candidate-01 run 43097161643 and obtain a separate execution decision before any further attempt; retained packet/verifier, cleanup and artifact-delivery assessment remain incomplete.
  target_story: 4.17 with EventStore 3.21 (both in-progress)
  status: open (attempt 2 consumed; packet retained but the pinned verifier rejects it)
  evidence: docs/implementation/story-4-17-broker-candidate-01-hosted.md and evidence/4-17/candidate-01-hosted/ retain run 43097161643, attempt 1, actual source 94001fad925fdf7fa03a90b507b8f8e19074f9e3/ref, assessed dedicated-source binding after an independent main repin, and GitHub's unexpected-error annotation/request ID 4ed78a69-de10-11f1-8d56-5705d8f2f5ff. Terminal conclusion is startup_failure; jobs/check runs/artifacts are zero and pending deployments empty. No packet exists, all capture/integrity/technical/authority exits are null, cleanup is unobserved and observed vectors are 0/24. No verifier was run against missing evidence; no retry or speculative implementation change. Source-release controls previously passed 82/82 on the identical reviewed source tree. Selection remains null, production eligibility FAIL; broader diagnosis, selection, staging and Subscription acceptance remain open.
  update: 2026-11-13 read-only investigation (docs/implementation/story-4-17-broker-candidate-01-startup-investigation.md, evidence/4-17/candidate-01-startup-investigation/) classifies the failure as provider-side and strongly indicated, but unconfirmed. Evidence: incident dvy0t3mvh1lg, and 43 runs across six Hexalith repositories created 20:29:41Z-20:52:47Z that are still queued with zero jobs. No workflow defect was found: actionlint is clean, 53/53 controls pass on the identical workflow bytes and the policy and action pins are unchanged. Unresolved confounder: the dispatch branch was deleted at 20:39:42Z while the run was queued; the process is unidentified. A proposal for one further attempt from immutable tag qualification/broker-candidate-01/attempt-2-94001fad at 94001fad925fdf7fa03a90b507b8f8e19074f9e3 awaits an owner decision. Still open: no attempt is authorized and no packet exists. Later 2026-11-13: the owner authorized that attempt. Run 43333995506 (docs/implementation/story-4-17-broker-candidate-01-hosted-attempt-2.md, evidence/4-17/candidate-01-hosted-attempt-2/) was allocated in 5 s and captured 24/24 vectors; the artifact is retained by digest and expires 2026-12-13. The pinned EventStore 02a4d3b2 verifier rejected the packet in all three modes, a demonstrated false positive (see the attempt-2 entry below), so no vector, cleanup or authority result is credited. Startup diagnosis: the workflow file, label and event type are ruled out; the provider incident and ref deletion remain.

## Deferred from: first hosted broker candidate evidence review (2026-11-11)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-run-and-assess-the-first-hosted-broker-candidate.md`
  summary: Restore omitted acceptance and operational constraints in the generated Epic 4 agent-context cache before using it as the sole context for affected stories.
  evidence: Hosted-slice review verified that epic-4-context.md's regenerated summary drops explicit empty-suite/unmapped-flow refusal and missing-recovery-hook unqualification; named current signed off-node restore proofs for Keycloak PostgreSQL/OpenBao/Memories and fresh etcd; external closure probes preserving public OIDC; exactly-one-tier and higher-tier write restrictions with environment union-of-records application; takeover fencing and synthetic-only sandbox access; and surface-class/staging Keycloak identity exclusions. The original planning sources retain these controls. This generated agent-context correction is deferred by the build review's explicit agent-context rule, not accepted as a relaxed operational policy.

## Deferred from: code review of spec-2-11-report-lifecycle-observations.md (2026-11-10)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-11-report-lifecycle-observations.md`
  summary: A `down` from another terminal while a live owner is still starting freezes an "interruption" startup duration before it waits for the provisioning lock. This is unverified; it would be medium if confirmed.
  evidence: In Builds `f118c244`, `CompositionEngine.DownOwnedCoreAsync` calls `FreezeStartupAsync(..., interruption: true)` at `:1503`, before provisioning-lock acquisition at `:1577`. A live owner holds that lock throughout startup, so down's arrival time can become the persisted startup end. To settle it, check whether that owner can, after readiness or failure, refresh a result whose readiness-based descriptor snapshot conflicts with the persisted duration. That conflict would make `TestResultWriter.PopulateOriginalObservations` throw "frozen startup duration".

- source_spec: `spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: Add direct owner-descriptor mutation coverage for routing snapshot ownerRunId, runId and role bindings.
  evidence: Supplemental delivery review SD-BH-2 found this pre-existing gap in SelectedRoutingCatalogSnapshotTests; incoming attached-lifecycle validation bfda07eea7dcc8ef0a6da0fa14643aa70eebec78 already has a foreign-attached-owner test, but not all owner-field mutations. The Story 2.8 fixture repair changes no production guard and its 34 existing cases pass.

- source_spec: `spec-2-8-run-ci-integration-on-disposable-runners-with-guaranteed-cleanup.md`
  summary: Consider enrolling the existing direct-Compose unqualified-catalog refusal test in the mandatory current tuple profile.
  evidence: Supplemental delivery review SD-BH-3 confirmed UnqualifiedPackageCatalogCompositionRefusesBeforeContainersOrSidecarsAreAdded was already unselected before this change. Existing selected entry-point and image-refusal controls remain; adding this distinct negative path would improve prior coverage.

## Deferred from: code review of spec-2-11-complete-the-parties-lifecycle-caller.md (2026-11-12)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-11-complete-the-parties-lifecycle-caller.md`
  summary: The owner-cancellation ordering proof may lose its polling race. After seeing the attached result, the controller re-derives the owner's running inventory with docker ps, docker inspect and /proc. Builds starts StopSessionAsync immediately after the drain. Unverified; high if confirmed.
  evidence: Parties `e35b8c1e` qualify-disposable-ci.py:1442-1452 and running_owner_inventory; Builds `bfda07ee` CompositionEngine.cs:1572-1585. To settle it, measure the interval from attached result publication to the first owner process or container change against one poll cycle in a real hosted run, or prove the order from terminal.recordedAt vs container State.FinishedAt.
  triage: skipped 2026-12-14 (blocked). Owned by external `Hexalith.Parties` (`qualify-disposable-ci.py`) and `Hexalith.Builds` (`CompositionEngine.cs`) repositories and requires live hosted-run measurement.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-11-complete-the-parties-lifecycle-caller.md`
  summary: cancel-execution may exhaust the owner suite's 240 s bound before operator cancellation, now that an attached launch precedes readiness. Unverified; medium if confirmed.
  evidence: Parties `e35b8c1e` qualify-disposable-ci.py:1800-1805; LifecycleQualificationTests bound.CancelAfter(240 s). In the 2.10 hosted cancel-execution run the operator took about 94 s from admission to signal. To settle it, measure elapsed owner-suite time at signal in the first hosted run.

## Deferred from: candidate-01 startup investigation (2026-11-13)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-investigate-broker-candidate-01-startup-failure.md`
  summary: Stop the committed /pushall procedure, and any equivalent submodule-sync prune, from deleting an active dispatch or qualification ref whose tip is already merged into main.
  evidence: The repository activity API shows refs/heads/chore/broker-candidate-01-hosted-94001fad created at 2026-11-11T20:37:25Z and deleted at 20:39:42Z by the owner account, while run 43097161643 was queued. .claude/skills/pushall/SKILL.md step 10 prunes every origin branch whose fetched tip is an ancestor of the default branch, and Platform is a submodule of 15 local superprojects. It is not proven that /pushall deleted this branch; the deleting process is unidentified. See evidence/4-17/candidate-01-startup-investigation/dispatch-ref-lifecycle.json and local-log-search.json.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-investigate-broker-candidate-01-startup-failure.md`
  summary: Decide whether to cancel the 43 runs orphaned in queued state since the 2026-11-11 Actions incident, and whether Platform commits 94001fad, 488723fd and fce6fd57 need their missing tuple-ci, catalog-builder and source-release results.
  evidence: cross-repository-runs-window.json lists 6 Platform, 9 EventStore, 8 Parties, 4 Memories, 10 Tenants and 6 Builds runs still queued with zero jobs. Catalog-builder's cancel-in-progress group did not cancel its orphaned runs. The broker workflow has no concurrency group or workflow_run dependency, so these runs do not block it. Cancelling is a mutation outside this read-only slice.
  update: 2026-11-13 the owner approved cancellation. cancel and force-cancel each returned HTTP 409 for all 43 runs ("Cannot cancel a workflow run that has not been queued yet."), and all remain queued (evidence/4-17/candidate-01-hosted-attempt-2/orphaned-run-cancellation.json). /pushall is unchanged. The owner then approved deletion: one DELETE per re-verified run returned HTTP 403 "Could not delete the workflow run" for all 43 (orphaned-run-deletion.json). GitHub documents that a run can be deleted once completed or more than two weeks old, so rerun delete_orphaned_runs.py after 2026-11-25T20:52:47Z. Still open until then.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-investigate-broker-candidate-01-startup-failure.md`
  summary: Pursue GitHub Support request 4ed78a69-de10-11f1-8d56-5705d8f2f5ff and incident dvy0t3mvh1lg's promised root-cause analysis. The aim is to confirm or refute the provider classification, and whether deleting a queued run's ref contributes to startup_failure.
  evidence: classification.json records the provider failure as strongly indicated but unconfirmed. GitHub's incident feed promised an RCA that was not yet published at 2026-11-12T23:50Z, and no public API resolves the support request ID.

## Deferred from: candidate-01 hosted attempt 2 (2026-11-13)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-investigate-broker-candidate-01-startup-failure.md`
  summary: Fix the EventStore broker verifier's sidecar-identification false positive. It reads the producer's own Kafka topic creation (`--config retention.ms=…`) as a daprd launch and rejects every real Kafka packet. Fold the fix, with a regression test, into the next candidate's EventStore change set before requesting another hosted attempt.
  target_story: EventStore 3.21 with Platform 4.17 (both in-progress)
  evidence: EventStore 02a4d3b2c9fedd18ea2da4d754ab4b68f7e29213 tools/dapr_platform_broker_configuration.py:298-307 counts any receipt containing --app-id, --resources-path or --config as a sidecar launch. Receipt 1079 of run 43333995506 (docker exec … kafka-topics.sh --create … --config retention.ms=60000, from qualify-dapr-brokers.py:442) triggers "sidecar executable lacks the measured Dapr preflight binding". Hosted and local verifier stdout are byte-identical, and the file is unchanged at EventStore bb9e2b51. A scratch-only diagnostic that skips docker exec receipts makes integrity PASS. Technical then fails on rabbitmq/cancellation-backpressure, durable-quarantine, missing-bindings, retention-expiry, secret-rotation and kafka/cancellation-backpressure, and authority gives the exact pinned rejection (local-diagnostic-verification.json). Because of source binding, a fixed verifier cannot re-verify this 02a4d3b2 packet, so a new candidate and one new owner-authorized attempt are required. The five historical guarantees remain REJECTED; selection is null and production eligibility FAIL.

## Deferred from: code review of spec-2-12-provision-a-run-owned-workload-binding-authority.md (2026-11-13)

- Provider trust composition is not asserted outside the opt-in durability suite (`OperationalProviderFixture.cs:39`). `StartAsync` reads `SSL_CERT_FILE` when set, otherwise the system bundle, then appends the Forgejo certificate. No normally run test reads `TrustFile`. A hermetic assertion requires splitting certificate composition out of Docker startup; the durability suite that executes this fixture is opt-in.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: D1: Update existing authenticated catalog callers, including verify-agents-host.sh and its documented command.
  evidence: B6/E3: the pre-existing named Builds catalog requires --catalog-sha256, while the unchanged Agents host caller passes none; the reviewer reproduced refusal against 5.2.1.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: D2: Adapt verify_works_host.selected_sdk_version to the authenticated conditional catalog view.
  evidence: B7: the selected catalog has conditional/default EventStore versions while this pre-existing reader requires one XML element.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: D3: Resolve unchanged FrontComposer CA2263 and execute the affected Folders runtime and strict acceptance suites.
  evidence: B9: full Debug/source build stops at SchemaFingerprintContracts.cs:71; changed enrollment sources compile separately, but runtime/strict acceptance remains unverified.
  status: partially resolved (2026-11-15)
  resolution: The build gate is cleared. Folders AppHost.Tests builds with 0 warnings and 0 errors in both Debug/source and Debug/package at Folders c01f3833. The affected enrollment classes pass in both modes: 8 default cases plus the ordinary 5/5 and run-owned 1/1 live lanes. Strict acceptance is still unexecuted. Evidence: evidence/2-12/final-verification-20261115/verification.json.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: D4: Verify the possible late Docker creation race after a client timeout (medium, unverified).
  evidence: E1: one absent cleanup snapshot is insufficient if daemon creation can complete later; settle with a delayed-daemon reproduction that observes creation after the first cleanup snapshot and inspect retained ownership/cleanup behavior.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Align the current Platform source build with the authoritative Builds SDK catalog before fresh enrollment validation.
  evidence: The resumed Composition and Composition.Tests Debug/source builds fail in Builds Tooling catalog generation; the direct write-platform-version-catalog command reports inherited EventStore 4.2.0 versus authoritative 5.0.0. Exact commands and retained diagnostics are in evidence/2-12/review-resume-20261113/verification.json and outputs.json. Existing test assembly execution does not close this fresh-build gate; no dependency or release selections changed in this continuation.
  status: superseded (2026-11-15) by the Builds v6.0.3 entry below. The 2026-11-13 latest-package migration cleared this conflict, and Builds 58e1a5f4 reintroduced it as 4.2.0 versus 5.1.0.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Reconcile the pre-existing Debug/source EventStore selection with the authoritative Builds catalog before closing fresh Platform build validation.
  evidence: Story 2.12 resumed review B4; fresh Composition and Composition.Tests builds fail catalog generation, and direct write-platform-version-catalog.ps1 reports inherited Hexalith.EventStore.Aspire 4.2.0 against authoritative 5.0.0. Existing assembly execution cannot close this gate.
  status: superseded (2026-11-15) by the Builds v6.0.3 entry below. The 2026-11-13 latest-package migration cleared this conflict, and Builds 58e1a5f4 reintroduced it as 4.2.0 versus 5.1.0.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Require exact executed-test evidence before ordinary component verification claims consumer live controls.
  evidence: Story 2.12 resumed review B9; verify_component.py accepts only the assembly exit status and derives consumerLiveControls from argument presence. A real wrong-assembly invocation exits zero with Total 0. The acceptance root predates the run-owned path, whose harness already checks exact execution and adoption.

## Deferred from: code review of spec-2-12-provision-a-run-owned-workload-binding-authority.md (2026-11-13, post-publication)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Carried D3, no new work: the Folders runtime suites and strict acceptance remain unexecuted behind the pre-existing FrontComposer/net11 build gate.
  evidence: Post-publication review A1. The fixture's adoption → consumer → catalog sequence, its merged provider trust and its disposal wiring (FolderDurabilityAcceptanceFixture.cs:1153) have only compiled.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Verify whether the launcher's five-second SIGTERM grace is long enough for child teardown (medium, unverified).
  evidence: Post-publication review E9. stop_child (run_owned.py:548) escalates to SIGKILL after 5 s. To settle it, observe whether the xUnit child runs fixture disposal on SIGTERM at all, and how long DCP/fixture teardown takes. If disposal does not run, fixture-owned containers leak whatever the grace length.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Make the explicit assembly lanes independent of xUnit console colors (medium).
  evidence: Found while verifying the post-publication patches. With TERM=xterm-256color, the xUnit v3 runner ends its output with an ANSI reset and no newline, so the launcher's summary JSON lands mid-line. validate_assembly_result (run_owned_component.py:270) then refuses a passing test, and the HEAD launcher reproduces this. Running with NO_COLOR=1 TERM=dumb passes. Fix by disabling runner color in run_assembly, or by starting the launcher summary on its own line.
  status: resolved
  resolution: The launcher starts its metadata summary on a fresh line. A real unterminated colored child and both explicit existing-assembly scenarios fail before the correction and pass afterward with TERM=xterm-256color and NO_COLOR unset. All 44 Python controls pass; evidence/2-12/resume-verification-20261113T1716Z/verification.json records exact commands, source hashes and remaining fresh-build gates.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-select-and-qualify-the-durable-production-broker-2.md`
  summary: Platform Story 4.17 needs an owner-approved durable custody destination and preservation decision for candidate-02's complete packet before its recorded 2026-12-13T07:40:43Z artifact expiry.
  evidence: Review finding B3; pre-existing custody gap, medium. Platform artifact 14018214306 (run 43386723091, ZIP SHA-256 a26b848840ca8061a00d8ea7598b52b6a91b5331822645c23bc527278e40949a) is not committed and its assessment links do not retain the underlying packet needed for Kafka rotation adjudication. Platform owns the preservation follow-up; identify an accepted custody destination/retention and authorized operator, preserve exact sanitized bytes, and independently verify the archive digest and complete inventory before expiry. No destination, transfer, credential use or off-site custody acceptance is supplied by this documentation-only correction.
  update: 2026-11-13 — The offline successor proposal in `docs/implementation/story-4-17-next-candidate-intake.md` defines proposed custody acceptance: owner chooses destination/failure domain, retention/access/deletion terms, operator and independent verifier; preserve the exact original sanitized ZIP and metadata, then independently retrieve and verify its digest and all 544 entries before expiry. Decide preservation of the relied-on historical Kafka failure packets as well and check each separate expiry. The current run-artifact API still reports candidate-02 unexpired with the same digest/deadline. Temporary downloads and assessment links are not durable custody; no destination, transfer or acceptance is authorized by this assessment.
  custody_deadlines: Read-only APIs confirm the relied-on historical Kafka packets expire 2026-12-08T23:05:01Z and 2026-12-08T23:08:16Z; candidate-01 diagnostic-only expires 2026-12-13T00:11:32Z, candidate-02 2026-12-13T07:40:43Z. Use each archive's own digest, inventory, manifest/schema and authority label; candidate-02's 544/520 counts apply only to it. The custody decision and verified preservation must precede each respective expiry.
  owner_approval: 2026-11-13 — The owner answered “approve” to the offline proposal and per-archive preservation criteria. Destination/failure domain, retention/access/deletion terms, transfer operator and independent verifier remain unspecified; an information request is pending. No transfer, execution, pin adoption or qualification closure is inferred.
  applied_recommendation: 2026-11-14 — Four exact original ZIPs are staged in artifacts/story-4-17-custody-staging-2026-11-14 with one complete manifest; independent verification passes all digests, 2215 entries and 2059 packet artifact hashes. See docs/implementation/story-4-17-packet-custody-preparation-2026-11-14.md. Local staged names share original cache inodes after recovery of task-owned duplicate allocations; no independent custody is claimed. Inspected handoffs identify no accepted off-site destination/allocation/access; actual transfer and custody receipt remain open. Retain originals while guarantees are open, then review deletion against policy.
  status: resolved
  resolution: 2026-11-14 — Owner admitted all four exact sanitized ZIPs and unchanged manifest to existing Scaleway hexalith-recovery-points, fr-par, evidence/4-17/20261114t010116z-5574db84/. docs/implementation/story-4-17-custody/receipt.json accepts all five exact versions at 2026-11-14T01:14:47.503827Z, before all individual expiries. Separate validator-only agent retrieval matched every digest, 2215 entries, 2059 artifact hashes, original schemas/authority labels, safety/private-material exclusions and version-bound AES256/30-day COMPLIANCE protection; evidence has no lifecycle expiry. 17 transfer checks and 25 readback controls pass. Administrator owns no-deletion hold until guarantees close, then policy review. Originals and historical local manifest remain unchanged. This closes only the custody decision/preservation gap; shared-host automated verification supplies no independent human accountability/security boundary. Platform 4.17/EventStore 3.21 remain in-progress, five guarantees REJECTED/open, technical FAIL (20/24), selection null, production FAIL; all engineering, staging and Subscription dependencies remain open.
  post_review: 2026-11-14 — docs/implementation/story-4-17-custody/post-review-checks.json records 49 local controls PASS; post-review-verification.md preserves executed-code identity, historical transport-count limits, manifest exclusion PASS, current owner-only ACL inference from stable surrounding version inventories and the December 13 Administrator checkpoint. Denied version-bound ACL probes remain separate evidence; no permissions changed, transfer replay or qualification credit.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-17-rabbitmq-package-b-local-contribution.md`
  summary: The shared EventStore checkout carries local broker-record commits that are ahead of every remote, so a concurrent Platform /pushall can publish a submodule pointer that does not resolve.
  evidence: On 2026-11-14 another session's Platform commit 70a016a98c97c19656a4c279a93b88e255d41b07 reached origin/main with EventStore gitlink 3c3a8c70f, which was not pushed. The checkout is now at d869fb858c0c639824595dc61db382ec8b5ed79c, two commits ahead of origin/main. The fix needs an owner decision: either push the EventStore record commits before any Platform pointer to them, or keep the records on a local branch with the checkout parked at the published gitlink. Either changes shared submodule state outside this slice's diff.

## Deferred from: final verification of spec-2-12-provision-a-run-owned-workload-binding-authority.md (2026-11-15)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Make Platform's default Debug/source build coherent again under Builds v6.0.3. Plain Debug builds of Composition and Composition.Tests fail. Owner: Builds catalog.
  evidence: Builds 58e1a5f4 ("restore the qualified Platform package view", released in v6.0.3 on 2026-11-14) puts Hexalith.Platform.Composition and Composition.Tests in HexalithPlatformSdk42CatalogView (EventStore 4.2.0, OpenApi 10.0.15). Debug defaults to UseHexalithProjectReferences=true, and Platform Directory.Build.targets propagates HexalithEventStoreVersion=4.2.0 to every source reference. Builds Tooling GeneratePlatformVersionCatalog then fails with "Hexalith.EventStore.Aspire has inconsistent build selection '4.2.0'; authoritative catalog selects '5.1.0'". Composition.Tests restore fails NU1109, because source Tenants 8 and EventStore.Gateway require Microsoft.AspNetCore.OpenApi 11.0.0 against the central 10.0.15. The parent reproduced the Composition failure independently at Platform 0cf01331. Package mode passes. Debug/source with an explicit -p:HexalithEventStoreVersion=5.1.0 also passes: 0 warnings and 0 errors, 36 enrollment cases and both explicit lanes. A likely fix is to apply the Platform SDK 4.2 view only in package mode, which needs a Builds release and a Platform repin. The user chose on 2026-11-15 to defer this gate and continue 2.12 to review. Evidence: evidence/2-12/final-verification-20261115/verification.json (sourceGateBlocker).
- source_spec: `_bmad-output/implementation-artifacts/spec-2-12-provision-a-run-owned-workload-binding-authority.md`
  summary: Pin the EventStore gateway receiver audience (`eventstore`) with a default-run test; today only explicit live lanes assert it.
  evidence: 2026-11-15 final-verification review B13/V5. `PlatformWorkloadEnrollment.cs:133` (from 20a7d635) assigns `Authentication__WorkloadJwtBearer__Audience` = `eventstore` only after live TLS metadata and token probes succeed, so default-run `ConfigureAsync` tests end before it. Reverting it to the physical AppId keeps every default test green, while the gateway would reject every SDK assertion. A hermetic test needs the receiver-environment assignment split out of the live probe path.

## Deferred from: code review of spec-2-13-retire-the-historical-tuple-replay-lanes-from-platform-ci.md (2026-11-15)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-13-retire-the-historical-tuple-replay-lanes-from-platform-ci.md`
  summary: Restore Epic 2 constraints dropped by the 2.13 rewrite of `epic-2-context.md` (medium).
  evidence: Commit f55a641f rewrote the compiled epic context. It no longer carries the hold rules (1,800 s default; whole seconds 1–14,400, unclamped; absolute UTC expiry), candidate policy v1 binding to the exact head/base pair, failure that names supported contract versions, Keycloak 26.6.4 startup realm import with no admin user or API, launch-supplied trust, the cross-repository merge/release/pin completion rule, or the Folders 10.1 and enrollment-runbook boundaries. Stories 2.10 and 2.14 still read this file. Regenerate it, or restore those lines from epics.md and the architecture.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-13-retire-the-historical-tuple-replay-lanes-from-platform-ci.md`
  summary: Four historical companion branches remain on origin and can still restore obsolete pins if merged (medium, owner decision).
  evidence: The branches are origin/fix/tuple-legacy-{ddb1c0b1,d386e360}-20261115 and origin/fix/tuple-pre-extension-{ddb1c0b1,d386e360}-20261115 (f0336579, 55ddbc6e, da6b34e7, cff26b72). They predate f55a641f, and 2.13 only required removing local qualification/* branches, so this is not a violation. They are still the merge hazard the story targets. Deleting them is an irreversible remote operation, so record their targets first. Archived qualification and broker tags must stay untouched.

## Deferred from: planning split of spec-2-14-pin-builds-and-owner-modules-by-released-version.md (2026-11-16)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-pin-builds-and-owner-modules-by-released-version.md`
  summary: Story 2.14 owner slice — add packages.lock.json with CI `--locked-mode` restore for every restored owner-package project, remove owner release-identity literals from `src/`, and take the AR-12 expected identities from lock-verified packages.
  evidence: The user chose "Split: Builds first" at the 2026-11-16 planning gate. The full spec was about 2,300 tokens and touched about 60 files. The owner work covers story ACs 2 and 5 plus the owner halves of ACs 3 and 4. It includes 31 solution projects plus CatalogBuilder (six SDK graphs) and TestExtension, which need lock files and a fresh `NUGET_PACKAGES`. It also covers `PublishedCatalogArtifactCohort.cs` (53 DLL sha256 values) and the owner declaration, image and version literals in `PlatformPartiesPackageCatalogQualification.cs`, `PlatformPackageCatalogQualification.cs`, `PlatformCurrentOwnerProof.cs:18-20`, `PlatformCurrentOwnerObservation.cs:50` and `PlatformHostedReferenceMapping.cs`. It also covers the owner-version literals in `eng/current_catalog_view.py`. Lock-file contentHash is a SHA-512 of the `.nupkg`, while AR-12 uses per-DLL `sha256:`, so the expected DLL identity must be the hash of the file inside the lock-verified package. `PackageDownload` fixtures are not locked.

## Deferred from: Story 9.1 review (2026-11-16)

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: State both staging evidence policy v2 idempotent-command rehearsal cases in the generated Epic 9 agent context (medium).
  evidence: `epic-9-context.md` says “where applicable.” The architecture spine's Staging preparation row requires a newly introduced idempotent command if the catalog comparison finds one. If the comparison proves there are none, the module suite names a representative existing idempotent command to exercise on the affected write path. An unknown catalog delta, missing suitable witness or failed readback refuses automatic compatibility. Review routes the context correction to deferred work. [Staging evidence policy v2](../../docs/contracts/staging-evidence-policy-v2.md#compatible-path-rollback-witness)

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: Restore deputy ingress restrictions in the generated Epic 9 agent context (medium).
  evidence: The compiled deputy summary omits reopening only to the recorded pre-incident state and keeping user ingress closed before G2, both retained by architecture recovery rules. Agent-context correction is deferred by the review workflow.

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: Restore operator and provisioning time in the generated Epic 9 recovery-metric summary (medium).
  evidence: The compiled context omitted the prior accounting requirement; architecture recovery timing includes these intervals. Agent-context correction is deferred by the review workflow.

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: Define the generated Epic 9 rollback-set summary using the working baseline rather than “previous application” (medium).
  evidence: AD-15 names the working baseline's package; a previous failed/interrupted candidate can differ. Agent-context correction is deferred by the review workflow.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-publication-authority-validator.md`
  summary: Restore the explicit sealed-input preservation and separate-reseal guardrail in EventStore's generated Epic 3 context while labelling the closed 1.19.1 refresh inputs as historical.
  evidence: Review BH10/EH3 verified that context regeneration removed these constraints; the current November 9 planning preserves sealed inputs and treats 1.19.1 as historical. The build review workflow routes agent-context corrections to deferred work.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-v2-infrastructure-scope.md`
  summary: Resolve general infrastructure kind/provider applicability against authoritative provider-category metadata before treating structural declarations as qualified inventory.
  evidence: Medium impact, unverified semantic claim B3; generic provider/version references can be changed between declared kinds, but the current model has no trusted category registry and always leaves qualification unevaluated. An adopted category contract and real qualified inventory would settle which cross-kind declarations are contradictory.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-v2-infrastructure-scope.md`
  summary: Prevent the Story 5.3 diagnostic adapter's retained log outputs from invalidating its own source inventory when logs are inside the checkout.
  evidence: B4; concurrently committed EventStore a40642d90bcf11dc866c0e1204d32eb78a7c238e writes logs before assert_stable, whose diagnostic inventory includes untracked files. This predates the focused v2 implementation and remains unchanged.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-v2-infrastructure-scope.md`
  summary: Retain failed Keycloak fixture cleanup handles until their release succeeds so later disposal can retry.
  evidence: B5; concurrent authentication code in KeycloakAuthFixture.SafeShutdownAsync clears the writer lease, application and builder even after their disposal throws. The focused profile change neither introduced nor modifies that code.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-production-profile-v2-infrastructure-scope.md`
  summary: Strengthen the authentication rejection tests with dispatch exclusion or a defined asynchronous persistence completion boundary.
  evidence: B7; the concurrent Keycloak controls assert one missing event key immediately after HTTP 403. Current authorization rejects before mediator dispatch, but those observations alone do not independently prove that a future incorrectly queued write never persists.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-isolate-the-production-profile-bridge-build.md`
  summary: Unverified medium-severity SDK workload-advertising download behavior remains part of the installed-toolchain proof prerequisite.
  evidence: Review BH2 found no explicit advertising opt-out, also absent in the former bridge, but demonstrated no download under the filtered environment; a controlled process/network trace for the exact installed SDK and flags would settle the claim. Authenticated .NET remains refused.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-isolate-the-production-profile-bridge-build.md`
  summary: Preserve a safe phase identifier for profile-bridge restore/build/validation failures without exposing private child diagnostics.
  evidence: Review BH10 confirms both the former dotnet-run bridge and current helper return the same generic PROFILE_OWNER_VALIDATION_FAILED for these stages and remove scratch logs; an unavailable SDK and invalid profile are therefore not distinguishable from the refusal alone. This pre-existing developer diagnostic issue was not introduced by bridge isolation.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-prove-profile-bridge-sdk-import-resolution.md`
  summary: Prepare an exact-Git-blob verification checkout for authenticated publication without changing pinned files or their existing EOL attributes.
  evidence: BH1; baseline publication controls already include global.json and unchanged Control.prepare requires raw local/API byte equality. The normal CRLF-filtered checkout differs from its LF blob and correctly refuses before preflight. The focused SDK verifier preserves this existing source-binding prerequisite; caller/workflow integration remains separate.

- source_spec: `references/Hexalith.EventStore/_bmad-output/implementation-artifacts/spec-3-19-prove-profile-bridge-sdk-import-resolution.md`
  summary: Verify whether an unsupported raw-packet socket envelope is reachable from the supported fixed SDK commands before extending the observer's network policy (medium, unverified).
  evidence: BH9; AF_PACKET can carry IP with additional raw-socket capability, but no supported fixed SDK/bridge invocation was shown to use that envelope. A real supported-toolchain trace or reachable controlled fixture without replacing trusted SDK binaries would settle the claim. The installed SDK/runtime/OS remain trusted; this observer is not a hostile-toolchain sandbox.

## Deferred from: implementation of spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition (2026-11-18)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md`
  summary: Move `Hexalith.Parties.Platform.AttachedLifecycleTests` off the Builds catalog's SDK 4.2 view (`HexalithPartiesSdk42CatalogView`) and release Builds before the 2.10 local rerun.
  evidence: The Builds v6.3.0 `Props/Directory.Packages.props:68` resolves `Hexalith.EventStore.Testing` 4.2.0 for that project, which Builds `main` `eae4531a` still does. Parties `8e3507e4` `AttachedLifecycleQualificationTests.cs:16-31` uses `OwnerRunId`, `OriginalAttachmentRequestId` and `AttachmentExpiresAtUtc`, which ship from 5.0.0. The package-mode build therefore fails with 9 CS1061 errors and blocks the three attached rows. Story 2.14 also adopts the release (catalog or Parties fix).

## Deferred from: resume of spec-2-14-pin-builds-and-owner-modules-by-released-version.md (2026-11-18)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-pin-builds-and-owner-modules-by-released-version.md`
  summary: Story 2.14 allowlist slice — remove the hardcoded declaration-hash and image-digest allowlists and measured cohorts behind HXP020 (`PlatformPartiesPackageCatalogQualification.IsOrdinaryDeclaration`, `PlatformCurrentOwnerProof`), and retire the `platform-current-package` profile so each test project declares one package integration profile.
  evidence: sprint-change-proposal-2026-11-18 E3 extended Story 2.14 with this acceptance criterion after the Builds-slice spec was approved. At resume, the owner chose "Builds slice now, allowlist slice next". HXP020 still blocks the Story 2.10 local run (`IsOrdinaryDeclaration` admits only the `40cee6ce`/`d9c193b0` declarations).

## Deferred from: code review of spec-2-14-pin-builds-and-owner-modules-by-released-version.md (2026-11-18)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-pin-builds-and-owner-modules-by-released-version.md`
  summary: Update Works' `scripts/tests/test_platform_builds_preparation.py` for the schema 2 Builds binding; it copies Platform's `eng/builds_tuple.py`, writes a schema 1 binding and calls the removed `validate_recorded_source`.
  evidence: Works lines 35, 50, 53 and 59. 2.14 removes schema 1 and `validate_recorded_source`, so the test fails at Works' next Platform reference bump. The fix lives in Hexalith.Works.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-pin-builds-and-owner-modules-by-released-version.md`
  summary: Delete the non-genuine `Hexalith.McpCli.Abstractions 2.0.0` entry from the shared local NuGet cache before trusting local package-mode runs.
  evidence: The 2.14 profile runs found the shared cache's copy differs from nuget.org; the passing runs used an isolated cache. This is pre-existing machine state, and local evidence such as the Story 2.10 runs may be affected.

## Deferred from: code review of spec-2-14-retire-package-admission-allowlists.md (2026-11-18)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-retire-package-admission-allowlists.md`
  summary: Prove AC1 (live `platform-package` reports the Release owner, immutable dependency images and cleanup) and matrix row 5 (lifecycle and attachment entries still work) once the external blockers clear.
  evidence: `artifacts/story-2-14-package-admission/summary.md`. The live integration and lifecycle runs stopped at HXR021 on operation-digest readiness (Tenants/Tenants API 2, Memories DomainService 6). That predates this change because it reproduced with the former image bytes. The attached project fails CS1061 against `Hexalith.EventStore.Testing` 4.2.0.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-retire-package-admission-allowlists.md`
  summary: Confirm that the Memories container gateway rewrite (`EventStore__CommandGateway__BaseAddress` = `DAPR_HTTP_ENDPOINT`), now applied to every graph with a Memories container and EventStore, works outside the measured Parties cohorts (medium, unverified).
  evidence: `PlatformDaprEndpointSubscriber.cs:45-52`; before 2.14 the rewrite was gated on current-owner/published-Parties cohorts. Settle with a package run of a non-Parties graph, or the historical FullParties 3.0.23 graph, that exercises Memories→gateway commands.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-retire-package-admission-allowlists.md`
  summary: Pin `memories-vectors` (`redis/redis-stack:latest`) and `memories-graph` (`falkordb/falkordb:latest`) by digest when no retention profile is selected (low, pre-existing).
  evidence: these images are not catalog-selected, so 2.14's released-image resolution does not cover them; the README's immutable-digest wording applies only to catalog dependency images.

## Deferred from: resume of spec-2-14-retire-package-admission-allowlists.md (2026-11-19)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-retire-package-admission-allowlists.md`
  summary: Retire the Builds `HexalithPartiesSdk42CatalogView`, so Parties and its package-mode dependency images resolve the .NET 11 default view (EventStore 5.2.x, Tenants 8.0.x, Memories 4.0.x). Then release Builds, adopt it in Platform by version bump and repin Parties. This proves the allowlist slice's AC1 and matrix row 5 live.
  evidence: `artifacts/story-2-14-package-admission/runtime-digest-probe/README.md`. The net11 catalog builder and the net10 released images compute 8 different operation digests (the `JsonSchemaExporter` `contentEncoding` change), which produces HXR021. The same view gives the attached suite `Hexalith.EventStore.Testing` 4.2.0 (CS1061). The owner chose this route over a per-owner runtime reader. It follows the 2.14 lock-file slice, because Platform's package byte tables cover only EventStore 4.2.0 and older.

## Deferred from: scope split of /bmad-build 2.14 (2026-11-19)

- source_spec: none
  summary: Story 2.14 view slice — retire the Builds `HexalithPartiesSdk42CatalogView`, release Builds, adopt it in Platform by version bump, repin Parties and prove the allowlist slice's AC1 and matrix row 5 live (the HXR021 and CS1061 fix).
  evidence: At the 2026-11-19 multi-goal check the owner chose "Split: repair first". This run takes audit action 1 (reconcile the five dependency revisions; tuple CI green on one commit). The view retirement follows on that green baseline.

## Deferred from: planning of spec-2-14-reconcile-the-five-dependency-revisions.md (2026-11-19)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-reconcile-the-five-dependency-revisions.md`
  summary: Keep `/pushall` submodule syncs from redrifting Platform's tuple bindings. It moves owner and Builds gitlinks to upstream main without refreshing `eng/current-tuple-source.json` or the Builds pins, so main's tuple CI turns red until the next reconciliation.
  evidence: That is how `707cf901` broke `read_selection`. At planning the owner chose "out of scope, log it" over a `/pushall` change. A binding refresh still cannot fix a Builds gitlink on an unreleased commit.

## Deferred from: code review of spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md (2026-11-22)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Add a control for `verify-published.py`'s signed public byte comparison (VG2).
  evidence: `--skip-duplicate` makes `eng/test-extension-release/verify-published.py:36-39` the only barrier when a version already exists. It is module-level network code that no publisher control imports, so narrowing the comparison would pass all 37 controls. A testable comparison function with refusal cases for changed nonsignature bodies would settle it.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Add a control for the CSV-encoded protection `--mount` spec (VG3+BH6).
  evidence: `provision-fixture-protection.py:85-90` CSV-encodes `source=<certs>`, but nothing parses the generated argument for a path with `,` or `"`. A regression fails closed at the post-create bind readback. The fix pulls the mount builder out of `create_container` (`lineterminator=''` would also replace `removesuffix`).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-2-compose-the-eventstore-host-with-enrolled-extension-packages.md`
  summary: Record the source-mode composed host's server project in `selected-closure.json` (AA9+ECH5; joins the Story 3.9 identity entry above).
  evidence: `PlatformRoutingCatalogBootstrap.DescribeHost` (`:136`) records `seedArtifact` only in package mode. A source-mode `composed-project` omits the mapped EventStore server project that supplies its settings. Source mode never recorded it.
  status: resolved
  resolution: 2026-11-24. The selected closure serializer records the underlying server project and its hash in both source and package compositions.

## Deferred from the signed adoption review for story 3.3 (2026-11-22)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Add explicit published operation policy assertions to the Tenants pack-and-consume gate.
  evidence: The existing tool checks the approved route inventory and recomputes the package's operation digests. A changed eligibility value accompanied by its matching digest can still pass this gate. The adopted 8.0.4 inventory was independently verified through the signed runtime.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-3-generate-the-run-scoped-routing-catalog.md`
  summary: Require the complete compiled Tenants catalog test inventory in the owner workflows.
  evidence: The existing source and published-SDK jobs require at least one and two cases. Those floors permit a discovery regression to omit part of the six-case inventory verified in this story.

## Deferred from: code review of spec-3-3-generate-the-run-scoped-routing-catalog.md (2026-11-23)

- **Hosted catalog activation on the adopted tuple (medium).** The only hosted ordinary `platform-package` receipt (Parties run 45020272316) binds Builds 6.5.1 and Tenants 8.0.2, root `161e404d…`, which predates the UI-only audit policy. The adopted Builds 6.6.2 / Tenants 8.0.4 root `5b974248…` has only local serving-host readbacks; its hosted Platform tuple suites record no descriptor. Owner reason: the composition mechanism is unchanged between the tuples. Confirm it on the next Parties CI that adopts a Platform release carrying the adopted tuple: the descriptor names the run's catalog instance, every participant serves the committed root, and cleanup is empty.

## Deferred from the Story 4.5 follow-up review (2026-11-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Add consumer-specific URL validation to hosted chart configuration (medium).
  evidence: The existing generic chart accepts a relative Clock endpoint and allows a Redis endpoint parameter for OIDC or Google HTTP inputs. The approved reference fixtures use validated endpoints with the appropriate protocols.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Exclude custom MSBuild build and intermediate output roots from historical source inventory (medium).
  evidence: A synthetic sibling project uses `BaseOutputPath=generated/` and its built DLL enters the old source collector. The approved project closure uses conventional project-root output directories.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Evaluate historical project references with their effective MSBuild properties (medium).
  evidence: A synthetic reference with `AdditionalProperties` compiles an alternate source while the standalone source collector records the default file.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Record active MSBuild imports regardless of file extension (medium).
  evidence: A synthetic project preprocesses an active `custom.xml` import. The historical collector's extension filter omits it.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Inventory the historical native probe's separately configured hosted owner checkouts (medium).
  evidence: The historical collector records nested owner manifests. The hosted mapping checks the four actual separate clones against the approved revisions and manifest hashes during graph generation.

## Deferred from: code review of spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md (2026-11-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Approve and requalify the current hosted source projection, which adds an EventStore ACL caller (medium).
  status: resolved
  resolution: The owner approved the projection on 2026-11-23. Platform `7cafc71b` adopts graph `4a1441cd…`, and the isolated 1.19.2 run at `69e1ad2e` passed (record `a8a65dec…`).
  evidence: The 1.19.2 qualification uses the frozen Story 1.17 graph (`dapr_candidate.py:114-119`). `evidence/4-5/dapr-1.19.2-graph-parity/comparison.json` shows that current owner sources add `conversations-api` as an EventStore ACL caller for three Conversations operations. A hosted deployment from the frozen graph would deny them. This needs a fresh hosted source approval and a 1.19.2 requalification. It was disclosed in the README and the 4.9 notes but had no ledger entry.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Make the broader local composition regression run past the EventStore routing-catalog NU1010 errors (medium).
  evidence: `PlatformAppModelTests.GraphHasSevenDeclaredServersAndNoOptionalOrLegacyHosts` fails on the same five EventStore NU1010 errors (missing central package versions) before and after the 4.5 change (`evidence/4-5/review6-native-and-composition-20261123T081644Z/local-composition-regressions-02.log`). Until it runs, it cannot guard local composition behavior. Resolving it likely settles the Story 3.2 W2 entry (generated `PackageVersion Update` versus central items).
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: Name one current qualification record in the Story 4.9 handoff (low).
  status: resolved
  resolution: The 4.9 handoff now names record `a8a65dec…` as the single current result and marks earlier 1.19.2 records superseded.
  evidence: `spec-4-9-…md:80` calls attempt 04 (`8db32b54…`, archive `1fe72977…`) the final record, and `:83` names the review-6 run (`a7b981c7…`, archive `885610ad…`). Blank lines also split the bullet list. Mark attempt 04 as superseded for the application archive.
- source_spec: `_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md`
  summary: List the shared control-plane upgrade and persistent Scheduler storage among the open gates in the Story 4.9 handoff (low).
  status: resolved
  resolution: The 4.9 handoff now lists both among its open gates.
  evidence: The 4.5 README leaves both to their environment gates, and the fixture used in-memory Scheduler storage with standalone placement. The 4.9 open-gate list at `spec-4-9-…md:81` names neither.

## Deferred from the resumed Story 4.6 review

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Align signed release change classifications with the intake producer in Story 4.8.
  status: resolved
  resolution: Story 4.8 maps `none` to `unchanged`, `additive` to `compatible` and `breaking` to `breaking` at the release-record handoff in `docs/contracts/module-intake-v1.md`.
  evidence: The release enum uses `compatible` and `unchanged` while module-manifest v2 and intake use `additive` and `none`. The producer and reader need a shared vocabulary and a decision on the earlier wire values.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Bind staging qualification issuance to a passing attempt in the issuer eligibility rules.
  evidence: The shared issuer validator accepts `in-progress` and `working` for either environment. The architecture requires passing staging evidence and permits issuance before production rollout.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Validate ordinary attempt entry and phase timing when the lifecycle rules are integrated.
  evidence: The existing entry codec allows an ordinary lifetime different from the pre-mutation bound. The phase transition checks deadline plus grace only when the lifetime changes. A first rollout deadline can also precede the recorded first mutation.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Support a first covered disaster-recovery entry after its outage-derived notification deadline.
  evidence: The common attempt codec requires maximum lifetime to follow entry. The spine's covered DR deadline is outage plus four hours and can already have elapsed at entry. Recovery must still be recorded and notify.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Define the signed expiry of a temporary G1 synthetic admission grant.
  evidence: The closed Administrator payload has no expiry field. The production entry-gate contract requires a signed expiry no later than G2, with revocation and a subsequent denial check.

## Deferred from: code review of spec-4-6-encode-release-attempt-qualification-and-administrator-records.md (2026-11-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-6-encode-release-attempt-qualification-and-administrator-records.md`
  summary: Define v2 admission closure after takeover or epoch advance in the Builds record contract and production lifecycle.
  evidence: `ValidatePromotionDecision` closure requires the admitted attempt's record ID and writer, an `executor` key, and a terminal epoch equal to the current epoch. A fenced takeover successor, a recovery-executor DR successor, or a lock re-acquisition after the terminal write therefore leaves the decision reserved with no valid closing action. `ValidateAttempt` requires only the v2 schema of a v2 successor, not its `stagingEvidence`. Policy v2 item 4 expects takeover or terminal reconciliation to resolve the reservation. The Builds README states the current constraint at `ReleaseRecords.md:103`.
  reason: Story 4.7 keeps closure fail-closed. Follow-up belongs to the Builds record contract and the production store, admission and rollout integration in Stories 6.9, 6.14 and 6.16. Resolve and qualify this path before v2 activation.

## Deferred from Story 4.7 review

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Prove production lifecycle serialization through the staging decision CAS.
  evidence: A production revision can race after the final production ETag read because only the staging head participates in the CAS. The production evaluator and its authorized writers must preserve the relevant production authority through commit or reconciliation. The production lifecycle stories own that integration.
  reason: The production lifecycle must coordinate its own writes through the staging decision commit. Story 6.9 provisions the production store and its decision principal.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Evaluate detection of unauthorized changes by a principal with direct head write access.
  evidence: The library verifies record signatures independently. The bucket is responsible for the integrity of the mutable head under scoped access, and the library writes verified transitions. A principal bypassing the library can submit a conditional write with edited indexes. Authenticating head history or mediating direct writer access requires a separate protocol.
  reason: Authenticating head history or mediating raw writes requires a separate design and a migration plan for existing heads.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Bind tuple CI to the published Builds Tooling release containing the v2 release-record API.
  evidence: The immutable v6.6.2 release resolves to Builds revision `2d9ef8b454ff897daca0149f3549844f584b634a`. The existing tuple preflight compares that revision to the recorded `4adecfe2af4758aa66039a1221de20774ca56e87` gitlink and refuses a mismatch. The reviewed AttemptStore tests passed against published 6.7.0 at `763fc0e937413cb44e533391e573c43640263b40`. The 6.7.0 catalog differs from the pinned source catalog, so the Platform tuple requires its own adoption.
  reason: Adopting Builds 6.7.0 requires a separate Platform tuple update and catalog qualification.

## Deferred from: code review of spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md (2026-11-23)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Production reservation and closure check the production ETag before the staging write rather than atomically at commit.
  evidence: `AttemptStore.CommitAsync` (`src/Hexalith.Platform.AttemptStore/AttemptStore.cs:161-168`) rereads the production head ETag after archiving and before the staging `If-Match` PUT. A production change in that interval is not detected. The signed epoch binding makes the lost race fail closed: the reservation stays bound to the superseded attempt.
  reason: Same item as "Prove production lifecycle serialization through the staging decision CAS" above. Object storage has no multi-object conditional write, so the production lifecycle stories own the serialization proof.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Tuple CI cannot compile the AttemptStore projects on the pinned Builds 6.6.2.
  evidence: The v2 record API (`ReleaseRecordVersion`, `StagingEvidenceBinding`) is absent at 6.6.2 revision `2d9ef8b4`. The slnx now contains the store, so the whole `run_tuple_ci.py --suite current42` build fails on 6.6.2. Re-pinning the gitlink to 6.6.2 therefore no longer restores the 380 Composition cases. The AttemptStore group is the first profile group outside Composition.Tests, so the first hosted tuple run will exercise the runner's non-Composition test path (`eng/run_tuple_ci.py:457-461`).
  reason: Extends "Bind tuple CI to the published Builds Tooling release containing the v2 release-record API" above. Adopting Builds 6.7.0 resolves both.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Record the expiry and renewal owner of the staging writer and reader application keys.
  evidence: `evidence/story-4-7/scaleway-staging-store.md` names both applications but no key expiry. Epic 4 requires a renewal owner for every expiring credential. Unverified; it would be medium if the keys expire without an owner.
  reason: Settle it by reading each key's `expires_at` from the Scaleway IAM API (no secret values). Name a renewal owner if one is set.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Provision the production-decision principal for v2 decision actions and prove its denials.
  evidence: `ApplyDecisionAsync` (`src/Hexalith.Platform.AttemptStore/AttemptStore.Decisions.cs:55`) reads the production head and records and writes the staging head through one `IAttemptObjectStore`. The provisioned staging writer is denied the production prefix and the reader cannot write, so `reserve-admission`, `complete` and `release-reservation` cannot run against the hosted bucket.
  reason: Administrator decision 2026-11-23 (code review D2): document the single-bucket topology in the attempt-store contract now; Story 6.9 provisions this principal with the production instance. V2 cannot activate before then.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Qualify recovery of stop signing context by stop producers and Administrator consumers.
  evidence: The store retains the latest signed stop and its predecessor chain. The public state exposes the active stop and sequence number. After clearance or a restart, producers need the exact signed predecessor for the next set, and the Administrator needs every outstanding cause for the next clearance.
  reason: Monitor and lifecycle callers own receipt custody and restart behavior. Decide how they recover verified signing context when they integrate with the store.

## Deferred from: code review of spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md (2026-11-24)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-7-provide-the-staging-attempt-lock-and-promotion-stop-store.md`
  summary: Verify the tuple runner's AttemptStore collector, output-snapshot and Tooling-identity wiring on its first non-audit run.
  evidence: `eng/run_tuple_ci.py:431-461` measures the AttemptStore collector, snapshots its outputs and compares its `Hexalith.Builds.Tooling.dll` copy with the lock-verified archive member, and refuses unconfigured non-Composition projects. Python tests reach `run_tuple_ci.main()` only with `--audit-only`, which returns before this code, so deleting the identity block or the snapshot append leaves every test green.
  reason: The non-audit path first runs in the hosted tuple workflow, which the Builds 6.7.0 adoption deferral blocks. On that run, check `buildsArtifactIdentities.attemptStore` and `attemptStoreTestOutputs.unchanged: true` in `tuple-ci-result.json`.

## Deferred from Story 4.8

### DW-29: Attest released module OCI image indexes from the pinned reusable Builds workflow on GitHub-hosted runners

origin: Story 4.8 initial intake, 2026-11-24
location: Hexalith.Builds/.github/workflows/domain-release.yml
source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
owner: Hexalith.Builds
reason: The four seeded releases have no recorded attestation identity and the Platform intake refuses their images. Emit GitHub build provenance for the released index digest and preserve the caller and pinned signer identity.
status: done 2026-11-29
resolution: The pinned reusable Builds workflow at `29923b011061347e7f61ece16d59095889bde91a` signed the EventStore 5.7.1 OCI index on a GitHub-hosted runner. The live admission receipt verifies the signer URI and commit. [Admission evidence](evidence/story-4-8/admission.md#eventstore-live-verification).

### DW-30: Adopt Builds image attestation in the EventStore release workflow

origin: Story 4.8 initial intake, 2026-11-24
location: Hexalith.EventStore/.github/workflows/release.yml
source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
owner: Hexalith.EventStore
reason: After Builds supplies the reusable workflow, publish an attested release and record the protected caller ref, pinned Builds workflow commit, and release evidence for Platform intake. Prove admission of each released index digest.
status: done 2026-11-29
resolution: EventStore 5.7.1 called the pinned Builds workflow from `.github/workflows/release.yml@refs/heads/main`. Platform admitted its released index `sha256:53640586700a83a667faac4c43b6fd52f52fe30cdd38f91defc9e43bc6642088` and refused all four altered identity controls. [Admission evidence](evidence/story-4-8/admission.md#eventstore-live-verification).

### DW-31: Adopt Builds image attestation in the Memories release workflow

origin: Story 4.8 initial intake, 2026-11-24
location: Hexalith.Memories/.github/workflows/release.yml
source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
owner: Hexalith.Memories
evidence: After Builds supplies the reusable workflow, publish an attested release and record the protected caller ref, pinned Builds workflow commit, and release evidence for Platform intake. Prove admission of each released index digest.
reason: All five Memories 4.1.5 indexes returned `attestation-missing` and HTTP 404 for public build provenance. The append-only 4.1.5 entry retains `attestation: null`, so Story 4.12 requires publishing a newer attested Memories release, appending it to the intake and admitting each released index. [Admission evidence](evidence/story-4-8/admission.md#unattested-release-verification).
status: open

### DW-32: Adopt Builds image attestation in the Parties release workflow

origin: Story 4.8 initial intake, 2026-11-24
location: Hexalith.Parties/.github/workflows/release.yml
source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
owner: Hexalith.Parties
evidence: After Builds supplies the reusable workflow, publish an attested release and record the protected caller ref, pinned Builds workflow commit, and release evidence for Platform intake. Prove admission of each released index digest.
reason: All three Parties 4.0.3 indexes returned `attestation-missing` and HTTP 404 for public build provenance. The append-only 4.0.3 entry retains `attestation: null`, so Story 4.12 requires publishing a newer attested Parties release, appending it to the intake and admitting each released index. [Admission evidence](evidence/story-4-8/admission.md#unattested-release-verification).
status: open

### DW-33: Adopt Builds image attestation in the Tenants release workflow

origin: Story 4.8 initial intake, 2026-11-24
location: Hexalith.Tenants/.github/workflows/release.yml
source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
owner: Hexalith.Tenants
evidence: After Builds supplies the reusable workflow, publish an attested release and record the protected caller ref, pinned Builds workflow commit, and release evidence for Platform intake. Prove admission of each released index digest.
reason: Both Tenants 8.1.1 indexes returned `attestation-missing` and HTTP 404 for public build provenance. The append-only 8.1.1 entry retains `attestation: null`, so Story 4.12 requires publishing a newer attested Tenants release, appending it to the intake and admitting each released index. [Admission evidence](evidence/story-4-8/admission.md#unattested-release-verification).
status: open

- source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest.md`
  summary: Bind the owner release commit and published module artifact inventory in owner release evidence.
  evidence: The Platform intake resolver hashes an approved commit's declaration, published NuGet bytes and OCI indexes at the supplied coordinates. Canonical manifest review currently establishes that those coordinates belong to the same owner release.

## Deferred from: planning of spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md (2026-11-24)

- source_spec: `_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`
  owner: Hexalith.EventStore, Hexalith.Parties, Hexalith.Tenants, Hexalith.Memories, Hexalith.Conversations
  summary: Stop requiring declared symmetric JWT signing keys in hosted environments, which AD-24 limits to Development or break-glass use.
  evidence: AD-24 (`references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md:335`) says the symmetric JWT signing key is never a production secret, and staging runs the same template. The v2 declarations still list signing keys: EventStore `gateway-jwt-signing-key` (`references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json:492`), Parties `domain-jwt-signing-key` (`references/Hexalith.Parties/module/hexalith.module-manifest.v2.json:364`), Tenants `api-signing-key`, `api-eventstore-signing-key` and `domain-jwt-signing-key` (`references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json:448`, `:456`, `:460`), Memories `server-jwt-signing-key` (`references/Hexalith.Memories/module/hexalith.module-manifest.v2.json:715`) and Conversations `domain-jwt-signing-key` (`references/Hexalith.Conversations/module/hexalith.module-manifest.v2.json:545`). The Story 4.9 secret contract cannot list them for staging or production without breaking AD-24. It cannot omit them while hosts still read them.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`
  owner: Hexalith.EventStore, Hexalith.Parties, Hexalith.Projects
  summary: Declare each hosted app's `DAPR_API_TOKEN` secret.
  evidence: AD-24 (`references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md:335`) requires the contract to inventory every app's `DAPR_API_TOKEN` and `APP_API_TOKEN`. Memories, Tenants and Conversations declare one (`references/Hexalith.Memories/module/hexalith.module-manifest.v2.json:724`, `references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json:469`, `references/Hexalith.Conversations/module/hexalith.module-manifest.v2.json:558`). EventStore (`references/Hexalith.EventStore/module/hexalith.module-manifest.v2.json:486`), Parties (`references/Hexalith.Parties/module/hexalith.module-manifest.v2.json:362`) and Projects (`references/Hexalith.Projects/module/hexalith.module-manifest.v2.json:137`) declare none.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`
  owner: Hexalith.Platform (declaration semantics), Hexalith.Builds (schema)
  summary: Extend declared secrets with the per-secret facts that the AD-24 contract inventories.
  evidence: The Builds `secret` definition (`references/Hexalith.Builds/schemas/hexalith.module-manifest.v2.json:693`) carries only a name and a configuration key. `dynamicSecretNamespace` (`:709`) adds only the owner. AD-24 (`references/Hexalith.EventStore/_bmad-output/planning-artifacts/architecture.md:335`) inventories the consumer app and dependent component, map keys, retrieval lifecycle, cache bound and rotation unit. Platform can assign policy paths, generations and scopes, but it cannot infer which server reads a secret or how the secret rotates. Related: `deferred-work.md:1072`, where module-scoped configuration inputs reach every server.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-9-ratify-the-hosted-runtime-and-identity-event-contracts.md`
  owner: Hexalith.EventStore, Hexalith.Platform
  summary: Generate the hosted routing catalog for a named non-Development profile.
  evidence: Platform's catalog builder passes the literal `"Development"` profile (`src/Hexalith.Platform.CatalogBuilder/Program.cs:158`) and binds idempotency only through `DevelopmentIdempotencyBindings` (`:110`, `:112`). That EventStore binder hard-codes `development-v1` key references, `secretstore` and `eventstore-idempotency-ring` (`references/Hexalith.EventStore/src/Hexalith.EventStore.Client/Routing/DevelopmentIdempotencyBindings.cs:6`, `:30-31`). Story 4.9's `deploy/dapr/eventstore-routing-catalog.json` needs an EventStore binder for hosted key references and a Platform profile and output parameter. It then needs the 4.15 key-ring names and the 4.16 namespace and trust domain.

## Deferred from: planning of spec-3-4-generate-the-local-realm-from-the-realm-contract.md (2026-11-24)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.Platform, Hexalith.Builds
  summary: Validate local-realm tokens in the default file-entry composition and the Builds runner and CI path instead of the per-run HS256 key.
  evidence: The maintainer limited Story 3.4 to the generator and the Works preview. `local-profile.json` still selects HS256 with issuer `hexalith-g4-runner`. `PlatformAppModel.ComposeRun` (`src/Hexalith.Platform.Composition/PlatformAppModel.cs:86-100`) binds the runner key into ten servers and the qualification proofs. Builds `CompositionTokenFactory` mints HS256 tokens. Planned with Story 3.6.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.Works
  summary: Obtain Works parity-test tokens from the generated local realm instead of the removed preview HS256 key.
  evidence: `WorksAppHostSmokeHarness.cs` passes `--Works:Authentication:DevSigningKey` and, like `WorksPlatformProofRequests.cs`, `WorksHostTestAuthentication.cs` and `WorksSdkProtectedHttpTests.cs`, self-mints HS256 ui, agent and service tokens. Works CI keeps its own Platform pin until it adopts the realm's per-surface clients (Story 3.5).

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.EventStore
  summary: Publish the realm-contract claim names and semantics that Platform's realm contract v1 cites.
  evidence: The claims exist only as EventStore 5.4.0 code constants (`RouteCatalogSurfacePolicy.ClaimType`, `AdminTenantAuthorizationFilter`, `EventStoreClaimsTransformation`, `EventStoreWorkloadAuthenticationDefaults`). The External Prerequisites Register requires EventStore to own them before the staging realm (Story 4.19).

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.Platform, Hexalith.Works
  summary: Qualify the legacy cross-repository Works parity verifier against a Works fixture that obtains realm-issued tokens.
  evidence: Platform's `eng/verify_works_host.py` runs the external Works recovery fixture against the current file AppHost. The fixture still self-signs HS256 tokens. Story 3.4's Platform-owned live test exercises the real preview with realm credentials. The cross-repository verifier depends on the deferred Works test adoption.

## Deferred from: code review of spec-3-4-generate-the-local-realm-from-the-realm-contract.md (2026-11-24)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.Platform
  summary: Keep the Works preview's default synthetic tenant across retained recompositions, so data written under it stays readable.
  evidence: Without `Platform:Works:SyntheticTenantId`, `WorksPreviewModel.Compose` allocates `works-preview-<guid>` (`src/Hexalith.Platform.Composition/WorksPreviewModel.cs:105-106`), and only the disposable workspace import and the Keycloak environment record it. The bound Works grant admits only that tenant, so a later composition over the retained development-catalog profile cannot read its streams. Story 3.4 review left a patch to log the allocated tenant. The maintainer deferred persistence, or requiring the setting, to Story 3.5, which owns the local synthetic tenant.

## Deferred from: code review of spec-3-4-generate-the-local-realm-from-the-realm-contract.md (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-4-generate-the-local-realm-from-the-realm-contract.md`
  owner: Hexalith.Platform
  summary: Carry distinct local and staging realm names in the shared contract’s instance inputs.
  evidence: The v1 schema fixes the realm name to `hexalith-local` (`docs/contracts/schemas/hexalith.realm-contract.v1.json:9`), which Story 3.4 approved for the local instance. Story 4.19 owns the staging instance on shared Keycloak. Preserve the local name and resolve how the shared contract accepts the staging name before generating the hosted realm.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.Builds
  summary: Story 3.5 Builds slice — run `once-per-environment-creation` tasks when a run-owned environment is created, write the task invocation file (`HEXALITH_TASK_INVOCATION_PATH`: syntheticTenantId, gatewayUrl, commandTenant, headers) with an operator authority, report the task in `startupTasks`, and flag synthetic runner tokens with `eventstore:synthetic`.
  evidence: Split from Story 3.5 on 2026-11-25 (maintainer chose "Tenants slice first"). `CompositionStartupTasks.Select` (Builds `CompositionStartupTasks.cs:79`) runs only `per-start-verify` and passes tasks only `HEXALITH_G4_RUN_ID`; `CompositionTokenFactory.cs:15-70` mints no synthetic claim.
  relay: EventStore 5.6.0 admits the internal `create-synthetic-tenant` route only from a service-surface workload (`RouteCatalogEligibilityBehavior.cs:46`). An operator token sent straight to `POST /api/v1/commands` gets 403, and the task exits 3. The invocation's `gatewayUrl` must point at a runner relay that does three things. It forwards the exact command and the bound operator principal to `POST /api/v1/commands/bound/workload`, with a workload assertion, a signed command proof and the operator's `tenants:create` JWT. It polls the regular status endpoint with `X-Hexalith-Scope: platform:tenants` and a separately scoped `tenants:read` operator JWT. It serves both of those calls behind the task's single `headers` set. The contract is Tenants `docs/synthetic-tenant-task.md`, and Platform's bootstrap transport (`PlatformNativeTestPreparation.cs:149`) shows both transports.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.EventStore
  summary: Story 3.5 EventStore slice — publish the `eventstore:synthetic` claim constant (value "true"), documented as never granting admission, so realm and runner tokens can flag synthetic actor and workload clients.
  evidence: Split from Story 3.5 on 2026-11-25; the maintainer chose the EventStore-owned claim. EventStore v5.4.0-25 defines no synthetic claim, marker or attestation, and Platform's realm contract requires its claim set to equal EventStore's (`PlatformRealmContract.cs:20-31,161-164`).

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.Platform
  summary: Story 3.5 Platform slice — feed the run's `isolation.syntheticTenantId` into the realm instance, add synthetic actor (per surface class) and workload clients carrying `eventstore:synthetic` with one synthetic-tenant grant and no admin or cross-tenant grant, replace `PlatformNativeTestPreparation`'s per-run admin `CreateTenant` with the Tenants task, persist the identifier for retained local profiles (closes the Works preview item above), and supply the identifier to module workloads for exclusion.
  evidence: Split from Story 3.5 on 2026-11-25. Depends on the Tenants, Builds and EventStore slices. Today only the Works preview feeds `syntheticTenantSlot` (`WorksPreviewModel.cs:105-114`), and `PlatformNativeTestPreparation.cs:132-168` creates the tenant per run with a global-admin token.

## Deferred from: planning of spec-3-6-run-all-seven-mvp-modules-together-locally.md (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Projects
  summary: Story 3.6 Projects slice: adopt Platform (direct `references/Hexalith.Platform`, fallback removal), resolve the `conversations` dependency so the seven-module closure resolves, and release a version Platform can pin.
  evidence: Split from Story 3.6 on 2026-11-25; the maintainer chose "Folders first". The Projects manifest (`references/Hexalith.Projects/module/hexalith.module-manifest.v2.json:16-23`) depends on eventstore, tenants, parties, conversations, folders and memories. Builds `CompositionDeclarationClosure` refuses an owner whose declaration is unavailable, and Conversations is not one of the seven MVP modules. `Hexalith.Projects.Server.csproj` references Hexalith.Conversations, so the maintainer must decide whether to drop the dependency, make it optional or include Conversations.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Builds
  summary: Story 3.6 Builds slice: select the complete environment (every adopted MVP owner, not only eventstore, tenants and memories) from one command, build the run-scoped McpCli in that environment, and release a version Platform pins.
  evidence: Split from Story 3.6 on 2026-11-25. `CompositionDeclarationClosure.cs:134,286-293` hard-codes the base owners. `PlatformManifestCommand.cs:121-125` builds McpCli only when the active module is `mcpcli` in Source mode. Deadline resolution (`CompositionStartupDeadlineResolver.cs:24-49`), readiness, recorded duration (`CompositionEngine.cs:1907`, `readiness.json`) and unready-resource naming (Story 1.8) already exist. The `HXI010` ready message prints the deadline but not the duration.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Story 3.6 Platform slice: enroll Parties, Folders, Projects and McpCli from their declarations, load Folders' extension package into the composed `eventstore` host, validate local-realm tokens in the default composition and runner, and prove all seven modules ready within the effective deadline with the duration recorded.
  evidence: Split from Story 3.6 on 2026-11-25. Depends on the Folders, Projects and Builds slices. Hard-coded lists: `PlatformServerBindings.cs:11-34`, `local-profile.json` (no folders, projects or mcpcli keys), `PlatformAppModel.cs:87,421-442`, `PlatformCatalogContractBinding.cs:12-19`, `PlatformRoutingCatalogBootstrap.cs:79-89,123-124,167`, `OwnerPackageLock.cs:43` and `eng/module-intake.json`. Package-mode snapshots exist only for eventstore, tenants and memories. Parties' adapters load only through the Development bootstrap, not through `runtime.eventStoreExtensions`. The local-realm adoption is the Story 3.4 deferral above. Whether it stays here or moves to Story 3.7 is open.

## Deferred from: code review of spec-9-1-decide-the-shared-infrastructure-currency-policy.md (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: Repair the further constraint losses from the fa293aa9 regeneration of `epic-9-context.md` (medium).
  evidence: The story's own commit rewrote the context. The earlier entries under [Story 9.1 review (2026-11-16)](#deferred-from-story-91-review-2026-11-16) cover the staging rehearsal, deputy ingress, recovery timing and rollback-set findings. The regeneration also dropped `--rollback-on-failure` from the forbidden-rollback list and the "Story 9.5 currently lists only 'the deputy cannot approve'" gap note. The currency bullet (line 24) omits the weekly trigger and says "Story 9.1 decides…" rather than linking `docs/contracts/shared-infrastructure-currency-policy-v1.md`. The fix edits an agent-context file, so the review routes it to deferred work.

## Deferred from the Story 3.5 Tenants adoption review (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Bind Tenants task completion to the submitted command correlation ID.
  evidence: The released task accepts any nonempty response correlation. The EventStore request contract defaults correlation to the sent message ID and can return a distinct execution ID for status polling. Cover a mismatched acknowledgement and matching but unrelated status.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Exercise credential confinement in the Tenants task across proxies and redirects.
  evidence: The opener inherits proxy settings. Removing `NoRedirects` still passes all eight released task cases because the 307 POST fixture is refused by urllib by default. Use a redirect status the default client follows and check that the recipient receives no request.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Harden Tenants task status polling and invocation URL validation in the owner release.
  evidence: A polling 429 immediately exits 1 after submission. A polling 401 or 403 exits 1 although the owner contract documents exit 3 for authorization refusal. Empty query or fragment delimiters survive URL validation and alter the appended command path.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Exercise audit and singleton-index replay for the new pre-creation synthetic rejection.
  evidence: Tenants recognizes `SyntheticTenantIdInvalidRejection` during pre-creation replay and audit certification. The release tests exercise other initial rejection kinds and legacy histories that begin with tenant creation.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Verify the released operator executable before the Builds runner launches it.
  evidence: Platform composition checks existence and required tuple CI compares the release bytes and mode. The later Builds slice owns execution and must preserve that identity at launch.

### DW-34: Reconcile EventStore and Memories intake selections with the deployment candidate

origin: Story 3.5 intake reconciliation deferral
location: eng/module-intake.json
source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
reason: `eng/module-intake.json` continues to select EventStore 5.4.0 and Memories 4.1.0. The composition catalog binds 5.6.0 and 4.1.1. The pre-existing intake and package selection difference needs deployment qualification.
status: done 2026-11-29
resolution: The current intake selects EventStore 5.7.1, Tenants 8.1.1, Memories 4.1.5 and Parties 4.0.3. All 17 locked packages for those owners match the current intake versions and exact NuGet package bytes. [Intake evidence](evidence/story-4-8/admission.md#hexalith-release-intake-and-admission-2026-11-29).

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Require positive G-1 native test execution and document its exact image prerequisites.
  evidence: The probe accepts `-failSkips` with zero tests selected and emits no native execution counts. Its documented invocation uses `docker create --pull never` with locally cached digest-pinned images.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Preserve G-1 fixture cleanup and the original failure on cancellation.
  evidence: Default SIGTERM bypasses the Python `finally` block. A cleanup exception raised in that block replaces a qualification failure when both occur.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Restore the explicit per-call server authorization requirement in the Epic 3 context.
  evidence: The earlier generated `epic-3-context.md` rewrite removed the sentence requiring the server to verify identity, surface and permissions for each call.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  summary: Run the existing malformed-manifest Works preview controls in required tuple CI.
  evidence: `PreviewRefusesInvalidOwnerManifest` exercises the Story 3.4 schema validation boundary. The required composition selectors omit it and the separate provenance tests compare file identity.

## Deferred from: code review of spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.Tenants
  summary: Let `CreateTenant` create an ID whose stream holds only rejection events (medium, pre-existing).
  evidence: `TenantAggregate.Handle(CreateTenant)` tests `state is not null` (`TenantAggregate.cs:36`), and `TenantState` applies every rejection kind. After any rejected command on a never-created stream, an admin `CreateTenant` returns `TenantAlreadyExistsRejection`. Examples are a non-admin `CreateTenant` or `CreateSyntheticTenant`, or an `UpdateTenant` on a missing tenant. `CreateSyntheticTenant` already tests `TenantId.Length > 0` and has a test that follows a rejected attempt.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.Builds
  summary: Validate a package declaration's task executable against its declaration snapshot root, not the consumer repository root (medium).
  evidence: `ManifestPathValidator.FindRepositoryRoot` (`ManifestPathValidator.cs:23`) walks from `Declarations/tenants.json` up to the Platform `.git` root. `CompositionDeclarationClosure` resolves the executable under `Declarations/`. Platform therefore commits a root symlink, `module/tasks/create-synthetic-tenant.py`, and the test fixtures write a `Hexalith.Builds.slnx` marker. Each further owner task needs another root alias, and two owners that declare the same relative task path cannot both be satisfied.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-5-provide-the-synthetic-tenant-in-local-and-ci-environments.md`
  owner: Hexalith.Tenants
  summary: Report a malformed gateway `rejectionType` in the synthetic tenant task (low). Include it in the task-hardening release above.
  evidence: `report_rejection` returns 1 for a truthy non-string `rejectionType` without printing anything (`create-synthetic-tenant.py:84-86`). The fix changes the released task bytes, so it waits for the owner release that hardens status polling.

## Deferred from: code review of spec-3-6-run-all-seven-mvp-modules-together-locally.md (2026-11-25)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Keep the Folders workers' `tenants.events` and `folders.events` subscriptions and their dotted dead-letter topics when Platform composes Folders (medium).
  evidence: The Folders v2 manifest declares only the domain `tenants.events` subscription and the `memories-events` publisher. Builds 6.7.0's v2 topic inventory cannot name `deadletter.tenants.events` or `deadletter.folders.events`, so the workers keep code-owned subscriptions on the isolated `worker-inbound-events` role (`Folders:Workers:PubSubName`). The Platform slice must bind that role and confirm these deliveries reach the workers.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Record which production gateway image loads Folders' idempotency adapters and its `EventStore:Extensions` entry (folders, major 1) (medium).
  evidence: Folders stopped building its `eventstore` image. Its production fragment (`deploy/dapr/production/sidecar-config-bindings.yaml`) configures the `hexalith-eventstore` deployment but never names its image (`service-images.yaml` binds only server, workers and ui). A production gateway without `Hexalith.Folders.EventStoreExtensions` and that extension entry registers no Folders adapters. Settle it with the production composition of the Platform host.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Keep `builds-execution-sha` in step with the pinned `prepare-domain-release` action when Dependabot bumps it (medium).
  evidence: A 2026-11-20 Dependabot bump moved `.github/workflows/release.yml`'s action ref to Builds v6.1.0 but left `builds-execution-sha`, `HEXALITH_BUILDS_EXECUTION_SHA`, `scripts/validate-publication-preflight.sh` and `scripts/tests/test_ci_cd_tooling.py` at v4.48.2. The action refuses the mismatch, so release run 45723655711 failed before NuGet login. Fix `20f5cf01` realigned the four pins by hand. The next bump repeats the failure unless CI checks that the pins match or the bump updates them together.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Stop `OperationalStatusPersistenceTests.IndependentWritersForTheSameDeliveryConvergeWithoutDoubleAdvance` from failing when both concurrent writers lose the race (low, pre-existing).
  evidence: In CI run 45774604639 (first attempt), both writers returned `Indeterminate` with `operational_store_unavailable`, so `outcomes.ShouldContain(result => result.IsSuccess)` failed (`OperationalStatusPersistenceTests.cs:59`). The commit under test changed no .NET code, and the rerun passed. The failure blocks the exact-source CI that `release.yml` requires.

## Deferred from: code review of spec-3-6-run-all-seven-mvp-modules-together-locally.md (2026-11-26)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Bind the shared human-authority receipt key when enrolling Folders.
  evidence: Folders AppHost supplies the shared setting to EventStore and Folders. The Folders domain's verifier rejects a missing or nonmatching key. Exercise an authenticated mutation through the composed gateway. Keep the setting on the hosts.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Configure app-channel and workload credentials for the Folders domain and workers.
  evidence: The manifest's secret inventory does not populate the current runtime profile. Carry the owner AppHost's channel credentials and workload bindings into composition and verify the application and sidecar use matching bindings.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Enroll Folders domain and worker native source read and scan proofs.
  evidence: Folders AppHost configures separate proof keys and gateway allowlists for both hosts. Verify both calls through the composed gateway.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Preserve the gateway's Folders event topic override.
  evidence: Folders workers subscribe to `folders.events`. EventStore publishes to tenant-qualified topics unless the Folders override is set. Verify delivery to the workers in the seven-module run.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Extend the existing Story 3.6 worker subscription follow-up to cover role resolution and broker scopes.
  evidence: `PlatformDaprBindings.Resolve` rejects `worker-inbound-events` at its component switch. The Folders worker component must use the publisher's broker and preserve the subscription and dead-letter publishing scopes in `deploy/dapr/production/pubsub.workers.yaml`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Keep the Folders event source mapped to the Memories search index.
  evidence: Folders AppHost maps `hexalith-folders` to `folders-index` and enables startup provisioning. A publish binding alone leaves the Memories router without this mapping.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Platform
  summary: Preserve Folders command safe-denial responses through the composed gateway with EventStore.
  evidence: Folders' development gateway handles `DomainServiceSafeDenialException` before EventStore's generic 500 handler. The composed host needs equivalent handling and an end-to-end test for status and metadata-only responses.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Complete live AppHost admission parity against a valid control.
  evidence: The candidate reached its deadline with `projection_unavailable` and the pre-integration run returned 202 where the test expected 404. Verify admission under the same working topology and inputs on both revisions.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Retain the existing Builds release execution SHA follow-up.
  evidence: The committed release pins agree. The preflight test supplies its own SHA and does not compare it to the caller workflow. The preceding release-pin entry owns the correction.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Verify the registered NuGet policy after first publication.
  evidence: The release notes record widening to `Hexalith.Folders*`. The current registered scope is unverified. The policy owner can confirm whether the six exact package IDs and new-version scope have been restored.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-run-all-seven-mvp-modules-together-locally.md`
  owner: Hexalith.Folders
  summary: Resolve the standalone Builds checker requirement for the Folders slice.
  evidence: `check.py` exited because `.github/hexalith-ci.json` was missing, and the file is still absent at the release commit. Verify the gate on an adopted checkout or record an explicitly accepted equivalent.

## Deferred from: code review of spec-9-1-decide-the-shared-infrastructure-currency-policy.md (2026-11-26)

- source_spec: `_bmad-output/implementation-artifacts/spec-9-1-decide-the-shared-infrastructure-currency-policy.md`
  summary: Align the planning sources and the Story 9.2 draft with the 2026-11-26 currency-trigger and monthly-drill decisions (medium).
  evidence: Policy v1 lines 68-73 record the Administrator's decision that the `production-attempt` trigger covers only release promotions. Lines 106-109 say weekly and monthly-drill results add no production-attempt block. The PRD (`prds/prd-platform-2026-09-27/prd.md:428`), the spine G3 row (`ARCHITECTURE-SPINE.md:564`), `epics.md:448,4723,4728,4735`, `sequencing.md:79` and the Story 9.2 draft spec (lines 17, 19, 88) still say "each/every production attempt" and "A failure blocks automatic promotion" with no drill exemption. Story 9.1's Never rule forbids editing planning artifacts, so route the wording through a correct-course change or the Story 9.2 replan. Until then, policy v1 decision 2 governs. [Shared-infrastructure currency policy v1](../../docs/contracts/shared-infrastructure-currency-policy-v1.md#2-cadence-and-triggers)
  note: 2026-11-26. The Story 9.2 draft half is done: the 9.2 replan put the trigger decision into its frozen intent and acceptance criteria. The PRD, spine, epics and sequencing wording is still open for a correct-course.
  status: resolved
  resolution: 2026-11-26 correct-course ([sprint change proposal](../planning-artifacts/sprint-change-proposal-2026-11-26.md)) rewrote the PRD row, the spine Production profile and G3 rows, epics AR-31 and Stories 9.1/9.2, and sequencing to use policy v1 decision 2's release-admission trigger and its drill/weekly no-block rule.

## Deferred from: code review of spec-3-6-select-complete-environment-in-builds.md (2026-11-26)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-select-complete-environment-in-builds.md`
  summary: Discover complete-environment startup overrides early on cold source checkouts.
  evidence: The existing startup probe reads available owner manifests before submodule initialization. A cold initialization can use the fallback budget before the runner can authenticate an owner's larger override. Verify a read-only way to establish the override under the original startup clock.

### DW-28: Qualify the RabbitMQ fixes in a supported Dapr release

origin: Story 4.17 hosted admission recheck and user deferral, 2026-11-26
location: docs/implementation/story-4-17-next-candidate-intake.md#1192-hosted-admission-recheck--2026-11-26
severity: high
reason: The owner excluded RabbitMQ from the Kafka-only successor. Before RabbitMQ can enter a separately qualified candidate, EventStore 3.21 must verify an official supported Dapr release embedding both fixes and demonstrate attributable pressure rejection with zero acknowledged loss, the deleted-user `ACCESS_REFUSED` response from Dapr, and a correlated rejection for an unbound publish. [Publish failures and reconnect](https://github.com/dapr/components-contrib/pull/4767) · [Mandatory returns](https://github.com/dapr/components-contrib/pull/4768)
status: open
triage: skipped 2026-12-13 (blocked). Requires an official supported Dapr release embedding components-contrib PRs #4767 and #4768, EventStore 3.21 owner verification with live RabbitMQ/Dapr broker runs, and an owner decision to re-admit RabbitMQ into a candidate.

## Deferred from: code review of spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md (2026-11-28)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Reconcile `_bmad-output/implementation-artifacts/epic-2-context.md` (and `epics.md:1724`) so the agent context retains historical 2.8/2.14 closure SHAs and marks the 2026-11-19 source-tuple reconciliation closed rather than pending.
  evidence: Step 1 recompiled `epic-2-context.md` from newer planning artifacts (`epics.md:1724` still describes audit action 1 in present tense), condensing 192 lines to 55 lines and dropping SHAs `566b9bfc`, `926c1c3f`, `f3f96b2e`, `707cf901`; deferred per Step 4's agent-context rule.

## Deferred from: code review of spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md (2026-11-28, Builds 6.9.2 review)

- Reconcile the three `EventStoreExtensionCompositionTests` methods selected by both `current` and `extensions` against the approved suite counts. The overlap predates the profile rename. See `eng/tuple-ci-current-suites.json:294` and `eng/tuple-ci-extension-suites.json:11`.
- Inspect evaluated Parties package versions as part of the unified catalog audit. `eng/current_catalog_view.py:131` compares the default property only, so an authenticated catalog can retain the default while overriding the Parties Contracts pin for one consumer. The full tuple restore checks actual package versions separately.
- Include the required host-evidence job, the distinction between generated package-lock checks and the scoped NuGet locked-mode restore, and the explicit hold fields in the existing Epic 2 context reconciliation. See `epic-2-context.md:32` and `epic-2-context.md:42`.
- Clarify Story 2.14 AC5 for release provenance. Preserve the existing declaration and source-binding updates required when EventStore, Tenants, or Memories releases change. See `eng/current_tuple_source.py:66` and the closeout spec's requirement to preserve these checks.
- Complete and retain exact Release verification on the latest released Builds version. Platform adopted Builds 6.10.0 at `4b7fb065` with Parties 4.0.2. Retain the 430 current, 28 base, and 27 extension results with zero skips. See `spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md` under Review Findings.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Provide OIDC/local-realm writer-protocol cutover for direct Development host runs with `UseGeneratedRealm=true`.
  evidence: Skipping `PlatformGatewayStartup` when `options.UseGeneratedRealm` is true prevents `KeyNotFoundException` on the omitted symmetric signing key, but leaves direct Development launches (`RunPlan == null`) on a fresh Redis store without writer-protocol activation because Builds 6.10.0 `CompositionWriterProtocolCutover.ActivateAsync` only signs HS256 with a symmetric key and `realm-contract.v1.json` defines no cutover client. Coordinate OIDC cutover support with `Hexalith.Builds`.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Declare `projects-conversation-start-setup` as a v2 manifest Dapr capability so `PlatformDaprBindings.Capabilities` and hosted publishing include it.
  evidence: Projects currently requires the `projects-conversation-start-setup` Redis state store (`keyPrefix: name`) in code without declaring a corresponding v2 manifest capability role, so Platform renders it directly in `PlatformAppModel.cs` (like `timesheets-readmodels`) outside `PlatformDaprBindings.Capabilities` and `PlatformHostedPublishing.Describe`.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md`
  summary: PlatformOperatorUpstream.Resolve (Tenants sidecar port, API token, gateway endpoint and app id) has no automated test.
  evidence: Every relay test injects a hand-built upstream, and only the manual Tenants run 2e84cc31395cc793a786e8715f2ee019 exercised Resolve. Application-model resolution is verified only by live runs in this repo.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md`
  summary: Record a live Parties selected-test run with the slice-5 Builds candidate, proving native preparation's CreateSyntheticTenant leaves the scheduled task a no-op, before releasing Builds.
  evidence: No test or recorded run executes PlatformNativeTestPreparation's bound CreateSyntheticTenant. Reverting to CreateTenant keeps every test green but makes Parties runs fail with TenantAlreadyExistsRejection (HXR021).
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md`
  summary: Release the slice-5 Builds candidate (4c70470360a4732aa027d586dd09adfdae1692b9 plus review fixes), repin the Builds gitlink and tool version, then land the Platform candidate from refs/hexalith-candidates/story-3-6-slice-5.
  evidence: The Platform candidate uses ICompositionOperatorTokenSource, CompositionStartupTask.Scope/InvocationPath and InvocationPathFor, none of which exist in the pinned Builds v6.10.0, so it builds only through the BuildsToolingAssemblyPath override.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-create-the-synthetic-tenant-in-the-complete-run.md`
  summary: Unverified (medium if true) — the realm-path Tenants workload assertion carries no tenant or domain binding claims; confirm the gateway accepts it for the bound submit.
  evidence: PlatformRealmOperatorCredentials ignores the domain argument and issues an unbound assertion, while the runner-key path binds tenant and domain. Slice 4's complete live run (which now owns that acceptance) settles it.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Enroll `PlatformGatewayProtectionTests` in the tuple CI suite profiles so package-mode CI verifies the `EXT-PROTECTION-1` refusal matrix alongside `GatewaySeedSubscriptionTests`.
  evidence: Story 3.6 commit `7e56ebea` added `src/Hexalith.Platform.EventStoreHost/PlatformGatewayProtection.cs` and `tests/Hexalith.Platform.Composition.Tests/PlatformGatewayProtectionTests.cs` (using `<InternalsVisibleTo>`), and `42abf5b2` added the positive Development-exemption test to `GatewaySeedSubscriptionTests`, but `PlatformGatewayProtectionTests` is not selected in `eng/tuple-ci-{current,base,extension}-suites.json`.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Enforce LF line endings (`text eol=lf` or `-text`) in `.gitattributes` for `src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj` so `core.autocrlf=true` checkouts preserve its SHA-256-pinned bytes.
  evidence: `PlatformFixturePackageQualification.HostSources` hashes raw on-disk bytes against the LF SHA-256 (`1883dbd7...`), while `.gitattributes:50` sets only whitespace flags without fixing line endings.
- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Record digests for all five committed `src/Hexalith.Platform.EventStoreHost/` files in `eng/test-extension-release/qualify-signed-component.py`'s `fixture225-signed-host-component.json` receipt.
  evidence: `eng/test-extension-release/qualify-signed-component.py:318` currently records only `hostProgramSha256` (`Program.cs`), omitting `Hexalith.Platform.EventStoreHost.csproj`, `FoldersSafeDenialHandler.cs`, `PlatformGatewayProtection.cs`, and `SignedFixtureObservation.cs`.

## Withdrawn Folders direct-binding coverage (2026-11-29) — RESOLVED

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Cover the package-mode branch of the Folders `Memories__BaseAddress` binding (`containers["memories"]`) with a `PlatformAppModel.Compose` assertion. No longer applies: the 2026-11-29 transport decision removes the binding.
  evidence: `src/Hexalith.Platform.Composition/PlatformAppModel.cs:598` (commit `2ce376fc`). Only the source-mode `CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions` test asserts the binding, and no fixture composes Folders and Memories from released images.

## Deferred from: code review of spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md (2026-11-29)

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Declare the inbound `folders -> memories GET /api/v1/search` Dapr invocation in `Hexalith.Memories` (catalog bootstrap and `memories.json`) so local and hosted Dapr graphs can grant Folders context-search calls without failing `RouteCatalogTopologyValidator`.
  evidence: `references/Hexalith.Memories/src/Hexalith.Memories.Server/Program.cs:26` currently enrolls empty inbound invocations (`[]`) and `MemoriesRoutes.Search` is `/api/v1/search` (`MemoriesRoutes.cs:67`), so any synthetic `folders -> memories` ACL grant in `PlatformDaprBindings.cs` fails `RouteCatalogTopologyValidator` with `undeclared-acl-operation`, while bypassing Dapr via `Memories__BaseAddress` fails HTTP 401 against `DaprApplicationTokenMiddleware` (`APP_API_TOKEN`).

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Remove the `"live"` tag from `DaprSidecarHealthCheck` in `Hexalith.Memories.Server` so Platform can enable Dapr `--enable-app-health-check --app-health-check-path /alive` discovery gating on `memories` without deadlocking `/alive` against `daprd`.
  evidence: `references/Hexalith.Memories/src/Hexalith.Memories.Server/Hosting/MemoriesServerServiceCollectionExtensions.cs:178` registers `DaprSidecarHealthCheck` with `tags: ["live", "ready"]`; enabling `EnableAppHealthCheck = true` on `memories` caused a deterministic circular deadlock (`memories /alive` waits for `daprd /v1.0/healthz`, which waits for `memories /alive`) observed in live complete run `43cd36bd674d6a4e0e5f1e20df62de07` (`HXR021`, 32/33 healthy, only `memories` Unhealthy).

## Deferred from: code review of spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md (2026-11-29, delta 2ce376fc..c9177c70)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Unverified (medium if true). Extend `/alive` app-health discovery beyond complete and realm runs, or show it is unnecessary there.
  evidence: `src/Hexalith.Platform.Composition/PlatformAppModel.cs:580` gates `eventstore`, `parties`, and `memories-access-telemetry` only when `CompleteRunner || UseGeneratedRealm`. Non-complete source runs, and AppHost complete runs with Timesheets (where `UseGeneratedRealm` is false), still let those sidecars probe `/dapr/config` while source builds compile. All sidecars ran ungated before `45fd1226`. A cold non-complete source run that checks `eventstore` actor registration settles it.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Unverified (medium if true). Gate `memories` on `/alive` once the deferred `"live"`-tag fix in `Hexalith.Memories.Server` is adopted.
  evidence: `src/Hexalith.Platform.Composition/PlatformAppModel.cs:578` excludes `memories`, which hosts actors and workflows, so its sidecar can still miss `/dapr/config` on a slow source build. Live runs `94c35c33…` and `ec8b9ae5…` both ran Memories workflows. Repeated cold source runs that check `memories` actor registration settle it.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-6-wire-the-complete-local-platform-environment.md`
  summary: Unverified (medium if true). Confirm that each released image under the `/alive` gate maps an anonymous, self-only `/alive` before package-mode acceptance.
  evidence: `src/Hexalith.Platform.Composition/PlatformAppModel.cs:580,611` applies the gate to containers as well as projects. An authenticated or Dapr-dependent `/alive` in a released image would keep actors and subscriptions inactive. Package-mode complete runs fail closed with `HXP020` today.

## Deferred from: Story 2.14 closeout review (2026-11-29)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Verify the file AppHost's explicit PKCS pin against the Builds catalog and add a drift case.
  evidence: `7b7cb4aad` added `System.Security.Cryptography.Pkcs` to `apphost.cs`. It is cataloged but absent from the explicit package inventory in `eng/verify-platform-pins.py`. A disposable test changed the directive to 10.0.0 and the verifier still passed.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Check the packaged Builds CLI's own version and source metadata during artifact preparation.
  evidence: `dc529e0d6` replaced the CLI's `--version` probe with a signed archive, exact archive lock, `.nuspec` identity, and CLI member inclusion. An inconsistent CLI body inside an otherwise valid publication would pass those checks.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Have the Story 3.2 fixture check the actual EventStoreHost source directory shape before copying it.
  evidence: `HostWorkspace` copies files and writes a local commit. `HostSources` also checks linked source entries and extra directories, which the copy can hide.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Bind Story 3.6 operator relay cleanup to the invocation file created by that relay.
  evidence: `PlatformOperatorTaskRelay.PrepareAsync` retains the path before listener startup or file publication. `DisposeAsync` can then delete a pre-existing file, and `WriteInvocationAsync` explicitly permits replacement. Verify a failed preparation preserves another publisher's file.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Tie the Story 3.6 Development gateway protection exemption to a validated runner-owned catalog bootstrap.
  evidence: `PlatformGatewayProtection` exempts a Development host when `CatalogPath` is nonempty and protection is disabled. The existing seed test uses an empty catalog and no bootstrap directory yet reaches the subscription endpoint without erasure-root protection.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Make the Story 3.6 operator relay reject a malformed bootstrap status response promptly.
  evidence: Missing `statusCode` becomes `-1` in `PlatformOperatorTaskRelay.Outcome`. A successful HTTP response carrying that value continues polling until the request deadline, then returns a generic 502.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Enroll default and explicit complete Development AppHost realm-selection tests in Story 3.6's recurring CI.
  evidence: The tuple inventory selects a test that supplies `UseGeneratedRealm` directly. The file-entry tests that assert generated realm selection and OIDC cutover exist and are absent from the three profiles.
- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Enroll Story 3.6 operator relay HTTP refusal-propagation coverage in recurring CI.
  evidence: The selected scheduled-task test checks registration and credentials. `GatewayRefusalOrRejectionIsReturnedUnchangedAsync` exercises the upstream refusal's exact status, body, and content type, and the current selectors omit it.

## Deferred from: code review of spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md (2026-11-29)

- source_spec: `_bmad-output/implementation-artifacts/spec-2-14-close-out-version-only-pins-and-retire-sdk42-artifacts.md`
  summary: Record hosted tuple confirmation and the live NuGet owner-lock verification for the enrolled Story 2.14 profile.
  evidence: The recorded hosted runs cover earlier sources. The local closeout matched all 18 owner archives to the committed lock, while `eng/owner_packages_lock.py --check` in the hosted tuple job also reads live NuGet registration metadata. Complete the hosted check for the enrolled profile through the normal source qualification process.

## Deferred from Story 4.8 live admission review

- source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md`
  summary: Require the release classification chain to account for superseded owner releases before Story 4.12 publication.
  evidence: The first intake has no working baseline and records selected releases. EventStore 5.5.0, 5.5.1, 5.5.2, 5.6.0 and 5.7.0, Memories 4.1.1 through 4.1.4, and Parties 4.0.2 were published between intake entries and all declared additive. The effective result is additive. Strict SemVer ordering and append-only history preclude inserting older entries later, so publication must establish how it accounts for any complete chain required by the architecture.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md`
  summary: Re-run image admission against the exact Story 4.12 candidate intake before signing.
  evidence: Tuple CI runs fixture admission tests and validates manifest structure and history. A newly appended entry with a null identity passes those checks and is refused by admit. The live EventStore receipt is for the selected 5.7.1 entry.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md`
  summary: Cross-check selected owner lock packages against the intake bytes before Story 4.12 signs the release inventory.
  evidence: Removing a locked package from a new intake entry passes independent lock and intake checks. The current four releases matched all 17 corresponding lock entries using the same NuGet bytes.

- source_spec: `_bmad-output/implementation-artifacts/spec-4-8-maintain-the-module-intake-manifest-2.md`
  summary: Exercise the pinned Tenants API image through the Story 3.6 complete package qualification.
  evidence: A valid-format wrong digest passes intake schema and history and fails complete package preflight. The current registry index matched the pin in the live inspection, and the existing synthetic tests do not exercise the current package binding.

## Deferred from Story 4.2 resumed review, 2026-12-01

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Collect complete Keycloak administrative path denial from an independent network if requalification is required.
  evidence: Medium, unverified gap in deployed routing. The full October path set used a LAN hairpin. The accepted November retirement receipt binds independent console denial and records sampled master-route denial. A complete independently collected Keycloak path suite and effective ingress evidence would settle any source-specific routing question.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Exercise credentialed public sign-in for the approved Zot and Forgejo flows if requalifying them.
  evidence: Medium, unverified login failure. The smoke covers discovery, redirects, callback routing, login assets and invalid login. Successful credentialed return and an authenticated application check would establish token exchange and callback behavior.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Inspect the protected recovery session and ordinary credential access when repeating isolated recovery qualification.
  evidence: Medium, unverified availability of ordinary credentials. The local collector measures its environment and a blocked public lookup. The protected session boundary and credential inventory would establish what other filesystem credentials or helpers were accessible.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Reconcile the optional signed GC checker's digest-only coverage with repository-specific retained references before using that path.
  evidence: Medium, unverified operational gap. The local signed schema checks transferred digests. The accepted live collection compared per-repository state. The protected retained sources and per-repository authenticated transfer evidence would establish whether an actual shared digest needs proof under multiple repository names.
- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify the effective Zot authorization policy if overlapping scopes use distinct credentials for the same principal.
  evidence: Medium, unverified conflicting grant. The preparation contract preserves distinct credential references. The effective Zot policy and actual credential scope would establish whether two named credentials share an authorization subject.

## Deferred from Story 4.2 build review, 2026-12-01

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Assess streaming SHA-256 for large registry blobs and bounded response reads for status-only probes.
  evidence: Unverified medium impact. The OCI client buffers each response. Individual layer sizes and the verifier's memory budget would establish a failure on the approved registry.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Retain the December console-removal DNS observation as a timestamped projection if the original collection is available.
  evidence: Unverified medium impact. The story records the Administrator's observation and links live resolvers. The original sanitized A and AAAA responses and DNSSEC flags would establish a durable receipt.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Verify whether Zot redirects registry listing requests that carry relative pagination links.
  evidence: Unverified medium impact. The approved listing path is fixed in the client. A retained same-origin redirect to a different path with a relative continuation would establish a compatibility gap.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Schedule the existing offline administration and registry verification suites in recurring CI.
  evidence: GitHub workflow definitions currently omit `eng/admin-exposure` discovery. The documented manual entry point runs synthetic SSH-signed approval checks and offline live-tool regressions.

## Deferred from: code review of 4-2-close-public-admin-exposure-and-anonymous-registry-reads.md (2026-12-01)

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Unverified (`medium` if confirmed) — verify whether Zot audit correlation IDs are strictly per-operation before banning `auditCorrelationId` reuse across pre-cutover, post-cutover, and per-object post-GC operations in `eng/admin-exposure/prepare.py`.
  evidence: `eng/admin-exposure/prepare.py:561-583, 655-661, 723-741` validates `auditCorrelationId` as an identifier on each operation without checking uniqueness across pre-cutover, post-cutover, or post-GC entries. Inspect the actual Zot audit log format and collector output to determine whether multi-object authenticated pulls legitimately share a session correlation ID or always emit distinct per-request IDs.

## Deferred from Story 4.2 Group 2 follow-up review, 2026-12-01

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Assess route approval when separate Ingresses share a Service with an affected Ingress.
  evidence: The signed checker limits closure coverage to the approved UID set. Effective route inventory and approved backend sharing would distinguish an administrative alias from a separate public route.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Define signed denial coverage for additional console paths.
  evidence: A signed Ingress can list another path while the fixed `/` and `/login` probes pass. Path match types and controller behavior are needed to define coverage for additional routes.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Validate hostname-to-Ingress consistency for unrelated routes in signed snapshots.
  evidence: Every route UID now binds an Ingress resource. Hostname-rule matching still applies only to routes selected for the requested phase.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Clarify whether the signed denial schema permits DNS evidence accompanied by an independently measured HTTP status.
  evidence: The existing checker accepts all covered status and decision-source combinations. Retained collector semantics would establish which mixed DNS and HTTP combinations should be refused.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Establish precision or explicit event ordering for post-GC verification and lock release.
  evidence: The existing gate permits equal timestamps for the last post-GC fetch and lock release. Qualify how the audit and lock evidence represent ordering within their clock precision.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Bind the original rehearsal time to the GC approval or verified rehearsal source record.
  evidence: Approval binds the rehearsal evidence hash. The checker reads the time from the signed result without verifying it against the original evidence referenced by that hash.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Assess reachable wildcard registry hostnames against signed route inventory.
  evidence: Registry phases reject multiple concrete hostnames resolved from signed evidence. A measured wildcard route that serves another hostname outside that inventory would establish an operational coverage gap.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Bind anonymous denial targets to authenticated proof of exact existing registry content.
  evidence: The checker validates the path, evidence hash and signed `knownExistingContent` flag. Exact binding requires evidence for the repository and object in each tag, manifest or blob request.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Assess descriptor-bound hashing and execution of the local SSH verifier.
  evidence: The verifier path is validated before its digest is read and is checked again after verification. File replacement between separate operations remains outside the current checks.

## Deferred from: code review of 4-2-close-public-admin-exposure-and-anonymous-registry-reads.md (2026-12-01, Group 3)

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Prove unauthorized-client refusal on the native cluster administration path (G3-D3).
  evidence: `admin-exposure-result.json:75-103` records `unauthorizedPre`/`unauthorizedPost` only for Keycloak endpoints and verifies only authorized `jpiquot` access on `nativeCluster`.
  reason: Story 4.2 did not modify the Kubernetes API server.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Supplement AC4 registry consumer proof (`jpiquot` reader uncached pull, audited `cluster-reader` push/delete denials, and writer-delete waiver/rotation policy) (G3-D4).
  evidence: `registry-auth-result.json:8, 31-47, 160-227` omits uncached pulls for `jpiquot (OIDC/API key)` and target/audit metadata for `readerPushDenied`/`readerDeleteDenied`, and reports `pass` without a `waivers` array covering the deferred writer delete-privilege exception.
  reason: Zot writer-key rotation is already tracked separately while `cluster-reader` and `jpiquot` pushes passed.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Prove post-GC uncached pulls for the 464 remaining objects in `parties`, `parties-mcp`, `parties-ui`, and `tenants`, and attribute the 13 deleted `eventstore` blobs (G3-D5).
  evidence: `registry-gc-confirmation.json:7-260, 275-359` pulled 1,475 objects across `eventstore` and `memories*`, leaving 464 objects in `parties*`/`tenants` verified only by `HEAD` closure comparison, and logged 13 unattributed deleted blobs in `eventstore`.
  reason: All 9 repositories passed post-GC `HEAD` closure with zero lost objects under retain-all.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Unverified (`medium` if confirmed) — verify whether the remaining 9 of 11 `tache` realm client configurations are built-in Keycloak clients or active public apps requiring OIDC smoke coverage (G3-F1).
  evidence: `evidence/epic-4/4-2/20261006t102707z-change-proposals/discovery.json:22` reports `nonMasterClientConfigurationCount: 11`, while `admin-exposure-result.json` exercises only Zot and Forgejo with no exclusion list. Inspect private `20261006t102358z-oidc-config-discovery/realm-client-metadata.json` or live `tache` clients to confirm whether any other active public client exists.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Carried pre-existing operational dispositions for second Keycloak master-realm user (`qdassivignon@itaneo.com`), unused `keycloak-admin-api` client, and authoritative Zot/Keycloak deployment source drift (G3-F2).
  evidence: Already tracked in this ledger (lines 277-280 and 305-308); noted here because `admin-exposure-result.json` reports `policy: sole-administrator` and `openItems: []` without listing these open pre-existing items.

- source_spec: `_bmad-output/implementation-artifacts/4-2-close-public-admin-exposure-and-anonymous-registry-reads.md`
  summary: Unverified (`medium` if confirmed) — investigate intermittent concurrent-load failure in `SignatureTests.test_signed_pre_and_post_private_denials_cannot_use_unrelated_targets` (G3-F3).
  evidence: Five consecutive sequential runs of all 197 tests in `eng/admin-exposure` and five targeted runs passed (`OK`), refuting sequential failure (`4-2-*.md:644`), but two concurrent runs (Group 2 parallel build and Group 3 concurrent subagents) reported a transient failure without captured traceback. Reproduce under parallel load with full assertion output to identify whether an `ssh-keygen` or timing race exists in `eng/admin-exposure/test_prepare.py`.

- source_spec: `/home/administrator/projects/hexalith/platform/_bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-completion.md`
  summary: Clamp `DaprHmacCurrentTrust.ReadAsync` timeout budget to validated `configuration.CallTimeout` instead of hardcoded 30 seconds.
  evidence: Verified in `src/Hexalith.Platform.Secrets.Inventory/DaprHmacCurrentTrust.cs:19` where `budget.CancelAfter(TimeSpan.FromSeconds(30))` ignores shorter configured `CallTimeout` values when invoked directly outside `CurrentInventoryAuthority`.

- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-complete-ext-host-1.md`
  summary: Replace in-process `PlatformTrustedCommandProofLedger` with a cross-process Dapr-backed EventStore Gateway proof reader and enroll `Hexalith.Agents.EventStore` into `Hexalith.Platform.EventStoreHost`.
  evidence: Verified in Step 4 review (BH-1, ECH-27) that `PlatformTrustedCommandProofLedger` is in-process and `AgentsHostComposition` composes sibling `Hexalith.EventStore.csproj`; multi-process Gateway proof transport requires admitting `Hexalith.Agents.EventStore` into `eng/owner-packages.lock.json` and installing the `OQ-5.4-1` Dapr proof authority without violating `Hexalith.Platform.EventStoreHost.csproj` fixture hashing.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-complete-ext-host-1.md`
  summary: Wire a live HTTP `IAgentsClient` implementation into `Hexalith.Platform.Agents.UiHost` using `Agents:Server:BaseUrl` once `Hexalith.Agents.Client` ships an HTTP client.
  evidence: Verified in Step 4 review (BH-8, VG-O4, ECH-25) that `../agents/src/Hexalith.Agents.Client` currently provides only `AgentsClient.Unavailable()` and server-side `WithProviderCatalog(...)`, so `UiHost` remains fail-closed on `AgentsClient.Unavailable()` until the owner module provides an HTTP client.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-complete-ext-host-1.md`
  summary: Add live HTTP/Dapr ingress middleware populating `AsyncLocalAgentsTrustedEnvelopeContextAccessor` for incoming `Hexalith.Platform.Agents.Host` requests once the installed `EXT-SECRETS-1` / `OQ-5.4-1` ingress transport header profile is enrolled.
  evidence: Verified in Step 4 review (BH-5) that `Program.cs` starts fail-closed with no live envelope-header extraction middleware because the installed `192.168.1.30` ingress profile and trust anchors are deferred under Decision 1A.
- source_spec: `_bmad-output/implementation-artifacts/spec-5-4-complete-ext-host-1.md`
  summary: Switch `Hexalith.Platform.Agents.{Host,UiHost,Host.Tests}.csproj` from sibling `$(HexalithAgentsRoot)` project references to NuGet package references in Release mode once `Hexalith.Agents.*` packages enter `eng/owner-packages.lock.json`.
  evidence: Verified in Step 4 review (BH-12) that `verify_full.py --configuration Release` stamps `dependencyMode: public-packages` while the opt-in Agents wrapper projects still reference sibling `../agents` source under Decision 2A/3A.

- source_spec: `_bmad-output/implementation-artifacts/spec-6-8-timesheets-staging-composition.md`
  summary: Verify private Timesheets Release receiver readiness and admission against the production EventStore catalog in the authorized Story 6.8 stage.
  evidence: The pinned EventStore SDK registers a Development-only default trust validator, and the Timesheets Release fixture substitutes catalog and gateway dependencies. The EventStore and Timesheets owners must supply supported production trust, independent observations and committed activation, then observe private readiness and receiver behavior before and after commitment.

- source_spec: `_bmad-output/implementation-artifacts/spec-ir-2026-12-01-2-close-eventstore-publication-authority-gap.md`
  summary: Reconcile pre-existing `Hexalith.Platform.Agents.Host*` consumer-inventory failure in hosted `tuple-ci.yml` (`Verify automatic source release controls`).
  evidence: Hosted `Platform tuple CI preflight` Run `46704152930` on `3176ef63` (and Run `46702986271` on `594beee5`) passed `resolve-sources` and `host-evidence` but failed in `tuple` (`Verify automatic source release controls` / `test_exact_consumer_inventory_does_not_implicitly_admit_new_platform_projects` on `Hexalith.Platform.Agents.Host`, `Hexalith.Platform.Agents.Host.Tests`, and `Hexalith.Platform.Agents.UiHost`), blocking hosted tuple-CI acceptance independently of the EventStore `d118c1f86` pin.
- source_spec: `_bmad-output/implementation-artifacts/spec-ir-2026-12-01-2-close-eventstore-publication-authority-gap.md`
  summary: Update the stale top summary paragraph in `docs/implementation/story-4-17-next-candidate-intake.md` (lines 3–8) to match PR #63's recorded Phase A Attempt 2 12/12 PASS.
  evidence: Lines 3–8 of `docs/implementation/story-4-17-next-candidate-intake.md` still reference the superseded `EventStore d8f53d92d` gitlink and pending hosted dispatch even though commit `d91e33b0` (PR #63) recorded Hosted Attempt 2 Run `46700491285` as 12/12 PASS at line 1118.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Story 3.7 slice 2 — implement interactive OIDC Authorization Code + PKCE (`S256`) login with OS credential store refresh material and source-mapped `ProjectReference` Contracts enrollment (`ModuleAssemblyManifest.targets`) in `Hexalith.McpCli`.
  evidence: Split from Story 3.7 slice 1 under maintainer decision `1A + 2B + 3A` to keep connected discovery and atomic profile binding within the 900–1600 token scope without coupling cross-platform OS keyring plumbing and MSBuild target migration into the same change.
- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Story 3.7 slice 3 — emit run-scoped local McpCli profile metadata in `PlatformAppModel`, add Development-only local human user onboarding in `PlatformLocalRealm`, pin the released `Hexalith.McpCli`, and verify live connected discovery against the complete 7-module Platform environment.
  evidence: Split from Story 3.7 slice 1 under maintainer decision `1A + 2B + 3A` so `Hexalith.McpCli`'s profile schema and §G connected-discovery contract stabilize and merge upstream before Platform emits matching profile descriptors and pins the release.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md`
  summary: Allow a lifecycle rerun to assert the exact expected reference tuple without hardcoding the Story 2.10 waiver in the reusable driver.
  evidence: Group A follow-up GA-BH-1. Existing preflight checks coherence within the selected checkout, not equality with an explicitly approved revision and tool tuple.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md`
  summary: Give the lifecycle driver an authoritative attachment admission receipt for concurrent or interrupted client calls.
  evidence: Group A follow-up GA-BH-2 and GA-BH-4. Builds 6.10.0 issues IDs when it commits a hold and publishes neither a submitter PID nor a caller-chosen idempotency key before that commit. Matching a ledger entry alone cannot prove provenance when the same owner has concurrent attachers or a receipt is lost.

- source_spec: `_bmad-output/implementation-artifacts/spec-2-10-qualify-the-runner-lifecycle-on-the-reference-composition.md`
  summary: Check whether synchronous lifecycle CLI calls can leave descendants after a timeout and add process-group teardown where supported.
  evidence: Group A follow-up GA-BH-5 is unverified for the pinned CLI. A disposable process-tree fixture tied to a supported auxiliary command would show whether the direct subprocess exiting can leave active descendants.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md`
  summary: Story 3.8 slice 2 — implement Contracts-declared actor-property validation against JWT `sub` and originating-surface attestation with cross-module hop surface enforcement in `Hexalith.EventStore`.
  evidence: Split from Story 3.8 slice 1 under maintainer decision `1A + 2B + 3A` because `Hexalith.EventStore` `5.8.0` (`d118c1f86`) lacks Contracts actor-property metadata and originating-surface attestation, which require an upstream EventStore contract/runtime change and release before Platform pinning.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-8-execute-and-refuse-operations-through-local-mcpcli-cli-and-mcp.md`
  summary: Story 3.8 slice 3 — add a confidential `ui`-class client to Platform's realm contract, prove surface-class denial for every mapped client directly and across one cross-module hop (including confidential-client audience tokens and exchanged-token replay to internal hosts), and verify live local McpCli CLI and stdio MCP execution/refusal against the complete 7-module Platform environment once McpCli and EventStore releases are pinned.
  evidence: Split from Story 3.8 slice 1 under maintainer decision `1A + 2B + 3A` so `Hexalith.McpCli`'s connected execution gate and actor/surface refusal contract stabilize upstream and converge with Story 3.7 slices 2–3 and EventStore slice 2 before Platform tuple pinning and live verification.

## Deferred from: code review of spec-3-7-discover-enabled-operations-through-connected-mcpcli.md (2026-12-03)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Verify whether an enrolled McpCli descriptor's serialized request shape can diverge from the owner operation declaration at the same route key.
  evidence: Unverified, medium if confirmed. `src/Hexalith.McpCli.Core/Catalog/CatalogBuilder.cs:252` in candidate `9db85ec2` attaches a verified owner digest by route tuple. Settle by comparing an actual enrolled descriptor with its owner's declaration under the same serializer settings, accounting for intentional envelope omissions.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Decide how an operator-supplied bearer-env credential should be scoped when switching McpCli profiles.
  evidence: R1-BH-2. The approved token source uses one caller-provided EVENTSTORE_TOKEN for the selected tuple, so the caller must replace it when switching to a different credential environment. Automatic binding needs an explicit credential-provider policy and should be considered with the Slice 2 OIDC work.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Update the McpCli repository's agent-context discovery descriptions after the connected-output amendment.
  evidence: R1-EC-4. AGENTS.md, CLAUDE.md and .github/copilot-instructions.md still reference submittable or the old discovery ReasonFor convention. This is agent-context maintenance, not a runtime change.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Verify whether McpCli enrollment can admit an owner alias claim that conflicts with another compiled declaration.
  evidence: R3-BH-4 and R3-BH-5, unverified. EventStore certifies the assembled route and operation inventories, while McpCli pairs an alias to the verified operation within its attributed source. Settle whether an actually enrolled assembly can have a competing unpaired or nonpublic alias, or duplicate an ID across attributed sources, while still being matched against an otherwise valid catalog.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Verify the connected bearer-stdin deadline against open redirected pipes on macOS and Windows.
  evidence: R5-BH-4/R5-EC-3, unverified, medium if reproduced. These platforms retain their existing console stream. Run the synthetic open-writer scenario on each native OS and compare the configured deadline with observed process exit before extending the Linux fix.

## Deferred from: Group 3A/3B follow-up review of Story 3.7 (2026-12-03)

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Validate the native runner's private gateway URL before performing preflight.
  evidence: GAB-BH-7. The unchanged gateway URL guard in McpCli `tools/live-topology/run_live.py` permits empty query or fragment delimiters and does not check the port on a numeric loopback URL. The Slice 1 patch was limited to issuer and audience.

- source_spec: `_bmad-output/implementation-artifacts/spec-3-7-discover-enabled-operations-through-connected-mcpcli.md`
  summary: Verify and harden native-runner receipt and terminal redaction for encoded credentials.
  evidence: GAB-BH-8. The baseline runner's final redaction uses literal substitution even though exceptions can contain encoded text. Extend receipt and terminal tests with synthetic credentials and preserve native evidence contracts.

## Deferred from: Story 4.28 Path B signed local Calico baseline decision (2026-12-06)

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Align Calico Whisker DNS egress with NodeLocal DNS (`169.254.25.10:53`, UDP and TCP) if Whisker flow observability UI is needed later.
  evidence: Signed offline decision `s428-calico-baseline-20261206` (`hexalith-calico-baseline`, `decision.json` SHA-256 `9f97d6eec50a46f7e04f71cc5258e28135ec764759996aac1ea0e0291021250a`) adopted the pinned Tigera Operator `v1.42.8` / Calico `v3.32.4` policies as the Story 4.28 local baseline without deploying `platform-whisker-dns`. Retain the offline proposal `_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-calico-order-20261205t083342z/whisker-dns-proposal.md` for any future separately authorized rollout.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Ensure any successor host-firewall helper pins the Administrator fingerprint, principal, namespace, and self-SHA-256 without Python `assert` (do not edit historical `eng/cluster-management/patch_node1_nft_keycloak_egress.sh` in-place).
  evidence: Historical Stage P5 script `eng/cluster-management/patch_node1_nft_keycloak_egress.sh` (committed in `e32240ac`, SHA-256 `7730f085…` pinned in signed `s428-stage-p5-auth-20261206/decision.json`) reads `pinnedKeyFingerprint`, `principal`, and `signatureNamespace` from untrusted `decision.json` and uses `assert`. Deferred rather than edited in-place to preserve signed Stage P5 provenance.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Harden the successor S3 Object Lock backup/readback helper to replace `assert`, enforce `COMPLIANCE`-only Object Lock, bind `versionId` across `HEAD` and `GET`, and write output with `os.O_NOFOLLOW` (do not edit historical `eng/cluster-management/s3_immutable_backup.py` in-place).
  evidence: Historical Stage P8 helper `eng/cluster-management/s3_immutable_backup.py` (committed in `e32240ac`, SHA-256 `fa66b2b7…` pinned in signed `s428-stage-p8-backup-restore-20261206/decision.json`) uses `assert`, accepts `GOVERNANCE` lock mode, performs unversioned `HEAD`/`GET`, and omits `os.O_NOFOLLOW`. Deferred rather than edited in-place to preserve signed Stage P8 provenance.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Require all successor Story 4.28 execution runners to verify their own script SHA-256 against the signed decision and enforce all gates without Python `assert` (do not edit historical `run_stage_p5_auth.sh`–`run_stage_p8_backup_restore.sh` in-place).
  evidence: Historical Stage P5–P8 runners (`eng/cluster-management/run_stage_p{5_auth,6_import,7a_native_cert,7b_legacy_cleanup,8_backup_restore}.sh`, committed in `e32240ac`, SHA-256 digests pinned in committed Stage P5–P8 `decision.json` files and `rancher_closeout_disposition.py`) omit self-SHA-256 verification and use `assert`. Deferred rather than edited in-place to preserve signed historical custody.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Harden any successor network-denial capture script to fail closed on Windows host-isolation cmdlet errors, inspect `-AllUserConnection` VPN profiles, and match broader static routes containing `10.250.28.2` (do not edit historical `eng/cluster-management/rancher_network_denial_capture.py` in-place).
  evidence: Historical `eng/cluster-management/rancher_network_denial_capture.py` (SHA-256 `93aa7919ade7…` pinned as `entrypointSha256` in signed Dec 7 denial approvals `s428-rancher-denial-public-20261207t143656z/approval.json` and `s428-rancher-denial-private-20261207t160037z/approval.json`) uses `$ErrorActionPreference = "SilentlyContinue"`, omits `-AllUserConnection` on `Get-VpnConnection`, and matches only `10.250.28.*` routes. Deferred rather than edited in-place to preserve signed Dec 7 capture provenance.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Require any successor network-denial DNS capture to query both `A` and `AAAA` records before classifying `NOERROR` with zero `A` answers as verified denial (do not edit historical `eng/cluster-management/rancher_network_denial_capture.py` in-place).
  evidence: Historical `eng/cluster-management/rancher_network_denial_capture.py` (SHA-256 `93aa7919ade7…` pinned in signed Dec 7 denial approvals) issues only an IPv4 `A` query and classifies `NOERROR` with zero `A` answers as `denialEstablished: True`; both committed Dec 7 runs received `NXDOMAIN`, so historical receipts are unaffected, but a future run must check `AAAA` too before crediting `NOERROR` no-answer denial.


- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-deploy-rancher-and-register-the-existing-cluster-plan.md`
  summary: Require any successor management-identity capture script to reject `request-dir` paths inside the Git checkout and verify `timestamp() <= end` after `wire_get()` returns (do not edit historical `eng/cluster-management/rancher_management_identity.py` in-place).
  evidence: Historical `eng/cluster-management/rancher_management_identity.py` (SHA-256 `b45ce79035a2…` pinned as `procedureSha256` in committed `s428-management-identity-20261206t230524z/result.json:9`) relies on owner-only mode `0700` without rejecting `request-dir` inside `REPO_ROOT` (`main()`, lines 180–188) and omits a post-`wire_get()` `native.timestamp() <= end` window check (`execute()`, lines 160–169). Deferred rather than edited in-place to preserve historical receipt `procedureSha256` provenance.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Correct and verify the admission policy resource path in a reviewed successor to the Stage 1 collector before any new observation or submission.
  evidence: `eng/staging-foundation/staging_stage1_prep.py:70` produces `validatingadmissionpolicys` instead of `validatingadmissionpolicies`. Both inventory passes accept route-level NotFound as absence. Check all four policy paths and distinguish an unavailable resource from an absent named object.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Require expiry or independently verified fencing of earlier certificates for the same usernames in a successor Stage 1 validator.
  evidence: The signed r3 and r4 issuances overlap until December 13 at 20:30:16 UTC. `validate_stage1` checks only current CSR identities and cannot enforce the handoff's earlier-credential hold.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Bind each stage to its current operational identity in a new foundation plan while retaining the original qualification record separately.
  evidence: `eng/staging-foundation/candidate.py:744` copies the December 12 qualification observation into every `principalEvidence` field. The three r4 operational fingerprints differ and cannot meet the plan's stated comparison.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Recheck the signed issuance artifact digests when a successor Stage 1 verifier consumes an operational receipt.
  evidence: `issuance_receipt` verifies the signed decision and target but `validate_op_scope` only checks the artifact names. The r4 replay tests verify both input and executor hashes separately.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Require explicit boolean permission results in the next independent Stage 1 observer.
  evidence: `eng/staging-foundation/staging_stage1_prep.py:1024` defaults a missing `allowed` field to false. Require an explicit result with no evaluation error before recording a denial.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Record the observation time and authenticated evidence of independent verification within the signed Stage 1 window.
  evidence: `eng/staging-foundation/staging_stage1_prep.py:1063` checks the deadline before writing, but the observer receipt omits the observation time and independent attestation needed to establish when verification occurred.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Include the storage region when preparing the Audit Trail export request for any successor custody rehearsal.
  evidence: `eng/staging-foundation/staging_custody_rehearsal.py:2266` omits `s3.region`. The December 13 custody qualification records HTTP 400 and a separate corrected verification before crediting the denial.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Verify at least the signed 30 days of Object Lock retention from upload time in any successor custody rehearsal.
  evidence: `eng/staging-foundation/staging_custody_rehearsal.py:2222` permits a retention deadline 29 days and 12 hours from readback despite the decision's 30-day requirement.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Require audit events tied to the rehearsal window, actor and resource before accepting a successor custody audit receipt.
  evidence: `eng/staging-foundation/staging_custody_rehearsal.py:2336` accepts HTTP 200 without requiring an event for the exercise. An empty organization-wide result can be recorded as success.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-build-staging-namespaces-storage-and-pod-and-network-isolation-plan.md`
  summary: Reject probe phase timestamps that predate their target observation when revising the candidate probe.
  evidence: `eng/staging-foundation/candidate_probe.py:221` checks target freshness and phase order separately. The positive test fixture observes the target after all five phase measurements and still returns offline consistency.

- source_plan: `_bmad-output/initiative-platform/plan-dw-batch-7-priority-queue-2.md`
  summary: Bound lingering underlying tasks in `IDaprPlatformHmacAuthority.GetCurrentProfileAsync` and `SecretsDaprSession.CallCoreAsync` when `WaitAsync` cancels early.
  evidence: Pre-existing `src/Hexalith.Platform.Custody/DaprPlatformHmacBinding.cs:56-62` spawns `Task.Run(() => GetCurrentProfile(...), CancellationToken.None)` and returns `pending.WaitAsync(cancellationToken)`, and `src/Hexalith.Platform.Secrets.Runtime/SecretsDapr.cs:186-190` returns `call.WaitAsync(budget.Token)`, so on synchronous fallback authorities or non-cancelling invokers the outer task completes as Canceled while underlying work still runs and `CustodyBinding.ReadyAsync` releases its admission slot early (production `AuthenticatedSecretsInvoker` honors `budget.Token` natively in `HttpClient.SendAsync`).
- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md`
  summary: Check the Story 4.14 archive authority draft for contradictory operation grants.
  evidence: While excluding the Story 4.14 changes from the Story 4.31 review, reviewers found that `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py:172-225` checks the independent verifier's prohibited domains but does not validate its allowed operations against them.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-a-common-cut-for-keycloak-identity-events-offline-plan.md`
  summary: Verify each required archive effect path and retained object class in the Story 4.14 authority draft.
  evidence: While excluding the Story 4.14 changes from the Story 4.31 review, reviewers found that `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/check_authority_package.py:236-315` lets check_effect_paths and check_retention_and_timing accept distinct IDs in the same family and repeated covered objects without proving the required assignments.
- source_plan: `_bmad-output/initiative-platform/plan-works-registry-parent-admission.md`
  summary: Qualify Works Registry delegation and the composed actor host together when Works enrolls the live intents and enables the producer.
  evidence: The pinned WorksProcessDelegationProvider rejects every Registry submission. Exercise fresh delegation against the committed ChildRequested, a different valid parent and an unverifiable occurrence. Retain the same hosted run's parent and child histories, adapter identity and replay evidence without fixture startup.


## Deferred from: code review (2026-12-25) of story-stage-the-immutable-works-product-for-package-checks-result.md

**Scheduled, still open · 2026-12-25.** [13.24 · Builds enforcement](tickets/epic-qualify-the-works-registry/tickets/story-enforce-create-only-works-releases-with-artifact-reuse.md) owns attempt isolation, process cleanup, original artifact reuse (D3) and the three resolver/outcome corrections (D7). [13.25 · Works alignment](tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies.md) owns the isolated composite entry (D2). [13.26 · CiCd integration](tickets/epic-qualify-the-works-registry/tickets/story-render-manual-works-qualification-on-main-with-parity-held.md) verifies the new bindings. The 13.21 comparison left these items open.

- Synchronize `works_staging.Attempts` (`begin`/`complete`/`consume`) with a `threading.Lock` (`builds-registry-13-20-final:Github/lib/works_staging.py:347-366`, `builds-registry-13-20:Github/lib/works_staging.py:313-331`). Evidence: `begin()`, `complete()`, and `consume()` read and mutate `self.current` and `self.receipt` without synchronization (`PLAUSIBLE` `medium`); current offline callers are single-threaded, so confirm whether Story 13.21 or hosted preparation shares an `Attempts` instance concurrently.
- Fix pre-existing PID-reuse race in `package_archive.bounded_process()` (`builds-registry-13-20-final:Github/lib/package_archive.py:94-104`). Evidence: `process.wait()` at line 94 reaps `process.pid` before the `finally:` block calls `os.killpg(process.pid, signal.SIGKILL)` at line 100 (`PLAUSIBLE` `medium` in pre-existing untouched Builds helper outside the Story 13.20 diff); signal the process group before reaping in a dedicated Builds fix.
- Reconcile live-handoff `.nupkg` byte-equality seam between `builds:Github/lib/works_release.py:170-172` and `builds:Github/lib/release_build.py:59-73` vs `works:scripts/pack-release-packages.py:133-145` during Story 13.21 / Story 13.18 review (Decision D3 Option 1). Evidence: `works_release.actual_payload()` requires exact `.nupkg` SHA-256 equality across separate `dotnet pack` runs, which empirically differed 10/10 times in Story 13.20 rebuilds and uses different MSBuild pack properties (`IncludeSymbols=false`, `CustomAfterMicrosoftCommonTargets=...`); preserved untouched in Story 13.20 per `docs/implementation/story-13-18-release-approval-request.md:46`.
- Fix three defects in the 9 pinned Story 13.19 Builds files before Story 13.18 / 13.21 reconsideration (Decision D7 Option 1; preserved byte-identical `f0063ce4...` during Story 13.20 because all three sit behind `WorksWithheld`): (1) `builds:Github/lib/works_release.py:163-165,241-243` re-validates cached pre-CI-wait `upload.metadata` instead of re-fetching live `/repos/{WORKS_REPOSITORY}/actions/artifacts/{id}` after up to 350 min `require_green_ci()`; (2) `builds:Github/lib/works_release.py:147,167` calls `api.artifact_bytes()` (absent on `release_state.Api`) inside `except AttributeError: return None`; (3) `builds:Github/lib/release_outcome.py:69-71,124-126,162-172,221,232` passes `""` on unset `GITHUB_REPOSITORY` (failing open for `is_works("")` when `publish == "true"`), lacks `isinstance(repository, str)` validation, and guards `is_works` only under `publish == "true"`.
- Adopt `python3 -IB` in `works:.github/actions/package-inputs/action.yml:9` when Story 13.21 updates the delivered workflow (Decision D2 Option 1; Story 13.20 preserved the frozen 13.18 `action.yml` digest `e64a4f8e...` while enforcing `PYTHONSAFEPATH=1`, `PYTHONNOUSERSITE=1`, clean `coordinator/scripts/`, and `-IB` on child calls from Builds/Works).

- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Require Works package audit settings and diagnostics on each restored project.
  evidence: The inherited 13.20 verifier checks the three advisory pages and combined build output. Its eleven package graphs do not independently establish effective audit mode, severity or suppressions per project.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Bind the internal Works dependency edges and project paths in the package graph.
  evidence: The 13.20 graph digest excludes Works packages. Confirming the direct consumer and the external set leaves additional internal edges and changed project paths unmeasured.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Check the package consumer DLL against the primary archive before execution.
  evidence: The Works consumer runs before its output digest is recorded. Builds compares the direct binary to the archive during collection, after execution.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Require exactly one root nuspec across all symbol archive entries.
  evidence: The primary package validator counts nested metadata. The inherited Works and Builds symbol checks count only root entries and can accept additional nested metadata.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Verify continuity from the unit-test DLLs through the five Works packages.
  evidence: The packer permits compilation with `--no-restore` and compares packed DLLs with post-pack outputs. The original record has no complete pre-pack DLL inventory from the unit run.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Extend Works package runtime comparisons to every transitive Works.Contracts and ByteAether.Ulid copy.
  evidence: The 13.25 worktree checks the directly consumed Works DLL and three selected external libraries. A transitive DLL can differ with the cached archive unchanged. A different verifier requires fresh binding.
- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-align-the-five-works-packages-with-verified-dependencies-result.md`
  summary: Integrate expanded build-asset checks into the offline G5 runner.
  evidence: The driver checks package graph metadata and selected binaries. The separate 13.25 comparison matched 1,724 extracted files in 195 packages. Repeating the driver alone does not repeat that comparison.

- source_plan: `_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-render-manual-works-qualification-on-main-with-parity-held-result.md`
  summary: Works must provide a protected same-run handoff of the physical Registry callback observations before a future parity decision can be reproduced from downloaded evidence.
  evidence: The pinned Works action uploads gate/*.json and selected subdirectories but omits gate/registry-callbacks/*.json. The canonical reader requires physical callback files at scripts/verify-platform-parity-ci.py lines 337–345. Preserve the refusal on missing files and the current parity hold.
