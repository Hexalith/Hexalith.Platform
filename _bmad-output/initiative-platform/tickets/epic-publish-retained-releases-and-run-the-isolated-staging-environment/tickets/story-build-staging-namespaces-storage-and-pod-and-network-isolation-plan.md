---
ticket: 14
status: "in-progress"
offline_build_status: "built"
type: "feature"
risk: "medium"
v6_key: "4-14-build-staging-namespaces-storage-and-pod-and-network-isolati"
v6_source: "_bmad-output/implementation-artifacts/spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation-2.md"
baseline_revision: "52e361d4a41b681b06f5e885f9f9857d8b08f5b2"
v6_record_status: "done"
title: 'Story 4.14: Apply the approved staging isolation recommendations offline'
created: '2026-11-02'
route: 'dispatch'
review: thorough
review_source: pinned
lenses_ran: [blind-hunter, edge-case-hunter, verification-gap, intent-alignment]
review_loop_iteration: 1
baseline_commit: '52e361d4a41b681b06f5e885f9f9857d8b08f5b2'
story_key: '4-14-build-staging-namespaces-storage-and-pod-and-network-isolati'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-4-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Offline definitions lack complete storage, priority, identity and network enforcement. Actual infrastructure facts and five unaccepted prerequisites block live acceptance.

**Approach:** Implement the recommendations approved by the user's 2026-11-02 instruction, "apply recommended", as an additive offline candidate package. Keep missing facts explicit and all live effects blocked. This approval resolves the four planning questions and authorizes implementation without another approval checkpoint.

**Approved decisions:** Reuse `openebs.io/local` with a separate encrypted staging filesystem, annotation-configured BasePath, `WaitForFirstConsumer`, `Retain` and supported filesystem project quotas. Propose class `hexalith-staging`; retain actual production class, backing mount/device, compatibility, encryption and independent Administrator/deputy custody as required facts. Use native Kubernetes admission policies for staging-only PVCs, safe binding paths, required staging priority and protected environment objects; staging priority -1000, planned production priority 1000, staging preemption Never. Define separate shared/environment/application deploy roles plus a separate observer, without credential issuance. Reuse Calico with specific service flows and actual DNS qualification; native TLS is provider-enforced. Probe both peers positively before independent ingress/egress denial phases and restore positive controls afterward.

**Approved budgets:** Application requests 4 CPU/8Gi, limits 8 CPU/16Gi, 30 pods, zero PVC/storage. Data requests 4 CPU/8Gi, limits 8 CPU/16Gi, 20 pods, 12 PVCs/100Gi. Container defaults: requests 100m/128Mi, limits 500m/512Mi. PVC bounds 1Gi–50Gi and bounded temporary storage are explicit candidate design defaults; actual composition/capacity qualification remains required. Use staged foundation verification, bounded provider bootstrap and final provider TLS/isolation acceptance; withhold application deployment authority throughout. These are selected candidate values, not observed capacity or live acceptance.

## Boundaries & Constraints

**Always:** Preserve AR-32 layer identities, restricted pods, default-deny networking, staging-only storage and priority below production. Preserve receipts and six Story 4.15 source pins; add candidate files. Keep dependencies one-way and approval/live acceptance false until independently satisfied.

**Never:** Adopt fixture values as facts, claim runtime proof from unit tests, execute generated commands, call network/cluster tools, issue credentials, delete namespaces/PVCs/PVs, rewind credentials/data or use Helm rollback. Namespace creation requires accepted 4.1, 4.2, 4.3, 4.27 and 4.28 evidence and exact operational approval. Offline completion must never synchronize the broader sprint story to review/done.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected behavior | Error handling |
|---|---|---|---|
| Current candidate | Approved defaults plus unresolved facts | No deployment manifests | Field-specific refusal, no output directory |
| Complete synthetic candidate | Valid inputs, source receipts and binding paths | Deterministic layered manifests and source/byte-bound blocked plan | Reject unsafe relationships, modified files or missing facts |
| Enforcement bypass | Other/omitted class, user prebinding, priority or protected-object abuse | Generated policies reject the path; legitimate controller binding remains possible | Offline checks do not claim live CEL/RBAC qualification |
| Probe evidence | Wrong attempt/UID, missing controls, unhealthy peer, replayed or duplicate phase | Refuse qualification | Every offline result retains liveAcceptance=false |
| Missing prerequisites | Any dependency unaccepted | No namespace creation | Preserve blocker and scope of partial passes |
| Stale operational evidence | Expired attempt or historical observation | No current acceptance claim | Require a fresh authorized evidence path |

</frozen-after-approval>

## Current continuation — 2026-12-08

All five predecessor gates are satisfied. Story 4.28's verified Administrator
decision `s428-closeout-20261208` explicitly leaves 4.14 held. The original
frozen intent and prior receipts below describe their historical evidence cuts.

The [post-4.28 Administrator handoff](../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md)
and [successor inputs](../../../../../eng/staging-foundation/inputs.post-428.candidate.json)
record the five evidence bindings and the current refusals. The first operational
decision must be a separate signed, exact-byte, target-bound
`access-bootstrap` decision for four cluster RBAC objects only.
No manifest or plan digest is available yet. Story 4.14 remains
`in-progress`, with approval, live acceptance and application deployment
authority withheld. No Kubernetes API contact, server dry-run or mutation is in
scope for this continuation.

Offline verification for this checkpoint passed 110 foundation tests, 48
staging-secrets tests, and the Rancher closeout audit. The successor
`assess`, `render` and `plan` all returned the expected exit 2. All five
dependency source hashes matched, all live flags stayed false and no manifest
directory was created.

The build continuation added regression coverage for the eleven refusals, the
distinction between matching predecessor evidence bytes and live authority,
and the exact four-object cluster RBAC stage. All 111 foundation tests, all 48
staging-secrets tests, and the offline Rancher closeout audit passed. The real
candidate still produced no manifests or plan digest. Stage 1 remains held
pending the missing evidence, a fresh target receipt and signed approval.

The authorized read-only `node1` inventory on 2026-12-08 identified the
physical staging backing partition and verified the current LUKS2-backed XFS
mount and project quotas. The candidate binds the
[observation receipt](../../../../implementation-artifacts/evidence/epic-4/4-14/node1-read-only-storage-20261208t153146z/observation.json)
and now reports nine unresolved fields plus the expired target attempt.
Mount persistence, fail-closed behavior and off-host custody remain
unqualified. No host mutation or Kubernetes API call was made.

The offline storage guard now refuses double-leading-slash aliases and
embedded NULs in all four staging and production mount and device paths.
Regression coverage passed with all 113 foundation and 48 staging-secrets
tests. The offline 4.28 audit passed and the real candidate still refused
assessment, rendering and planning with no manifest directory. The nine
missing fields and expired target attempt remain. No host or cluster operation
ran and the live story remains `in-progress`.

On 2026-12-12, under signed Administrator decisions
`s414-qualification-20261212` and `s414-qualification-readback-20261212`, the
four short-lived (4-hour) replacement native client certificates
(`hexalith-staging-{shared,env,app,observer}-20261212`) passed preflight,
issuance, mTLS `SelfSubjectReview`, restricted custody storage, and read-only
authenticated Calico and core qualification (`72/76` HTTP `403`, `4/76` HTTP
`404` on a non-existent GlobalNetworkPolicy, zero `200 OK`, `248/248` denied
tier/CRD/core `SelfSubjectAccessReview`s, fresh Administrator Calico positive
controls, application identity unbound, zero mutations). The Administrator
accepted the
[qualification observation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-qualification-readback-20261212/qualification-observation.json)
to populate `identities.qualificationEvidence` in
[successor inputs](../../../../../eng/staging-foundation/inputs.post-428.candidate.json).
Eight missing fields and the expired target attempt remain, Stage 1 remains
held, and Story 4.14 stays `in-progress`.

Also on 2026-12-12 (`16:38 UTC`), a zero-mutation
[read-only cluster inventory](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-read-only-inventory-20261212t163825z/summary.md)
([receipt](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-read-only-inventory-20261212t163825z/observation.json))
verified `node1` (`v1.36.7`) capacity, DNS datapath, PriorityClasses/webhooks,
and OpenEBS/binder identities (`38` GET/SelfSubjectReview calls, `0` mutations,
`0` Secrets queried, both staging namespaces `NotFound`). The inventory bound
`network.dns.peers` to `[{"ipBlock": {"cidr": "169.254.25.10/32"}}]` (confirming
`kubelet` `clusterDNS` served by `hostNetwork` `nodelocaldns:1.26.4` on Calico
`Iptables` + `kube-proxy` `ipvs`), confirmed the OpenEBS `4.6.0` (helper
`4.6.0`) and `persistent-volume-binder` ServiceAccount principals, confirmed
`hexalith-production` is absent and `rancher.cattle.io` `Fail`-policy webhooks
intercept `namespaces`/`resourcequotas`/`limitranges`, and measured a real
`node1` capacity shortfall (`11.810` CPU left vs `16` CPU staging limits; `39`
pods left vs `50`-pod staging quotas; `26` unrequested infra/agent pods). Seven
unresolved evidence fields and the expired target attempt remain, Stage 1 stays
held, and Story 4.14 remains `in-progress`.

Following the read-only inventory on 2026-12-12, the Administrator approved
the [capacity and priority decision](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/summary.md)
with zero cluster mutations: right-sizing staging budgets to `8` CPU limits
(`2`/`4` app + `2`/`4` data) and `25` pods (`15` app + `10` data) — retaining
existing memory, ephemeral, storage, and LimitRange budgets and leaving
`+3.810` CPU and `+14` pod headroom on `node1` — and binding
[capacity-composition-qualification.json](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/capacity-composition-qualification.json)
to `capacity.compositionEvidence`, while formally reserving
`hexalith-production` (`1000`) in
[production-priority-reservation.json](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/production-priority-reservation.json)
(`priority.productionEvidence` remains `null` pending disposable K8s `v1.36.7`
CEL qualification). Six unresolved evidence fields and the expired target
attempt remain, Stage 1 stays held, and Story 4.14 remains `in-progress`.

Later on 2026-12-12, zero-`node1`-contact disposable local Kubernetes `v1.36.7`
lab qualifications ([summary](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/summary.md))
ran on isolated internal no-egress Docker networks matching the observed `node1`
stack (`v1.36.7`, `kube-proxy` `ipvs`, OpenEBS `4.6.0` + `linux-utils:4.6.0`,
Calico `v3.32.4` `Iptables`, CoreDNS `v1.14.2`, `hostNetwork`
`nodelocaldns:1.26.4` at `169.254.25.10`, pinned `busybox:1.37.0-musl`). The
labs caught and fixed two real Kubernetes `v1.36.7` defects before live use:
`staging-owned-objects` now guards `globalDefault` with
`(!has(object.globalDefault) || object.globalDefault == false)` for Go
`omitempty` serialization, and `candidate_probe.py` accepts omitted `apiVersion`
on Kubernetes `Endpoints`/`EndpointSlice` Pod `targetRef` while still rejecting
mismatches and requiring exact `Event` `apiVersion`. All four pre-apply
qualification receipts
([storage](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/storage-compatibility-qualification.json),
[priority](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/priority-production-qualification.json),
[DNS](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/network-dns-qualification.json),
[CNI](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/network-cni-qualification.json))
passed with zero failures and are bound into
[successor inputs](../../../../../eng/staging-foundation/inputs.post-428.candidate.json).
Two unresolved evidence fields (`storage.encryptionEvidence`,
`storage.custodyEvidence`) and the expired target attempt remain, Stage 1 stays
held, and Story 4.14 remains `in-progress`.

## Current continuation — 2026-12-13

Prepare and locally qualify the two remaining unresolved evidence tracks in
[successor inputs](../../../../../eng/staging-foundation/inputs.post-428.candidate.json)
without mutating `node1`, production storage, Kubernetes, or Scaleway cloud
resources (every live mutation remains gated behind its own explicit,
still-unsigned Administrator decision draft; Stage 1 remains **HELD**; Story
4.14 stays **`in-progress`**; `storage.encryptionEvidence` and
`storage.custodyEvidence` stay `null` in `inputs.post-428.candidate.json` until
the signed live receipts exist):

1. **`storage.encryptionEvidence` track (staging-only reboot/fail-closed mount guard & verified reopen):**
   - `eng/staging-foundation/staging_mount_guard.sh` — hardened staging-only host guard, boot-fence, zero-downtime `install-guard`, UUID-pinned interactive `open`, read-only `status`, and bounded `verify-fence-reopen` script. Pins the exact December 8 observed `node1` identities (`ROOT_UUID=6db75537-eccf-4048-abe8-a414616435ea`, `PRODUCTION_PATH=/var/openebs/local`, `PRODUCTION_UUID=05c40d42-3ca5-4b99-ae62-f8e06aaf0e84`, `IMAGE_DIR=/var/lib/hexalith-staging-storage`, `IMAGE=/var/lib/hexalith-staging-storage/staging-localpv.luks`, `IMAGE_BYTES=128849018880`, `TARGET=/var/lib/hexalith-staging-localpv`, `MAPPER_NAME=hexalith-staging-localpv`, `LUKS_UUID=41335311-f6f7-40a8-b904-4897a4b51142`, `XFS_UUID=6b6997d2-fd66-46d5-a82d-8d7a6761cfdf`). Supports `--lab-config <file>` ONLY for isolated local sandbox qualification (refused in production `node1` mode unless explicitly passed); never edits `/etc/fstab`, `/etc/crypttab`, `kubelet.service`, or `/var/openebs/local`; requires verified signed Administrator authorization (`ssh-keygen -Y verify` over exact `authorization.json` + `authorization.json.sig` inside `[windowStartUtc, windowEndUtc)`) before `install-guard` or `verify-fence-reopen` runs in host mode.
   - `eng/staging-foundation/hexalith-staging-mount-fence.service` — staging-only systemd oneshot boot-fence unit (`DefaultDependencies=no`, `After=local-fs.target`, `Before=kubelet.service`, `ConditionPathIsDirectory=/var/lib/hexalith-staging-localpv`) running `/usr/local/sbin/hexalith-staging-mount-guard boot-fence` so every reboot leaves the uncovered mountpoint empty and immutable (`chattr +i`) before `kubelet` starts without blocking `kubelet` or production storage if the LUKS2 image stays locked.
   - `eng/staging-foundation/test_staging_mount_guard.py` — offline unit tests verifying script syntax (`bash -n`), pinned `node1` UUIDs/paths, systemd unit ordering and absence of `kubelet`/`fstab`/`crypttab`/production mutations, fail-closed refusal on missing/invalid signature or wrong hostname, and isolated lab-config refusal checks.
   - Disposable local Linux mount-namespace lab proof (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/mount-guard-lab-qualification.json`): executes `staging_mount_guard.sh` inside a private `unshare -m` sandbox (zero `node1` contact) proving (a) zero-downtime `install-guard` via private bind-mount while encrypted XFS is already mounted, (b) simulated reboot (`umount` + `cryptsetup close`) + `boot-fence` enforcing `chattr +i` + `EPERM` on write attempts while a separate synthetic production mount stays unaffected, (c) negative refusals for wrong LUKS UUID, wrong XFS UUID, and non-empty uncovered fallback directory, and (d) verified UUID-pinned `open` reopen preserving fixture data with XFS `prjquota` accounting and enforcement both ON.
   - Exact still-unsigned Administrator decision draft (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/authorization.draft.json`, `allowed-signers`, and `SIGNING-AND-RUNBOOK.md`) pinning script/unit SHA-256 digests, `node1` SSH host key fingerprint, pinned UUIDs, pre/post readback of `/var/openebs/local`, and exact signing + execution commands.

2. **`storage.custodyEvidence` track (`scaleway:iam:app/hexalith-staging-recovery` off-host recovery custody):**
   - `eng/staging-foundation/staging_custody_rehearsal.py` — stdlib-plus-`cryptography` zero-secret-leak tool implementing:
     - `preflight-readonly`: strictly read-only GET/HEAD inspection of Scaleway org/project `hexalith-recovery` (`bed84924-0e48-4275-8b7c-5d9a1f57a8dd`), IAM apps/policies, KMS keys (`fr-par`), `hexalith-recovery-points` versioning/Object Lock/policy, `staging-storage/` prefix emptiness, and Scaleway Audit Trail status (`fr-par`), emitting sanitized JSON (zero secrets).
     - `build-bucket-policy`: pure deterministic policy builder preserving all existing Story 4.0 statements (`OwnerAdministration`, `BackupWriterNoDelete`, `IndependentValidatorReadOnly`) verbatim, adding `StagingRecoveryAuthorityReadWriteNoDelete` scoped exclusively to `hexalith-recovery-points/staging-storage/*` (and bucket metadata/list) for `application_id:<staging-recovery-app-id>` with NO delete/policy-write permissions, and adding explicit `DenyNonRecoveryAppsStagingStorage` denying all non-recovery Scaleway IAM applications (`hexalith-recovery-writer`, `hexalith-recovery-validator`, `hexalith-velero`, `hexalith-rancher`, `hexalith-attempt-store-staging-writer`, `hexalith-attempt-store-reader`, `hexalith-velero-qualification-runner`) on `hexalith-recovery-points/staging-storage/*`.
     - `rehearse-local`: 100% offline/local end-to-end cryptographic, negative-denial, and fenced-restore rehearsal against a local loopback mock Scaleway KMS + Object Lock S3 service (zero cloud/cluster/`node1` contact) proving AES-256-GCM envelope encryption with KMS-wrapped DEK + bound AAD (cluster UID, backing device, LUKS/XFS UUID, backup version), 30-day `COMPLIANCE` Object Lock upload + exact `VersionId` readback, negative HTTP 403 / refusal matrix across routine K8s Administrator, `node1`/deploy/observer principals, non-recovery Scaleway IAM apps, and self-deletion/retention-shortening/policy-tampering/KMS-delete/Audit-Trail-tampering by `hexalith-staging-recovery`, plus fenced restore verification with original node and routine Administrator unavailable (`liveClusterFenced: true`).
     - `execute-authorized`: fail-closed live Scaleway executor that verifies detached OpenSSH signature (`ssh-keygen -Y verify`) against pinned `allowed-signers` and exact UTC window `[windowStartUtc, windowEndUtc)` before any Scaleway API call, provisions `hexalith-staging-recovery`, least-privilege IAM policy (`ObjectStorageBucketsRead`, `ObjectStorageObjectsRead`, `ObjectStorageObjectsWrite`, `KeyManagerReadOnly`, `KeyManagerKeyEncrypt`, `KeyManagerKeyDecrypt` — zero delete/IAM/AuditTrail write), protected KMS key (`is_protected: true`), additive bucket policy, restricted custody `~/.config/hexalith-staging-recovery/` (`0700`/`0600`), live 30-day `COMPLIANCE` Object Lock rehearsal + negative denial matrix + fenced local restore + Scaleway Audit Trail capture, and writes sanitized `storage-custody-qualification.json` with zero secret values.
   - `eng/staging-foundation/test_staging_custody_rehearsal.py` — offline unit tests covering additive bucket policy invariants (Story 4.0 preservation + explicit Deny for all 7 non-recovery apps + zero delete/policy-write for recovery app), envelope encryption/decryption round-trip + ciphertext/AAD tamper refusal, full `rehearse-local` positive + negative denial matrix, fail-closed `execute-authorized` refusal on missing/bad signature or expired window, and secret-redaction checks.
   - Real zero-mutation read-only Scaleway preflight receipt (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json`), local fenced rehearsal receipt (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/custody-local-rehearsal.json`), and exact still-unsigned Administrator decision draft (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/authorization.draft.json`, `allowed-signers`, `proposed-bucket-policy.json`, and `SIGNING-AND-RUNBOOK.md`).

3. **Handoff & invariants preservation:**
   - Do NOT modify `candidate.py`, `candidate_probe.py`, `preflight.py`, `cni_probe.py`, `render.py`, or any of the six Story 4.15 pinned files in `eng/staging-secrets/source-evidence.json`.
   - Keep `storage.encryptionEvidence: null` and `storage.custodyEvidence: null` in `eng/staging-foundation/inputs.post-428.candidate.json` (and keep `approvalGranted: false`, `liveAcceptance: false`, Stage 1 held, Story 4.14 `in-progress`).
   - Update `eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md`, `eng/staging-foundation/CONTINUATION-PACKAGE.md`, and this plan file to record the 2026-12-13 preparation receipts and exact Administrator signing paths.

**Continuation Execution Tasks (2026-12-13):**
- [x] `eng/staging-foundation/staging_mount_guard.sh` and `eng/staging-foundation/hexalith-staging-mount-fence.service` — implement hardened staging-only host guard, boot-fence, zero-downtime `install-guard`, UUID-pinned `open`, `status`, and `verify-fence-reopen` with fail-closed signature/window verification and isolated `--lab-config` sandbox mode.
- [x] `eng/staging-foundation/staging_custody_rehearsal.py` — implement `preflight-readonly`, `build-bucket-policy`, `rehearse-local`, and fail-closed `execute-authorized` for `scaleway:iam:app/hexalith-staging-recovery` with KMS+AES-256-GCM envelope encryption, 30-day COMPLIANCE Object Lock, negative denial matrix, fenced restore, and Audit Trail capture.
- [x] `eng/staging-foundation/test_staging_mount_guard.py` and `eng/staging-foundation/test_staging_custody_rehearsal.py` — offline behavioral unit tests covering all positive and refusal cases without mutating any host/cluster/cloud resource.
- [x] Disposable local qualification receipts (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/`) and real zero-mutation read-only Scaleway preflight (`_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json`).
- [x] Still-unsigned Administrator decision drafts (`s414-node1-mount-guard-20261213/` and `s414-scaleway-custody-rehearsal-20261213/`) with pinned digests, `allowed-signers`, proposed additive bucket policy, and signing/execution runbooks.
- [x] Update `eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md`, `eng/staging-foundation/CONTINUATION-PACKAGE.md`, and this plan file; verify all `eng/staging-foundation` and `eng/staging-secrets` unit tests plus `candidate.py assess` exit 2 refusal.

2026-12-13 preparation verification: zero mutations to `node1`, production storage, Kubernetes, or Scaleway. Disposable `unshare -m` mount-guard lab passed all four phases (`mount-guard-lab-qualification.json`), loopback custody rehearsal passed encryption/COMPLIANCE Object Lock/`53/53` HTTP 403 negative denials/tamper refusals/fenced restore (`custody-local-rehearsal.json`), and strictly read-only Scaleway preflight confirmed org/project/7 non-recovery IAM apps/`0` KMS keys/Story 4.0 policy/empty `staging-storage/`/Audit Trail HTTP 200 (`preflight-scaleway.json`).

2026-12-13 signed live execution & binding: both Administrator decisions (`s414-node1-mount-guard-20261213` and `s414-scaleway-custody-rehearsal-20261213`) were signed with pinned OpenSSH key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, verified, and executed cleanly:
- `storage.encryptionEvidence` bound to [storage-encryption-qualification.json](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/storage-encryption-qualification.json) (`node1` zero-downtime `install-guard`, `hexalith-staging-mount-fence.service` enabled, live `boot-fence` `chattr +i` + `EPERM` write denial, interactive UUID-pinned LUKS2/XFS `prjquota` reopen, `/var/openebs/local` unchanged).
- `storage.custodyEvidence` bound to [storage-custody-qualification.json](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/storage-custody-qualification.json) (`scaleway:iam:app/hexalith-staging-recovery`, least-privilege IAM policy, protected KMS key, additive bucket policy denying all 7 non-recovery apps + `user_id:97a06b64-82d5-47bc-8642-06f84b86db99` on `staging-storage/*`, 30-day `COMPLIANCE` Object Lock + exact `VersionId` readback + fenced restore `188.09 ms`, `24/24` live HTTP `403` denials, `7/7` non-recovery IAM rule audits, `7` live Scaleway Audit Trail events).
Only the expired `target` observation remains in `candidate.py assess` (`exit 2`, `BLOCKED_NOT_FOR_EXECUTION`); Stage 1 remains **HELD** and Story 4.14 remains `in-progress`.

## Current continuation — 2026-12-13 (Stage 1 render/plan & operational-cert drafts)

Collect a fresh zero-mutation read-only Kubernetes `target` observation against `https://192.168.1.30:6443`, run the complete offline `candidate.py assess`, `render`, and `plan` flow to generate all five AR-32 manifests and `planSha256`, and prepare two separate still-unsigned Administrator decision drafts (zero cluster mutations; Stage 1 remains **HELD**; Story 4.14 stays **`in-progress`**; `eng/staging-foundation/inputs.post-428.candidate.json` stays untouched as the offline blocked checkpoint so all existing tests stay green; unrelated DW-780 edits on `main` stay untouched):

1. **Additive tooling (`eng/staging-foundation/staging_stage1_prep.py`):**
   - Stdlib-only CLI (plus `openssl` and pinned local `kubectl` for read-only observation / local CSR generation) with zero edits to `candidate.py`, `candidate_probe.py`, `preflight.py`, `cni_probe.py`, `render.py`, or any of the six Story 4.15 pinned files in `eng/staging-secrets/source-evidence.json`.
   - **`observe-target`**: Strictly read-only native Kubernetes observer using `~/.config/hexalith/node1-native-admin-20261206.kubeconfig` (`0600`) and absolute non-symlink `kubectl` path. Performs zero mutations and zero Secret queries (`clusterMutationPerformed: false`, `secretsQueried: false`); captures before/after `kube-system` UID (`b5860674-1d1e-4a3b-b413-e1bb3b9a4557`) and `SelfSubjectReview` (`hexalith-admin-jpiquot-20261206`), TLS server cert/SAN/CA SHA-256 (`6d694314b130ce94db7648c3c677f94ca5c9be7137c0cc8f7e8dbc69c50f9379`), client cert DER SHA-256 (`credentialPublicIdentitySha256`), `kubectl` absolute path/SHA-256/version, server version, Stage 1 collision checks (ClusterRoles/ClusterRoleBindings `staging-shared-deploy` and `staging-verification-observer`, namespaces `hexalith-staging` and `hexalith-staging-data`, StorageClass/PriorityClass `hexalith-staging`, VAPs/VAPBs, Gateway API CRDs, OpenEBS provisioner SA, binder SA UID), and read-only CSR/RBAC inventory for `hexalith-staging-{shared,env,app,observer}-20261212`. Writes sanitized `target-observation.json` and a target-bound input file `inputs.stage1-rendered.json` (copying `eng/staging-foundation/inputs.post-428.candidate.json` with the fresh `target` block, preserving `approvalGranted: false` and `liveAcceptance: false`).
   - **`prepare-stage1-draft`**: Runs `candidate.py assess` (`exit 0`, `offlineComplete: true`, `approvalGranted: false`, `liveAcceptance: false`, `applicationDeploymentAuthority: "withheld"`), `candidate.py render` (exact 5 manifests into fresh `rendered-manifests/`), and `candidate.py plan` (`plan.json` with `planSha256`, `executable: false`, and matching `sources.custodyDesign` digest of `CONTINUATION-PACKAGE.md`). Verifies `00-access-cluster.yaml` contains exactly the 4 Stage 1 RBAC objects (`ClusterRole` + `ClusterRoleBinding` for `staging-shared-deploy` and `staging-verification-observer`, unbound `hexalith-staging-app-20261212`). Writes the still-unsigned Stage 1 Administrator decision directory (`authorization.draft.json`, `allowed-signers`, `SIGNING-AND-RUNBOOK.md`) compatible with `.agents/skills/hexalith-sign-decision/scripts/sign_decision.py` (`administratorSignatory`, namespace `hexalith-s414-stage1-access-bootstrap`, pinned Ed25519 key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`), binding git revision, input/manifest/plan digests, fresh target+collision receipt, all 5 predecessor digests, exact `--dry-run=server` + exact-byte apply scope (`00-access-cluster.yaml` only), independent observer readback + stop conditions + forward-only revocation bounds, and explicitly recording `currentRecoveryPoint: null` (pre-signing prerequisite — historical 4.1/4.27 windows do not substitute) plus fresh operational observer credential requirement.
   - **`prepare-op-certs-draft`**: Generates fresh P-256 private keys (`0600`), CN-only (zero `O=`) CSR PEMs, and exact Kubernetes `CertificateSigningRequest` JSONs in a fresh restricted external directory (`~/.config/hexalith-staging-foundation/s414-op-certs-20261213/`, mode `0700`) for ONLY the **3 operational principals** (`hexalith-staging-shared-20261212`, `hexalith-staging-env-20261212`, `hexalith-staging-observer-20261212`) with fresh unique CSR object names (`s414-op-{shared,env,observer}-20261213`), keeping `hexalith-staging-app-20261212` explicitly **unbound and unissued**. Pins `signerName: kubernetes.io/kube-apiserver-client`, `usages: ["client auth"]`, `expirationSeconds: 14400`, and `expectedNotAfterMinusNotBeforeSeconds: 14700` (300s `csrsigning` `NotBefore` backdate), zero CSR deletion, `create`-only + UID/resourceVersion-pinned `approval` subresource, and writes the still-unsigned decision directory (`authorization.draft.json`, `allowed-signers`, `SIGNING-AND-RUNBOOK.md`, namespace `hexalith-s414-staging-op-csr-issuance`) with zero private key or secret material inside the repository.
   - **`execute-op-certs` & `execute-stage1` (fail-closed executors, NEVER invoked in this continuation)**: Pin the exact Administrator Ed25519 public key (`AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4`) in code rather than trusting caller-supplied `allowed-signers`; verify `ssh-keygen -Y verify`, `authorizationGranted === true`, active UTC window `[windowStartUtc, windowEndUtc)`, unchanged artifact SHA-256s, fresh target/CA/UID match, and (for Stage 1) non-null verified `currentRecoveryPoint` + non-expired `targetBinding` + independent observer credential before any API call.

2. **Offline unit tests (`eng/staging-foundation/test_staging_stage1_prep.py`):**
   - Zero network/cluster/live mutations; covers target observation assembly & collision/UID/CA/secret-redaction refusals; operational-cert draft generation (3 CN-only P-256 CSRs, `app` excluded, `14400s`/`14700s` contract, zero key leak into repo); Stage 1 render/plan + draft generation (exact 5 manifests, 4 Stage 1 objects, `sign_decision.py` structural compatibility, all live/approval flags false); and fail-closed refusal checks for `execute-op-certs` and `execute-stage1` (unpinned signer key, missing/bad sig, expired window, drifted artifact digest, missing `currentRecoveryPoint`).

3. **Zero-mutation live read-only observation, complete render/plan, and unsigned drafts:**
   - Update `eng/staging-foundation/CONTINUATION-PACKAGE.md` first (so `candidate.py plan`'s `sources.custodyDesign` digest matches the final committed file without any hash cycle).
   - Run `observe-target` against `https://192.168.1.30:6443` (read-only, zero mutations, zero Secrets queried) → `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213/`.
   - Immediately (within 15m window) run `prepare-stage1-draft` → `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213/` (containing `rendered-manifests/`, `plan.json`, `assessment.json`, `authorization.draft.json`, `allowed-signers`, `SIGNING-AND-RUNBOOK.md`).
   - Run `prepare-op-certs-draft` → `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213/` (containing `authorization.draft.json`, `allowed-signers`, `SIGNING-AND-RUNBOOK.md`; keys/CSRs stored strictly outside repo in `~/.config/hexalith-staging-foundation/s414-op-certs-20261213/`).
   - Verify both drafts with `uv run .agents/skills/hexalith-sign-decision/scripts/sign_decision.py prepare --dry-run` (verifies pinned digests, `allowed-signers`, and local Administrator pubkey without writing `authorization.json` or signing).
   - Update `eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md` and this plan file with exact receipts and digests; keep `eng/staging-foundation/inputs.post-428.candidate.json` untouched, Stage 1 **HELD**, and Story 4.14 **`in-progress`**.

**Continuation Execution Tasks (2026-12-13 — Stage 1 & operational-cert prep):**
- [x] `eng/staging-foundation/staging_stage1_prep.py` — implement `observe-target`, `prepare-stage1-draft`, `prepare-op-certs-draft`, and fail-closed `execute-op-certs` / `execute-stage1` with code-pinned Administrator Ed25519 trust anchor and zero edits to `candidate.py` or Story 4.15 pinned files.
- [x] `eng/staging-foundation/test_staging_stage1_prep.py` — add offline behavioral unit tests covering target observation validation/redaction, 3-principal CN-only op-cert draft + `app` exclusion, complete Stage 1 render/plan + draft checks, and fail-closed executor refusals.
- [x] `eng/staging-foundation/CONTINUATION-PACKAGE.md` — update checkpoint text before final render/plan so `candidate.py plan`'s `sources.custodyDesign` digest matches committed bytes verbatim.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213/`, `s414-stage1-access-bootstrap-20261213/`, and `s414-op-certs-20261213/` — collect fresh read-only target observation (zero mutations), run complete offline `candidate.py assess/render/plan` (5 manifests + `plan.json`), generate both still-unsigned Administrator decision drafts (with keys/CSRs strictly in `~/.config/hexalith-staging-foundation/s414-op-certs-20261213/`), and validate both with `sign_decision.py prepare --dry-run`.
- [x] `eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md` and this plan file — record exact receipts, `planSha256`, manifest/CSR digests, and pre-signing prerequisites; run full `eng/staging-foundation` and `eng/staging-secrets` test suites plus `candidate.py assess` exit 2 verification on untouched `inputs.post-428.candidate.json`.

**December 13 completion of preparation.** The read-only [target observation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213/target-observation.json) (`sha256: 8b2731889d4657a0d363782ef5156662e99de11903bed029c3d9c5edf36bfe57`) was observed at `15:32:24Z` and expires at `15:47:24Z`. All 16 expected staging object names were absent, both storage controller UIDs and all three Calico pins matched, and zero Kubernetes mutations or Secret queries occurred. The separate [render input](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213/inputs.stage1-rendered.json) assessed complete offline, producing five manifests and [plan.json](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213/plan.json) with `planSha256: 984024624ed568fea91800c2014e11df09dffb8e242ff3fd13fa085ed9b74e7d`. The only proposed mutation file is `00-access-cluster.yaml` (`sha256: df9c9d565820e2fd91ce5d3107697b1bf5a7031ac3ae0ff95b80f7939ad92fac`).

The [Stage 1 unsigned draft](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213/authorization.draft.json) (`sha256: 42323ffb9069e3ff34c504cd2822ef09b94a64841676dd616af6fdcb553b1ee8`) and [operational-certificates unsigned draft](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213/authorization.draft.json) (`sha256: 52a8c6e3723461f842513718fa34f63f1682a809089e4cac3739b1a9be8dfc7d`) passed structural dry-run signing preparation. The [Administrator handoff](../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#stage-1-and-operational-certificate-drafts) lists all five manifest digests, all three CSR PEM and JSON digests, and the signing prerequisites. Before Stage 1 signing, bind a current external-etcd recovery point and fenced restore, the independent operational observer's issuance readback, and a fresh collision-free target. The observer refresh path verifies the three operational CSR UIDs and certificate fingerprints. The apply and independent observer readbacks are separate operations. Neither executor ran.

Verification passed 142 foundation tests, including eight new preparation tests, and all 48 staging-secrets tests. The preserved `inputs.post-428.candidate.json` returned exit 2 on its expired target. Stage 1 remains **HELD**, approval/live acceptance remain false, application authority remains withheld, and Story 4.14 stays **`in-progress`**.

**Reviewed preparation.** The refreshed [target observation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r2/target-observation.json) has SHA-256 `b867e14d040e52adc87edfbdb20cd5180cd9b4ace5095a69c6167fb6b857cf70`. It ran at `15:52:29Z` and expires at `16:07:29Z`. The current [offline plan](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/plan.json) has `planSha256` `5a5e58bd548058a6ada9497d56e7d2fe86b1e0317293d99853a1c5cc0fb2fdc3`. Both [Stage 1](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/authorization.draft.json) and [operational issuance](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r2/authorization.draft.json) remain unsigned. The drafts above are retained as historical evidence.

Review fixes require a signed public recovery attestation and bind the operational issuance proof to its separate signed decision. Stage 1 uses deadline-bounded, create-only requests on the four exact RBAC documents. The mutation job uses public issuance proof. The independent job supplies its separately held observer credential and confirms the signed target and permission controls.

Independent verification passed all 146 foundation tests and 48 staging-secrets tests. Candidate assessment, render, and planning reproduced the refreshed artifacts byte for byte. Both signing preparation dry-runs passed with a six-minute window, and the original checkpoint still returned exit 2. Stage 1 stays held and Story 4.14 stays in progress.

**December 13 checkpoint after operational issuance.** The [signed issuance decision](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/authorization.json) and [issuance readback](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/issuance-readback.json) cover the shared, environment, and independent observer principals. Offline verification checked the pinned Administrator signature, the signed artifact hashes, and the readback's identity and CSR bindings. The earliest certificate expires at `2026-12-13T20:30:15Z`. The application principal remains unissued and unbound.

The [r3 target observation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r3/target-observation.json) predates issuance and expires at `2026-12-13T16:41:45Z`. All five manifests reproduced byte for byte at the recorded observation time, as did the retained r2 plan. Before signing Stage 1, bind a current Administrator-signed attestation of the external-etcd recovery point and fenced restore, plus a fresh target and collision observation bound to the issuance readback. The separate Stage 1 decision covers only the four cluster RBAC objects. Stage 1 remains held pending that decision and its independent verification. [Administrator handoff](../../../../../eng/staging-foundation/POST-428-ADMINISTRATOR-HANDOFF.md#stage-1-and-operational-certificate-drafts)

The post-issuance offline verification passed all 146 foundation tests and 48 staging-secrets tests. The preserved candidate assessment still returned exit 2.

**December 13 r4 checkpoint. Stage 1 remains HELD.** The
[signed recovery attestation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/current-recovery-point.json)
and [r4 issuance readback](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r4/issuance-readback.json)
passed offline verification. The [r3 refresh refusal](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-recovery-20261213/target-refresh-refusal.json)
reported all three CSRs absent. Their disappearance does not prove revocation.
The [19:29:30Z observation](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r4/target-observation.json)
matches the new CSR UIDs and public keys for the same three usernames. Its
`19:44:30Z` deadline precedes the last r3 expiry at `20:30:16Z`.
Review found that the pinned collector queried an incorrect resource path
for all four admission policies. Only 12 of the 16 lookups support absence.
The inventory cannot clear Stage 1. Before any new attempt, correct and
review the collector, verify the resource path and repeat the observation.

The [r4 Administrator handoff](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4/README.md)
records the overlap, exact digests and next decision requirements. Five manifests
and the [blocked plan](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4/plan.json)
reproduced byte for byte with `planSha256`
`9309a31814ca07f8274344d155d9dfaf29d7817079353fdb014132325c563a36`.
The [unsigned draft](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4/authorization.draft.json)
binds the r4 observer and retains `currentRecoveryPoint: null`. The unmodified
validator checked the [recovery references](../../../../implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4/current-recovery-point.ref.json)
on an in-memory copy. The signed recovery decision pins the earlier handoff
and executor, so both files remain unchanged. No cluster contact, signing or
execution occurred in this offline continuation. Story 4.14 stays `in-progress`
with application authority withheld.

- [x] Reproduce the r4 offline packet, verify the signed public evidence and record the collision and credential holds.
- [x] Test the retained inputs, signatures, overlap and refusal paths without cluster access.

**Continuation Code Map (2026-12-13 — Stage 1 & operational-cert prep):**
- `eng/staging-foundation/candidate.py:36-47,130-131,185-228,695-800` — read-only reuse via CLI/import (`TARGET_FIELDS`, `FILES`, `OFF_HOST_DESIGN`, `assess`, `render`, `plan`); do NOT modify.
- `eng/staging-foundation/test_candidate.py:87-270,515-530` — asserts `inputs.post-428.candidate.json` remains blocked on expired `target`, preserves 6 `SOURCE_PINS`, and forbids process/network imports in `candidate.py`; keep `inputs.post-428.candidate.json` untouched.
- `.agents/skills/hexalith-sign-decision/scripts/sign_decision.py:107-191,268-303` — exact `administratorSignatory`, `allowed-signers`, `artifacts`, and `prerequisiteEvidence` schema contract for both drafts.
- `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-read-only-inventory-20261212t163825z/observation.json` — native kubeconfig (`~/.config/hexalith/node1-native-admin-20261206.kubeconfig`), server `https://192.168.1.30:6443`, `kubeSystemUid` `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `caPemSha256` `6d694314b130ce94db7648c3c677f94ca5c9be7137c0cc8f7e8dbc69c50f9379`.
- `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/authorization.draft.json` and `s414-scaleway-custody-rehearsal-20261213/authorization.draft.json` — canonical unsigned draft conventions.
- `eng/staging-secrets/source-evidence.json:89-141` — six Story 4.15 pinned files (`APPROVAL-PACKAGE.md`, `inputs.resolved.json`, `MISSING-INPUTS.md`, `DEPENDENCY-DIRECTION.md`, `render.py`, `apply-plan.json`); NEVER modify.

**Continuation Verification Commands (2026-12-13 — Stage 1 & operational-cert prep):**
- `python3 -B -m unittest discover -s eng/staging-foundation -v` — all foundation tests (including `test_staging_stage1_prep.py` and `test_candidate.py` blocked-checkpoint assertions) pass with zero skips/failures.
- `python3 -B -m unittest discover -s eng/staging-secrets -v` — all 48 secrets tests and 6 Story 4.15 source pins pass unchanged.
- `python3 -B eng/staging-foundation/candidate.py assess --inputs eng/staging-foundation/inputs.post-428.candidate.json` — exits 2 (offline blocked checkpoint preserved).
- `run-with-temp uv run .agents/skills/hexalith-sign-decision/scripts/sign_decision.py prepare --dry-run --window-hours 0.1 _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r4 _bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r4` — passed the structural check for 16 Stage 1 and 3 operational issuance references. Keep `--dry-run` for both retained directories. This check grants no authority and does not check target freshness.

The superseded r1 dry-run for `s414-op-certs-20261213` and
`s414-stage1-access-bootstrap-20261213` now refuses the reviewed executor
change. The original packets pin `staging_stage1_prep.py` at
`ba78a529c7e020fd42910c3b30ab3e1cf886e90f1e9c83f9f62add0b36e28d2c`.
The reviewed executor is `0034fb0cc4aed1c075bfad6eb59eb96edc37c5af353e162357fb48e381e01bc8`.
Both r1 drafts remain unchanged.

The r4 check passed 149 foundation tests and 48 staging-secrets tests.
The preserved checkpoint refused assessment, rendering and planning with
exit 2 for the expired target and created no manifest directory.
The separate Timesheets regression suite passed 52 tests and skipped 24
chart tests because the qualified Helm binary was unavailable.

## December 14 offline collision collector correction

The [supplemental collision collector](../../../../../eng/staging-foundation/staging_stage1_collision_inventory.py)
includes the four policies at `validatingadmissionpolicies` and all twelve
other names from the r4 inventory. For each name it requires a successful,
complete, correctly typed and empty list from the exact `metadata.name`
selector. An API error, including `NotFound` for an unavailable route,
produces no receipt. The collector brackets the inventory with native
target and identity checks. The receipt expires 15 minutes after collection
starts. Its offline `scope` command prints the expected reads without opening
a native client.

Stage 1 remains **HELD**. The supplemental receipt has a distinct schema
and grants no authority. A separately reviewed successor must bind fresh
collision and full target evidence, repeat the corrected check before
submission, verify the disposition of earlier credentials, bind the current
operational certificates and require a current signed recovery attestation
for the entire decision window. The r4 observation expired on December 13 at
`19:44:30Z`. Every r4 operational certificate has expired, with the earliest
expiry on December 13 at `23:29:14Z`. Stage 1 requires fresh authorized
operational issuance and readback. The retained recovery attestation expires
on December 14 at `17:45:39Z`. The separate signed Stage 1 decision still covers only the four
cluster RBAC objects, with an independent observer readback. Story 4.14 stays
`in-progress`, with namespace creation and application authority withheld.

Offline verification passed 153 foundation and 48 staging-secrets tests.
The preserved checkpoint still refused assessment, rendering and planning
with exit 2 and created no manifest directory. The Timesheets suite passed
52 tests and skipped 24 Helm-dependent tests. The retained r4 source and
evidence bytes were preserved. No Kubernetes API contact, signing or
execution occurred.

- [x] Add the corrected supplemental collision collector and verify its offline refusal and expiry paths.

## December 14 successor Stage 1 packet

The current full Build continuation covers the offline packet only. The older
sections remain historical context. The user authorized an additive successor
and explicitly kept Stage 1 held. The live story stays `in-progress`.
The successor work started from `c495cbbff8c987ae578bf3f374436a25808c9943`.

- [x] `eng/staging-foundation/staging_stage1_successor.py` composes a new
  full target observation using the qualified native-client helpers and
  `staging_stage1_collision_inventory.collect_collisions` directly, between
  the target/actor checks. Keep the existing Gateway, controller, RBAC, TLS,
  tool and CSR evidence, and bind the actual source bytes and fresh issuance
  readback. The target receipt must have a distinct version and an expiry
  bounded by collection start plus 15 minutes. A legacy target or supplemental
  collision receipt alone cannot satisfy it.
- [x] The successor provides offline packet validation and the
  read-only pre-submission check for a later authorized operator. Validate
  the exact typed request and absence evidence for all 16 names, fresh target
  and issuance fingerprints/CSR metadata, exact target identity and source
  bindings, exact access-bootstrap manifest and plan, current signed recovery
  and earlier credential disposition for the proposed window. Repeat all 16
  checks with target and actor bracketed immediately before submission.
  Resource versions may advance between cuts. Missing or stale evidence,
  identity drift, API errors and pagination must block. The successor has no
  mutation, issue, or signing entry point. Keep validation available on local
  input with no native client. Decision authority and independent readback
  remain separate gates.
- [x] Prepared `eng/staging-foundation/STAGE-1-SUCCESSOR-HANDOFF.md` and an
  unsigned packet and separate decision template in the same directory. The
  templates record the four exact scoped object identities with null windows,
  uncollected evidence and authorization withheld. Explain that the Administrator reviews the
  offline packet, confirms earlier credential expiry or effective fencing and
  custody, separately authorizes fresh operational issuance and readback,
  collects a fresh full target, and verifies signed recovery covering the
  proposed window before separately signing Stage 1. Include the corrected
  pre-submission timing, clear stop directions and independent readback.
  Keep the r4 artifacts, byte-pinned historical executor and handoff, checkpoint,
  and ticket status unchanged. Link the successor from the foundation README.
- [x] `eng/staging-foundation/test_staging_stage1_successor.py` exercises
  the new observer and pre-submission path against fake native clients only.
  Assert complete success in a controlled fixture and refusal for missing,
  legacy, stale, malformed, route-failed, paginated, or colliding evidence,
  a credential/window mismatch, and missing or stale recovery. Assert that
  blocked paths do not release Stage 1 or contact a native client when local
  evidence is already insufficient.

### Successor verification

- `run-with-temp python3 -B -m unittest discover -s eng/staging-foundation -v`
- `run-with-temp python3 -B -m unittest discover -s eng/staging-secrets -v`
- Verify exact r4 files, the historical executor/handoff and canonical
  checkpoint against the current Git baseline. Exercise the new offline CLI
  against the committed template and require a refusal. Run `git diff --check`.

After thorough review, all 166 foundation and 48 staging-secrets tests passed.
The successor refused the empty template with exit 2 and emitted no receipt.
The previous candidate refused assessment, rendering and planning with exit 2
and produced no manifest directory. The r4 and recovery artifacts and their
pinned sources matched the continuation baseline. The offline slice is built.
Stage 1 remains held pending fresh authorized operational issuance and
readback, fresh target evidence, recovery verification for the proposed
window, a separate four-object decision and independent readback.

## Code Map

All implementation paths below are under `eng/staging-foundation/`.

- `preflight.py`, `cni_probe.py` — reuse quantities and attempt ownership; live target, peer-health control and log provenance remain unqualified.
- `UNBLOCKING-REPORT.md`, `MISSING-INPUTS.md` — exact decisions and enforcement gaps; `OFFLINE-HARDENING-HANDOFF.md` records completed scope.
- `render.py:199,212,293` — pinned quota/plan limitations; preserve bytes. `eng/staging-secrets/source-evidence.json` identifies six pins.
- `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-retire-kubesphere-without-changing-workload-data-plan.md:1594` — stopped attempt expired 2026-11-01T23:00:00Z; no accepted retirement/upgrade.

## Tasks & Acceptance

**Execution:**
- [x] `inputs.candidate.json` — record selected values, source/decision provenance and all unresolved operational facts; no synthetic identity, evidence, service or image.
- [x] `candidate.py` — stdlib-only assess/render/plan entrypoints. Reuse preflight quantity checks; preserve renderer bytes. Render AR-32 layers including OpenEBS annotations, narrowly scoped native admission, explicit RBAC, per-service policies and quotas including temporary storage. Bind plans to exact input/manifest bytes, ordered identities and server/UID/CA/tool metadata; never add an executable dispatcher. Block incomplete input before writing; distinguish offline completeness from dependency/live acceptance. Validate evidence paths/hashes without treating their contents as authenticated runtime proof.
- [x] `candidate_probe.py` — additive proposal/evaluator using existing probe helpers, fresh attempt/namespace ownership and finite cleanup. Test both peers before and after independent deny phases, with strict attempt/Pod UID/phase identity; authenticate no caller-supplied log and qualify no action/cleanup offline.
- [x] `test_candidate.py`, `test_candidate_probe.py` — meaningful positive and refusal cases for every matrix row; verify bytes, layer/role boundaries, controller-compatible binding, network peers, quantity/capacity declarations, no process/network calls and historical source pins. Static CEL inspection is not runtime CEL proof; document that limit.
- [x] `CONTINUATION-PACKAGE.md`, `README.md` — explain selected values, remaining facts, exact stage ownership, provider bootstrap/TLS proof, verification, forward recovery and separately required operational authorization. Link the additive entrypoint without editing historical pins.
- [x] `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` — retain in-progress until every original live criterion has accepted evidence.

**Acceptance Criteria:**
- Given unresolved facts, when preparation runs, then qualification refuses with exact missing inputs and no manifest output.
- Given selected definitions, when validated, then storage, priority, permission and network bypasses have meaningful coverage.
- Given only offline or scoped upstream passes, when assessed, then approval/live acceptance remain false and 4.14 stays in-progress; probe and dependency failures never qualify deployment.


Review-driven implementation corrections (all paths under `eng/staging-foundation/`):

- `candidate_probe.py`: derive collision/cleanup identity-read proposals from a supplied qualified public target binding and exact observer principal, never the historical fixed context. Render narrowly scoped read-only per-attempt observer Role/RoleBinding (Pods/logs, Services/endpoints, EndpointSlices and policies; no exec, impersonation or mutation). These target/observer inputs are required facts, remain unverified offline, and are never defaulted. Validate their public shape/freshness consistently with the candidate path. Keep all action/acceptance flags false. Set every probe Pod's staging PriorityClass and Never preemption explicitly. Creation freshness applies at proposal time; result evaluation uses the finite attempt window. Validate nested metadata types; cleanup requires created <= inventory observation <= now and permits later cleanup of an expired attempt.
- `candidate.py`: reject deploy/observer/Administrator ServiceAccounts located in either workload namespace; close data-service input fields and project only public TLS-contract fields; reject additional APP-to-DATA flows that bypass the authoritative native-TLS service inventory. Validate Kubernetes label key/value syntax and string namespace names. For literal-only DNS peers, require exact coverage of declared resolver addresses; selector/NAT paths remain explicitly unqualified until live evidence. Correct Dapr ownership against architecture lines 143/260–261: application package Configurations, WorkflowAccessPolicies, Subscriptions and Resiliencies belong to its approved inventory; Components/HTTPEndpoints/MCPServers remain environment-owned.
- `test_candidate.py`, `test_candidate_probe.py`: exercise each refusal above; assert exact RoleBinding/ClusterRoleBinding role-to-principal mappings, both directions of each service and additional flow, per-attempt read-only observer grants, probe target binding, priority, valid attempts older than five minutes, malformed metadata and cleanup time ordering. Keep all historical/current tests and source pins.
- `CONTINUATION-PACKAGE.md`, `README.md`: document the corrected probe request shape, observation authority, actual unknown facts and static-versus-runtime verification limits. No new policy service, credential issuer or executor.

Prior generation reference: `/tmp/story414-reviewed-generation-qqd5k625/generation.diff` and the adjacent source files. These are preservation references, not authority; re-derive from this amended spec and remove every known-bad state below.

## Implementation Notes

Planning facts: four human-only decision groups; later cluster/configuration and resource lifecycle effects; proposed footprint of four additive files plus justified status tracking. Design depends on answers. Initially clean on main; no cluster request or collector run.

Investigation: 44 foundation and 48 staging-secrets tests pass, including source pins. No newer evidence resolves nulls or accepts dependencies. Implementation has not started. A concurrent Folders submodule change appeared during investigation and was left untouched.

2026-11-02 approval: the user selected all recommendations. The bounded offline implementation is authorized; missing real facts are required outputs/blockers, not unanswered design choices. Main advanced concurrently to `38de4c15aa5990d169cd20be34e37ef6cc823491`; the original canonical baseline is preserved. Builds, ChatBot and Folders gitlinks/worktrees are unrelated and must be left untouched. Additional candidate defaults and implementation details are recorded explicitly, never promoted to operational facts. Implement only this package; keep the sprint story in-progress even when this scoped spec is done.

2026-11-02 implementation: added candidate inputs, stdlib assessment/render/byte-bound blocked plan, independent-direction CNI proposal/evaluator, 37 tests and current continuation documentation. Five manifest files separate cluster grants, admission, shared namespaces/classes, namespaced grants and environment policies. Application roles remain unbound; observer uses SubjectAccessReview without impersonation. All six historical source pins match. Parent read the implementation diff and independently verified 81 foundation tests and 48 staging-secrets tests; no skips/failures. Matrix coverage: current refusal, deterministic/tampered manifests, static storage/priority/protected-object definitions, probe identity/controls/replay failures, dependency claims remaining unaccepted, and stale target/attempt refusals all ran. Static CEL assertions remain explicitly limited and do not establish API type-check or runtime proof. The scoped package is implemented; sprint 4.14 remains in-progress.

2026-11-02 review re-derivation: all 18 logged findings are corrected in the new generation. Parent read the archived implementation plus the complete correction diff, regenerated the full candidate diff, and independently ran all 95 foundation and 48 staging-secrets tests with no failures/skips. Matrix coverage includes the 14 added regression tests for target/observer binding, read-only probe grants and priority, selectors/DNS, service-field and plaintext-flow refusals, exact role bindings, ingress/additional flows, Dapr ownership and probe timing/metadata. Current inputs still refuse with 53 problems, no manifest output; source pins and sprint status remain unchanged.

2026-11-02 final patch verification: all 17 second-review findings are patched with no new top-level function arguments or CLI operations. The existing phase record now includes marked measurements and policy UID/spec fingerprints; Namespace observations carry a saved DNS fingerprint whose provenance remains unverified. Normal controller resources are attributed separately, never treated as attempt-owned. Parent inspected code/test/documentation deltas and independently passed 107 foundation tests plus 48 staging-secrets tests (155 total; zero failures/errors/skips), then checked scoped whitespace. All six historical pins remain exact. No generated command or cluster operation ran. Full test transcript is retained locally at `/tmp/story414-final-foundation-tests.log`. Live CEL/RBAC, image/deadline/fsGroup behavior, DNS/CNI/TLS, encryption/custody and actual dependency acceptance remain separately required.

Completion: this scoped offline spec is done. Sprint Story 4.14 remains `in-progress` under the approved frozen boundary; the workflow's ordinary review synchronization is intentionally not applied to the broader live story. No review work was deferred.

## Spec Change Log


2026-11-02 review loop 1: BH-3/BH-5/EH-3 exposed missing probe target/observer inputs in the non-frozen implementation handoff. Code was archived and reverted before re-derivation; the handoff now requires qualified public target metadata and exact per-attempt read-only observer grants. Known-bad states to eliminate also include workload-namespace privileged ServiceAccounts, credential-bearing service objects, undeclared plaintext APP-to-DATA flows, missing probe priority, inconsistent DNS/invalid selectors, malformed metadata crashes, incorrect freshness/cleanup time checks, Dapr ownership drift and the three verified coverage gaps. KEEP: stdlib-only implementation; preserved six pins; approved budgets and unresolved real facts; five ordered layer files; unbound application role; SAR-only observer without impersonation; source/input/manifest hash binding; independent-direction probe phases with restored positive controls; every offline action/live/acceptance flag false. Frozen approved intent is unchanged.

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| BH-1 | high | patch | Accepted data-namespace shared ServiceAccount can be mounted by environment-created Pods, crossing the layer boundary; reproduced with complete synthetic inputs. |
| BH-2 | high | patch | An extra password field passes assessment and reaches the rendered TLS ConfigMap; reproduced with a sentinel, requiring closed fields and explicit projection. |
| BH-3 | medium | bad_spec | Probe collision/cleanup argv retain jpiquot@local although candidate targets are supplied separately; the handoff lacked required probe target binding. |
| BH-4 | medium | patch | All generated probe Pods omit priorityClassName and can inherit a cluster default outside staging admission; inspected all three Pods. |
| BH-5 | medium | bad_spec | Foundation observer grants cover only two namespaces; dynamic probe namespace has no observer Role/Binding or endpoint/log access. Handoff omitted these required facts/grants. |
| BH-6 | medium | patch | Evaluation rejects a six-minute-old attempt despite a valid twenty-minute deadline; reproduced. Creation freshness must not shorten the existing attempt window. |
| BH-7 | medium | patch | Literal resolver address and literal peer can differ while offlineComplete remains true; reproduced with two distinct IPs. |
| BH-8 | medium | patch | Selector strings with spaces pass and render invalid Kubernetes selectors; reproduced. Namespace identity values also need strict string syntax. |
| BH-9 | medium | patch | Observed metadata=[] causes AttributeError rather than a structured refusal; reproduced. Inventory metadata has the same unchecked access. |
| BH-10 | medium | patch | Cleanup returns a proposal for a creation timestamp five minutes after its inventory observation; reproduced. |
| EH-1 | medium | patch | Additional APP-to-DATA port 12345, absent from the TLS service inventory, passes assessment and renders allowances; reproduced. |
| EH-2 | high | patch | Same independently reported credential-field copy as BH-2; whole service object reaches ConfigMap. |
| EH-3 | medium | bad_spec | Same independently reported historical probe context as BH-3; new target/observer handoff is required. |
| EH-4 | medium | patch | Same independently reported metadata type crash as BH-9; validate before dictionary access. |
| VG-1 | medium | patch | Pre-verified mutation points observer binding at shared role and all 81 tests pass; exact role/subject mapping assertions are missing. |
| VG-2 | medium | patch | Pre-verified removal of every service ingress policy leaves all 81 tests green; assert each destination namespace, peer, selector and TLS port. |
| VG-3 | medium | patch | Pre-verified omission of additionalFlows from rendering leaves all 81 tests green; assert both policies for the declared replication flow. |
| Parent-1 | medium | patch | Application inventory rejects all Dapr kinds while APP environment role owns configurations/resiliencies/subscriptions, contradicting architecture release-tier ownership at lines 143/260–261; correct the fixed kind assignments. |



Second review, 2026-11-02. Each item is a direct validation, template, existing phase-record consistency or test correction; no new CLI operation or required top-level function argument is needed. The prior generation remains preserved; all patches retain the frozen intent and blocked live boundary.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| BH2-1 | medium | patch | A complete inventory with Kubernetes-created default ServiceAccount is rejected; normal root CA, endpoint and event objects also need explicit controller/resource attribution without treating them as attempt-owned. |
| BH2-2 | medium | patch | Wildcard observer Role rules pass cleanup inventory validation unchanged; reproduced. Existing reviewed Role/Binding, Service and policy fields must be compared, preserving legitimate API defaults. |
| BH2-3 | medium | patch | An observer ServiceAccount in the dynamic probe namespace passes proposal validation; probe creation authority could assume it. Reject that same namespace. |
| BH2-4 | medium | patch | Malformed IPv6 and DNS origins [:::], a..b and - pass assessment; reproduced. Validate actual host/address syntax. |
| BH2-5 | medium | patch | Service name a..b passes and becomes invalid NetworkPolicy names; reproduced. Reuse strict DNS-subdomain validation across object-name fields. |
| BH2-6 | medium | patch | Image !@sha256:<64 hex> passes candidate and probe checks; reproduced. Validate a supported repository-reference syntax as well as digest. |
| BH2-7 | medium | patch | Probe uses inherited root-owned emptyDir with UID/GID 65532 and no fsGroup; source confirms missing volume group ownership despite promised writable scratch. |
| BH2-8 | medium | patch | activeDeadlineSeconds is relative to Pod start, so proposal-time subtraction cannot enforce absolute cleanup time after delayed scheduling; add a small absolute-deadline payload guard and distinguish both bounds. |
| BH2-9 | medium | patch | Client only sleeps; proposal contains phase expectations but no bounded connection payload/collection procedure. Add blocked per-phase command data and explicit collection authority, without a dispatcher or running it. |
| BH2-10 | medium | patch | Phase records lack observed policy identities/spec hashes, so incorrect direction can retain matching labels/outcomes. Bind consistency to the already proposed phase policy identities/specifications; all observations remain unverified. |
| EH2-1 | high | patch | system:anonymous passes observer/deploy principal validation; reproduced. Bindings must never grant anonymous authority. |
| EH2-2 | medium | patch | Independent duplicate of BH2-5, verified by the invalid generated allow-a..b policy names. |
| EH2-3 | medium | patch | Numeric CIDR 1234 with resolver 0.0.4.210 passes assessment and renders a non-string CIDR; reproduced. Require canonical string host CIDRs. |
| EH2-4 | medium | patch | Pod CEL accepts emptyDir sizeLimit=0 because only an upper bound is checked; Kubernetes eviction code requires size.Sign()==1. Require a strictly positive limit too. |
| VG2-1 | medium | patch | Pre-verified mutation assigns environment stage to shared principal and all 95 tests pass. Assert explicit expected stage/identity/manifest mappings independent of generated fields. |
| VG2-2 | medium | patch | Pre-verified CLI mutation returns success for inconsistent evaluation and all 95 tests pass. Test request-file CLI success/refusal status and emitted false live flags. |
| Parent-2 | medium | patch | Mixed selector/IP DNS paths accept unspecified/multicast resolver addresses; require real non-unspecified/non-multicast IP strings even where translation remains unqualified. |
| Storage path review, 2026-12-08 | medium | patch | Embedded NUL reached the offline manifest from the path guard. Reject it in the same guard as doubled leading slashes and verify all four fields before rendering. |
| Q-1 (2026-12-13) Unpinned `allowed-signers` trust anchor | high | patch | Both `staging_mount_guard.sh:210-234` and `staging_custody_rehearsal.py:1591-1628` read `allowed-signers` from caller-supplied `--auth-dir` without pinning the Administrator Ed25519 public key (`AAAAC3NzaC1lZDI1NTE5AAAAIL0Kt34ByT8WvAx325SbxYRNLKBZ3ggbgWomqD1nCHq4`), allowing a throwaway keypair in `--auth-dir` to pass signature verification. |
| Q-2 (2026-12-13) `cleanup_bind()` disables `set -e` and lacks `trap` | high | patch | `staging_mount_guard.sh:376-411,617-626` calls `set +e` inside `cleanup_bind()` without restoring `set -e` and invokes it on the normal mounted path before `install` and `systemctl` commands (lines 622-625), silently ignoring install/enable failures and leaking `$tmp_bind` on early `find` errors. |
| Q-3 (2026-12-13) Unreachable post-mount cleanup in `cmd_open()` | high | patch | `staging_mount_guard.sh:683-687` guards `verify_mounted_staging` with `if !`, but `verify_mounted_staging` calls `refuse` (`exit 1`) in the current shell, making `umount` and `cryptsetup close` unreachable dead code on post-mount check failure. |
| Q-4 (2026-12-13) Non-recovery `user_id:97a06b64-82d5-47bc-8642-06f84b86db99` omitted from `DenyNonRecoveryAppsStagingStorage` | high | patch | Live `IndependentValidatorReadOnly` grants `s3:GetObject` on `hexalith-recovery-points/*` to both `application_id:406da2fa-...` and `user_id:97a06b64-82d5-47bc-8642-06f84b86db99`, but `build_bucket_policy()` (`staging_custody_rehearsal.py:471-482`) and `proposed-bucket-policy.json` only deny the 7 `application_id:*` apps and `_MockScalewayState` omitted that user. |
| Q-5 (2026-12-13) `run_execute_authorized()` fails to fail closed on Object Lock, denials, and Audit Trail, and accepts 400/404/405 | high | patch | `staging_custody_rehearsal.py:1929-1956,2024-2041` omits live `COMPLIANCE` >=30d validation, never raises on `allDenied=False` or `auditTrail httpStatus != 200`, sends `PUT ?retention`/`?policy` without `Content-MD5` (using hardcoded `2026-12-14`) while counting `400` as denied, and sends invalid `DELETE .../events` while counting `404`/`405` as denied. |
| Q-6 (2026-12-13) Live negative denial matrix skips required principals, misses `SCW_*` env files, and omits `PUT`/`DELETE`/KMS `decrypt` | medium | patch | `staging_custody_rehearsal.py:1957-1972` silently skips missing `writer.env`/`validator.env`, reads only `AWS_*` keys, probes only `GET`, and omits IAM rule verification for remaining non-recovery apps and routine K8s/node custody boundary checks. |
| Q-7 (2026-12-13) `run_execute_authorized()` skips signed target/preflight bindings and reuses existing IAM/custody resources unverified | high | patch | `staging_custody_rehearsal.py:1651-1665,1717-1846,2014-2018` skips validating signed `organizationId`/`iamPermissions`/`kmsKey*`/`objectLock*`/artifact digests, preflight KMS/versioning/Object-Lock invariants, existing IAM policy rules via `/iam/v1alpha1/rules`, existing `credentials.env` `0700`/`0600` & key ownership, and post-`PUT` bucket policy readback. |
| Q-8 (2026-12-13) Lab path guard allows parent symlinks escaping `/tmp/`/`/run/` and host auth omits non-UUID `pinnedIdentities` | medium | patch | `staging_mount_guard.sh:99-113,299-307` checks lexical `/tmp/*|/run/*` without `realpath -m`, allowing symlink escape, and `verify_authorization()` validates only the 4 UUIDs while omitting `productionPath`, `imageDir`, `imagePath`, `imageBytes`, `targetPath`, and `mapperName`. |


Stage 1 preparation quick review, 2026-12-13.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Stage 1 story status during review | false | reject | The plan enters review for the BMAD lens. Its continuation and completion keep the operational story in progress and Stage 1 held. |
| Current recovery verification | high | patch | The executor checked only expiry, hashes and selected flags. The retained recovery contract also verifies capture time, immutable custody, snapshot identifiers, and a distinct, fenced restore target. |
| Observer custody | high | patch | The apply job previously loaded the observer kubeconfig from the same directory used during issuance. Validate public proof in the apply job and load the independently held credential only in readback. |
| Operational issuance authority | high | patch | CSR identity readback proved existence without binding the authorization document and signature used for issuance. |
| Signed source revision | medium | patch | The drafts already bound the working-tree bytes separately. The signed Git base could still differ from the target receipt because the check tested only its format. |
| Readback serving certificate | medium | patch | The observer checked consistency across readback without checking the serving certificate and SANs against the signed observation. |
| Effective permission checks | high | patch | A single named Secret read and selected creates omitted other read and write verbs. The non-Calico inherited role rules could also change without changing their binding names. |
| Collision and authorization deadline | high | patch | Server-side apply could update a resource created after the absence check. Fixed process timeouts could outlast the remaining window. |
| Signed issuance operation scope | high | patch | The executor checked the CSR and principal inventory without enforcing the signed operation description. |
| Signing window guidance | medium | patch | The signer defaults to two hours. The decision must fit within the observation window, so the runbook needs an explicit short window and a refresh when too little time remains. |

December 13 r4 offline review. The handoff and regression tests can be
corrected in this cut. The signed recovery and issuance decisions bind
the earlier executor, the custody decision binds its rehearsal script,
and the retained plan binds its candidate sources. The
[follow-up ledger](../../../deferred-work.md) records the source corrections
for a successor. Do not execute this packet.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| r4 policy inventory | high | patch | The collector at `staging_stage1_prep.py:70` forms `validatingadmissionpolicys`. A missing route and a missing object both yield the recorded `NotFound`, so the handoff withdraws all four policy claims. |
| Prior certificate overlap | high | patch | `validate_stage1` checks the current issuance alone. The tests and handoff now distinguish successful offline validation from evidence that the earlier certificates cannot use the same grants. |
| Stage-specific identities | high | patch | The plan's `principalEvidence` points to December 12 qualification identities. The r4 readback records new fingerprints, so the handoff requires current operational bindings before use. |
| Signed issuance artifacts | medium | patch | `issuance_receipt` checks signature, target and requests but omits the two signed artifact digests. Replay both authorizations with `verify_authorization` at their readback times. |
| Incomplete permission responses | high | defer | The pinned observer defaults a missing `allowed` to false. An empty status can count as a denial in `permission_readback`. |
| Observer timing | medium | defer | The executor checks time before writing, but the independent receipt omits the observation time. Decision and plan hashes alone cannot establish when it was collected. |
| Audit export request | medium | defer | The signed rehearsal script omits the region in the export request. The custody receipt records HTTP 400 followed by a separate corrected check. |
| Retention threshold | high | defer | The revised rehearsal requests 30 days plus five minutes but accepts a readback of 29 days and 12 hours. The signed decision specifies 30 days. |
| Audit correlation | medium | defer | The rehearsal accepts a successful HTTP response even with an empty or unrelated event list. A future receipt needs events attributable to that exercise. |
| Probe chronology | medium | defer | The accepted fixture measures phases 50 to 30 seconds before evaluation but observes the target only five seconds before evaluation. The evaluator bounds the phases by creation and cleanup alone. |

December 14 quick review of the supplemental collision collector.

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Superseded refresh guidance | medium | patch | The signed handoff still references the legacy collector. The current guide marks its refresh and pre-submission check as superseded and preserves the signed source. |
| Collision evidence expiry | medium | patch | The prior deadline could admit checks older than 15 minutes. Expiry now starts at collection, with a timed regression test. |
| Expired operational certificates | medium | patch | The r4 batch expired on December 13. The successor handoff now requires fresh authorized issuance and readback. |
| Read-only authorization input | false | rejected | The current procedure requires Administrator approval to run a read-only observation. The collector authenticates as the pinned Administrator and its evidence grants no execution authority. The separate signed execution decision applies to the four RBAC creates. |

December 14 thorough review of the successor packet.

| Finding | Verdict | Route | Evidence and resolution |
|---|---|---|---|
| Blind review status | low | patch | The plan entered `in-review` for Build review. Return the plan to `in-progress` with the operational story entry untouched. |
| Blind pre-dry-run gate | medium | patch | The first runbook draft placed signature and live target verification after server dry-run. Require the same check before dry-run and repeat it immediately before create. |
| Blind Gateway and controller drift | medium | patch | The previous repeat cut omitted Gateway CRD and controller identities. Recheck presence and UIDs while allowing resource versions to advance. |
| Blind native request deadline | medium | patch | Entry and exit checks alone allowed later API requests to start after expiry. Use the existing bounded native transport for repeat reads. |
| Blind earlier issuance keys | medium | patch | December 8 and 12 issuance authorizations supply public key digests that the first implementation omitted. Compare those and the earlier CSR UIDs as well. |
| Blind earlier expired CSR custody | medium | patch | An expired CSR outside retained history could pass without disposition. Require a matching disposition for every earlier issued credential seen in either cut. |
| Blind fence specificity | medium | patch | Matching public identifiers only determine the scope of the fence claim. The handoff requires the Administrator to review enforcement for the earlier fingerprint and a positive control for the current credential. |
| Blind exact manifest read | medium | patch | The manifest is read for its reference and again for plan reconstruction. Compare the verified buffer to the plan's digest and byte count. |
| Blind public receipt fields | medium | patch | Extra issuance fields could be repeated in validation output. Accept only the known public certificate fields. |
| Blind independent readback | medium | patch | Specify the exact observer credential and target, object content and ownership, explicit permission results and required receipt bindings. |
| Blind decision rejection test | medium | patch | Packet refusals occurred before decision checks. Exercise invalid signature and mismatched digest with an otherwise valid packet. |
| Edge exact manifest read | medium | patch | Independently observed the two-read discrepancy. Bind the verified manifest buffer to the reconstructed plan. |
| Edge expired earlier CSR | medium | patch | Independently observed the missing disposition case. Check all visible issued earlier credentials even after expiry. |
| Edge extra certificate fields | medium | patch | Independently observed that extra fields reached public output. Check the exact certificate field set. |
| Edge active request deadline | medium | patch | Independently observed that the repeat cut lacked a per-request deadline. Cap native requests by the signed end time. |
| Edge Gateway or controller replacement | medium | patch | Independently observed that changed supporting identities could pass. Recheck their immutable UIDs and Gateway presence. |
| Edge review status | low | patch | The plan's review transition ends with its earlier `in-progress` status. |
| Verification gap exact collision route | medium | patch | Missing and malformed entries did not exercise a wrong route in an otherwise complete receipt. Add a refusal for the incorrect route. |
| Verification gap supporting pagination | medium | patch | Admission-list pagination tests did not cover a partial RBAC list. Refuse an incomplete supporting list in both cuts. |
| Verification gap separate decision | medium | patch | An invalid signature or wrong digest with a complete packet must refuse before opening a native client. |
| Verification gap live CSR replacement | medium | patch | Saved receipt alteration tested a different boundary. Exercise changed live CSR metadata on the repeat cut. |
| Verification gap start-based expiry | medium | patch | A frozen clock could not distinguish collection start and end. Advance the fixture clock and assert the start-based deadline. |
| Verification gap recovery window | medium | patch | An already stale attestation was covered, but one expiring mid-window was not. Test both. |
| Verification review status | low | patch | Restore the plan's `in-progress` status after review. |
| Verification fixed CSR names | medium | patch | Same-name CSRs block create-only issuance even after certificate expiry. The handoff lists the exact names and makes their fresh preflight explicit. |
| Intent alignment submission boundary | false | rejected | The requested offline slice ends at the checked packet and read-only pre-submission API. A future authorized submission sequence must call the gate before create. |
| Intent alignment decision template | medium | patch | The packet template and a prose decision schema served different roles. Supply a separate machine-readable unsigned authorization template as well. |
| Intent alignment review status | low | patch | The review state is temporary. Keep the final plan and live story in progress. |


## Verification

- `python3 -B -m unittest discover -s eng/staging-foundation -v` — 44 passed on the recorded baseline.
- `python3 -B -m unittest discover -s eng/staging-secrets -v` — 48 passed on the recorded baseline.
- Re-run both suites and new candidate tests after changes; runtime evidence remains separate.

Final verification: `python3 -B -m unittest discover -s eng/staging-foundation -v` — 107 passed; `python3 -B -m unittest discover -s eng/staging-secrets -q` — 48 passed. Current `candidate.py render` refuses with exit 2, empty stdout and no manifest directory; the candidate reports 53 unresolved facts. This completes only the approved offline package.

## v6 story contract

As a Platform maintainer,
I want staging's application and data namespaces with enforced pod, network and storage isolation,
So that staging workloads are confined before any release runs there.

**Repo:** Hexalith.Platform (operations repository definitions) · **Covers:** FR-10, NFR-3, AR-23, AR-30, AR-32

**Acceptance Criteria:**

**Given** the [approved staging foundation sequence](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#ordered-owners-and-acceptance-boundaries) and accepted urgent infrastructure prerequisites
**When** Administrator authorizes the exact foundation apply
**Then** the shared-infrastructure identity creates the staging application and data namespaces, StorageClass and PriorityClass, and Administrator establishes the reviewed environment-identity grants
**And** the environment-layer identity applies only its forward-only resources inside that foundation, including staging's own data-service instances and persistent volumes

**Given** both namespaces
**When** inspected
**Then** Pod Security `restricted` is enforced, default-deny ingress and egress NetworkPolicies are applied, and a test proves the CNI enforces them
**And** staging runs under quotas and limits, with a lower PriorityClass than production will have

**Given** storage
**When** a claim is made
**Then** it binds only through staging's StorageClass
**And** quotas deny staging the production StorageClass
**And** volumes use node-level encryption under qualified recovery custody, using Administrator/deputy custody or the [sole-operator off-host recovery authority](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#sole-operator-custody-and-acceptance)

**Given** the sole-operator custody mode
**When** the Administrator records foundation acceptance
**Then** authenticated evidence demonstrates a fenced off-host restore through the separate recovery authority, denial for routine credentials, and the foundation controls observed by a read-only verifier outside the apply job

**Given** data services
**When** connected
**Then** they use native TLS where the provider supports it, including CloudNativePG

**Given** the per-job application deploy identity
**When** inspected
**Then** it cannot write the data namespace or any environment-layer object

**Given** the urgent infrastructure work
**When** staging namespaces are first created
**Then** 4.1, 4.2, 4.3, 4.27 and 4.28 have accepted evidence, including the qualified private Rancher baseline and independent native access
**And** all existing namespace, storage, pod, network and identity-isolation criteria still apply.

## Prior builds

### [spec-4-14-harden-offline-foundation-gates.md](../../../archive-v6/spec-4-14-harden-offline-foundation-gates.md)

- Original build status: done.
- Recorded baseline: 127d0862986a96e89f22538041804924fd1dd057.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 4.14's offline package has validation and probe ownership gaps. Live acceptance is blocked by 35 unknown inputs, four owner decision groups, five unaccepted prerequisites and missing operational approval.

**Approach:** Harden offline preflight and CNI probe generation using repository facts. Make preflight the documented candidate entry point that validates before calling the source-pinned renderer. Preserve the renderer and historical receipts. Keep unresolved owner choices and live effects blocked.

**Approved scope:** Offline hardening only, per the user's 2026-11-02 instruction to apply the recommended path. Story 4.14 stays in-progress. Full live completion requires separate decisions, accepted dependencies and exact operational approval.

## Boundaries & Constraints

**Always:** Keep plans non-executable and approval/live acceptance false. Preserve six Story 4.15-pinned foundation files, historical evidence, gitlinks and unrelated work. Require real owner inputs. Use module-agnostic, standard-library offline checks.

**Never:** Call the cluster/network, run generated commands, mutate resources, issue credentials, select unevidenced policies, claim runtime proof or mark 4.14 done.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|---------------|----------------------------|----------------|
| Complete candidate | Explicit values and valid relationships | Guarded render/plan output; live apply blocked | No execution |
| Invalid candidate | Malformed quantity, inverted request/limit or PVC bound, quota too small for one declared minimum | Field-specific refusal before candidate qualification | Nonzero exit; no manifests |
| Missing candidate | Current 35 null inputs | Exact missing fields retained; no inferred values | Nonzero exit; no manifests |
| Probe candidate | Unique attempt, digest image, finite deadline | Fresh namespace and UID-bound cleanup proposal | Collision or unverified ownership refuses |
| Probe result | Missing control, duplicate output or reachable denied peer | Inconclusive/fail, never passing CNI evidence | Cleanup remains guarded |

</frozen-after-approval>

## Code Map

- `eng/staging-foundation/render.py:70,293` — pinned renderer; preserve bytes. Quantity checks are weak and target check compares supplied strings.
- `eng/staging-foundation/cni_probe.py:58,94,117,132` — fixed namespace/label cleanup; add attempt identity and UID guard.
- `eng/staging-foundation/test_staging_foundation.py` — existing offline behavioral tests.
- `eng/staging-foundation/{UNBLOCKING-REPORT.md,README.md,unblocking.assessed.json}` — gaps, false flags and handoff.
- `eng/staging-secrets/source-evidence.json` — six historical foundation pins.
- `_bmad-output/initiative-platform/archive-v6/epics.md:2272` and `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml:103` — live criteria and in-progress story key.

## Tasks & Acceptance

**Execution:**
- [x] `eng/staging-foundation/preflight.py` — add a stdlib-only guarded `render`/`plan` entry point: validate Kubernetes quantity syntax and nonnegative values; require default requests ≤ default limits and PVC min ≤ max; reject a positive pod/PVC quota whose resource quota cannot fit one declared default request/minimum claim. Call the pinned renderer in process only on success. Refuse before writing on invalid or missing inputs; preserve blocked plan semantics.
- [x] `eng/staging-foundation/cni_probe.py` — require an attempt ID and finite cleanup deadline, generate a per-attempt namespace, emit collision and UID checks, and refuse a cleanup proposal without matching observed namespace identity and UID.
- [x] `eng/staging-foundation/test_staging_foundation.py` — cover valid/invalid candidates, malformed/duplicate probe results, collision/UID mismatch and no-process behavior.
- [x] `eng/staging-foundation/README.md` and a new current handoff under `eng/staging-foundation/` — document the guarded candidate path and remaining blockers without changing historical pins.

**Acceptance Criteria:**
- Given the current unresolved inputs, when guarded render or plan runs, then it refuses without writing manifests or invoking cluster tools.
- Given a complete synthetic fixture, when quantities and relationships are invalid, then each unsafe field is reported and no qualification is emitted.
- Given a generated probe proposal, when namespace ownership or UID cannot be verified, then no delete action is qualified.
- Given passing offline tests, when the package is reviewed, then approval and live acceptance remain false and Story 4.14 remains in-progress.

## Implementation Notes

- Added a guarded candidate CLI that validates unresolved inputs and resource quantities before calling the unchanged historical renderer. Extreme exponents and values above Kubernetes' quantity magnitude bound refuse cleanly.
- Generated probe artifacts now use a per-attempt namespace. Creation requires an observed absence; cleanup proposals require a matching namespace UID, labels and deadline and carry a UID precondition. No generated action is executable.
- All six Story 4.15 foundation pins still match. The current resolved input cut refuses with 35 missing fields, exit 2, no stdout and no manifest directory. The 42 offline tests pass; sprint Story 4.14 remains in-progress.
- Review corrections removed creation and DELETE action templates, distinguished binary `Ei` from exponent notation, enforced mill CPU precision, and covered memory ordering and cleanup deadline mismatches. The final offline suite passes 44 tests; the 35-field refusal remains unchanged. Live proof gaps were recorded in deferred work.
- This scoped spec is done. The sprint story remains `in-progress` under the approved offline-only boundary; the workflow's normal `review` synchronization is intentionally not applied to the broader live story.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| BH-1 CPU sub-millicore | medium | patch | `quantity("0.5m", "cpu")` passes although Kubernetes rejects CPU precision finer than 1m; add a direct guard. |
| BH-2 plan manifest binding | medium | defer | The unchanged source-pinned `render.build_apply_plan` accepts any manifest directory; this known exact-byte/target binding gap predates this offline validation scope. |
| BH-3 apply collision race | medium | patch | New `creation_proposal` emits `kubectl apply`, which may update a namespace created after the check; withhold the action template. |
| BH-4 unrelated manifest path | medium | patch | New `creation_proposal` emits an argv for an unchecked file; withholding the action template removes that unsafe proposal. |
| BH-5 stale absence observation | low | patch | A supplied `exists:false` map has no target/time provenance; state explicitly that it is unverified and qualifies no action. |
| BH-6 cleanup namespace contents | medium | patch | New DELETE template could delete other resources in a matching namespace; withhold DELETE until a later live inventory and authorization. |
| BH-7 denied-peer false pass | high | defer | Existing probe treats any denied connection failure as isolation, including DNS/endpoint failure; runtime CNI proof needs a separate positive peer control. |
| BH-8 arbitrary log replay | medium | defer | Existing evaluator accepts caller-supplied text without client Pod UID/source proof; live evidence collection remains unimplemented. |
| BH-9 DNS label syntax | medium | defer | Existing probe validates only nonempty selector strings, so invalid Kubernetes labels can render; selector policy qualification requires the actual DNS path. |
| BH-10 deadline/write race | low | patch | New CLI validates deadline again after writing files; compute the sequence before writes. |
| EH-1 namespace collision | medium | patch | Same verified `kubectl apply` race as BH-3; keep this independent review row. |
| EH-2 unrelated manifest | medium | patch | Same verified unchecked manifest argv as BH-4; keep this independent review row. |
| EH-3 reused attempt/log | medium | defer | Caller can reuse an ID after deletion and replay an old log; source Pod UID binding belongs to the unimplemented live proof path. |
| EH-4 deadline/write race | low | patch | Same verified second-validation race as BH-10; keep this independent review row. |
| VG-1 memory ordering test | medium | patch | Removing memory request/limit comparison leaves relevant tests green; add a behavioral refusal case. |
| VG-2 deadline mismatch test | medium | patch | Removing namespace deadline comparison leaves relevant tests green; add a mismatched-annotation case. |
| VG-3 Ei quantity | medium | patch | `quantity("1Ei", "storage")` enters exponent parsing and refuses a valid binary suffix; disambiguate the branches. |

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/staging-foundation -v` — expected: offline suite passes without process/network calls.
- `python3 -B eng/staging-foundation/preflight.py render --inputs eng/staging-foundation/inputs.resolved.json --output /tmp/staging-foundation-refusal` — expected: refusal on unresolved fields, no manifest output.

### [spec-4-14-unblock-staging-foundation-approval.md](../../../archive-v6/spec-4-14-unblock-staging-foundation-approval.md)

- Original build status: done.
- Recorded baseline: 2a18cdd33fcb609a563011e9bfd4153f56445c63.

<frozen-after-approval reason="explicit user authorization for bounded offline preparation">

## Intent

Resolve foundation inputs only from cited repository evidence or explicit owner decisions, reassess dependencies and expose every remaining prerequisite in a concrete offline approval handoff. Where evidence cannot settle a choice, retain null and ask grouped questions. Render exact manifests and an ordered proposal only when actual inputs permit it; operational approval remains false.

## Boundaries & Constraints

Work in `/tmp/platform-story414-unblock-1RNMu2bO/platform`; its baseline is recorded above. The parent integrates a commit by fast-forwarding main without pushing, preserving unrelated edits, evidence, statuses and gitlinks. No cluster/network calls, API dry-runs, Helm execution, installation, credential issuance, key generation, unsealing, secret writes or recovery operations. Do not run native collectors. Keep Story 4.14 and consumer Story 3.6 in-progress, and consumer launch FAIL. Consumer facts never enter foundation definitions or acceptance gates.

All five dependencies remain unaccepted unless current authoritative evidence proves completion. Credit 4.2 exposure/registry/GC results, 4.27's offline certificate prerequisite and original-scope 4.26 qualification without advancing acceptance. 4.15 preparation is downstream, never a reverse foundation gate. The parent has asked three grouped owner questions; no answers exist yet. Unanswered operational choices are requested outputs, not implementation assumptions.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Existing cut | Two evidenced DNS fields; 35 nulls | Exact field inventory, grouped owner questions, no manifests | Renderer and plan exit 2, empty stdout, no output directory |
| Invalid evidence | Changed citation bytes or bad pointer | Offline verification refuses unsupported claims | Nonzero verification result; never rewrite history to pass |
| Scoped passes | 4.2 passes, 4.27 offline done, 4.26 qualified | Scoped credit with all five dependency acceptance flags false | Cannot become full acceptance or operational approval |

</frozen-after-approval>

## Code Map

- `eng/staging-foundation/{inputs.resolved.json,MISSING-INPUTS.md,INPUT-EVIDENCE.md,gates.assessed.json}`: current exact inputs, 35 individual questions, rejected substitutions and still-valid dependency citations.
- `eng/staging-foundation/{render.py,apply-plan.json,cni_probe.py}`: reuse refusal and stage order; do not execute generated argv. Known definition gaps include staging-only storage, complete RBAC, real DNS datapath and per-service TLS flows. Quantity syntax/order validation is limited, and empty storage parameters are currently refused.
- `eng/staging-secrets/{APPROVAL-PACKAGE.md,source-evidence.json,prepare.py}`: 4.15 pins six foundation files. Preserve every existing foundation file except README, and every secrets byte, so its valid historical citations remain usable. Put the new current assessment in additive artifacts and link from README.
- `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/live-apply-approval-2026-10-29/`: retain the original observations and receipts verbatim. New evidence goes in `offline-unblocking-2026-10-29/` beside it.

## Tasks & Acceptance

**Execution:**
- [x] `eng/staging-foundation/unblocking.assessed.json` — add a source-bound current assessment with exact 37-field inventory, phase-separated prerequisites, scoped dependency reassessment and false approval/live acceptance flags.
- [x] `eng/staging-foundation/UNBLOCKING-REPORT.md` — record all grouped owner decisions, references to individual questions, definition gaps, later verification and ordered requirements for separately authorized live apply; explain why 4.15 supplies no new choices.
- [x] `eng/staging-foundation/README.md` — link the additive current handoff without invalidating 4.15's pinned sources.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/offline-unblocking-2026-10-29/` — add a reproducible stdlib offline verifier and receipts/logs for source hashes/pointers, exact null set, approval/status/dependency boundaries, no-process/no-network behavior, all new module-agnostic artifacts, render/plan refusal and existing foundation/secrets suites.

**Acceptance Criteria:**
- Given the repository cut, when reassessed offline, then each field is resolved by valid provenance or remains null with an exact owner question; no example value is adopted.
- Given outstanding choices, when the package is generated, then all additional storage/RBAC/network prerequisites remain explicit and distinguish pre-render/pre-apply decisions from separately authorized live evidence.
- Given passing offline checks, when the handoff is read, then no claim implies operational or live acceptance, changed story status, consumer gate or execution authority.
- Given 4.15's supplied commit, when compared with main, then imported preparation and its later synthetic-test correction are preserved, as are its source pins and historical receipts.

## Implementation Notes

All four implementation tasks are complete for the available evidence cut. The three owner question groups were asked asynchronously and remain unanswered; no values were adopted. The offline verifier passed 8 handoff checks, 34 foundation tests and 48 secrets tests. Both actual-input entrypoints refuse with exit 2 and produce no manifests. All 69 protected file hashes and six downstream source pins match. The current handoff records staging-priority bypass paths, complete RBAC/escalation and observer separation, quantity validation and exact-target binding as unresolved definition requirements.

The owner has already authorized offline work and local integration. No extra spec approval is requested. Missing owner choices will remain pending in the package if no reply arrives; only their dependent rendering is withheld. The parent will record integration preservation separately and handle commit/fast-forward.


Final review corrections bind source/import validation before project code, exact protected and receipt inventories, saved false flags/outcomes, retained decision wording/history and all supported line citation formats. Receipt writes reject symlink escapes before touching any destination. The fourth pending owner group records the unresolved provider bootstrap/acceptance sequence; probe collision/ownership and finite cleanup remain blockers. All 11 actionable review findings were patched; no work was deferred. After recovery, parent re-read the patch and all 90 offline checks passed again. This scoped spec is done for the offline handoff only: all 35 inputs and all four owner groups remain unanswered, every live/dependency approval remains closed, and the parent Story 4.14 sprint status must remain in-progress under the explicit user instruction.

Administrative preservation and exact 4.15 Git comparisons are recorded in [integration preflight](../../../../implementation-artifacts/evidence/workspace/4-14-offline-unblocking-2026-10-29/integration-preflight.json), outside foundation definitions and acceptance evidence. The supplied/imported feature commits differ in a synthetic-test line; current non-test preparation bytes match the supplied commit. No tree equivalence is claimed.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Disposition and evidence |
|---|---|---|
| BH1: Modules load before protected source/import checks | medium | Patch: renderer imports precede hash validation in setUpClass. Validate protected bytes and import boundaries before loading any project module. |
| BH2: Saved receipt flags/outcomes are unchecked | medium | Patch: default verification only loops artifactSha256; validate saved blocked flags, baseline and complete successful offline check outcomes before trusting it. |
| BH3: Saved artifact map can omit required paths | medium | Patch: require the independently specified current artifact set, so removing entries cannot bypass checks. |
| BH4: Empty upstream decisions pass all() | medium | Patch: bind the retained decision contract, including the three upstream 4.28 decisions, before receipt regeneration. |
| BH5: Requirement prose can become a waiver during regeneration | medium | Patch: bind the current structured decision/prerequisite contract to its reviewed fingerprint, and describe the verifier as a current-cut consistency check. Default read-only hashes already catch unrehash­ed edits. |
| BH6: Group questions can omit additional prerequisites | medium | Patch: include owner groups and additional definition requests in the retained contract fingerprint and mutation coverage. Individual 35 field questions are already source-checked. |
| BH7: Legacy lines citations are not checked | low | Patch: validate legacy integer/range line locations as well as lineStart/lineEnd; dependency sources routinely use this format. |
| BH8: Protected manifest may silently omit files | medium | Patch: bind the exact reviewed 69-file preservation manifest digest before importing project code, rather than trusting a mutable nonempty list. |
| BH9: Provider TLS proof versus downstream provisioning order | medium | Patch: expose an unresolved owner decision for bootstrap milestones/acceptance sequence, with authority withheld and no selected waiver. The user was asked asynchronously; no answer or new authorization exists. Shared/environment stage order stays explicit, while complete bootstrap order remains blocked. |
| BH10: Probe namespace collision/ownership requirements missing | medium | Patch: require namespace collision refusal, fresh attempt ownership/UID evidence and finite cleanup deadline before later approval. The unchanged generator is not approved for execution. |
| EC1: Receipt regeneration can follow an escaping symlink | medium | Patch: reject symlinked destinations and verify each destination remains directly in the additive evidence directory before any transcript/receipt write. |
| Verification gap reviewer | No findings | Traced the entrypoint and ran all 90 checks in the scratch worktree. |

## Verification

- `python3 -B -m unittest discover -s eng/staging-foundation -v`: existing 34 tests pass.
- `python3 -B -m unittest discover -s eng/staging-secrets -v`: existing 48 tests pass without changing cited sources.
- New offline verifier: checks the matrix and citations, including deliberately stale hash/pointer and false acceptance mutations; never calls the cluster.
- Actual-input render/plan: expected exit 2 and no manifests until owners resolve missing fields. Complete synthetic fixtures prove only existing offline behavior and are never published as target manifests.

### [spec-4-14-live-apply-approval-package.md](../../../archive-v6/spec-4-14-live-apply-approval-package.md)

- Original build status: done.
- Recorded baseline: 965b00249b473d602a663f1f48be39424f996337.

<frozen-after-approval reason="human-owned intent — explicit preparation request">

## Intent

Prepare a reviewable Story 4.14 approval package from the offline foundation on main. Resolve every required field from cited repository facts, keep unsupported values null, and record an exact owner question for each missing field. Recheck 4.1, 4.2, 4.3, 4.27 and 4.28 acceptance against sprint status and evidence, distinguishing scoped evidence from full acceptance. Run the existing offline plan renderer, foundation tests and the bounded read-only native collector. Publish exact mutation commands only if their inputs are complete; otherwise retain the renderer refusal with target, effects, verification and forward-only recovery.

All implementation is local in a scratch worktree. Preserve unrelated Protection edits and all existing evidence, statuses and gitlinks; commit the package and fast-forward main without pushing. No cluster apply, API dry-run, Helm operation, CNI probe execution or other cluster write is authorized. The foundation stays module-agnostic. Story 4.14 stays in-progress. The consuming module's Story 3.6 remains in-progress and launch FAIL, independently of Platform acceptance. Story 4.15 is next and can only be prepared offline until 4.14 namespaces exist; implementing 4.15 is outside this package.

</frozen-after-approval>

## Implementation Notes

- Reuse `eng/staging-foundation/{inputs.example.json,render.py,apply-plan.json}` without inventing values or changing renderer behavior. Preserve `DEPENDENCY-DIRECTION.md` and original frozen story intent.
- New package artifacts live under `eng/staging-foundation/`; provenance is metadata keyed by dotted input path so ordinary input values remain directly consumable by the existing renderer. Observational/test receipts live under `_bmad-output/implementation-artifacts/evidence/epic-4/4-14/live-apply-approval-2026-10-29/`.
- Reuse the existing native observer without changing its query allowlist or credential handling. It performs bounded GET/auth introspection only and retains sanitized observations.
- No unresolved implementation choice: missing operational inputs are the requested output, not assumed answers. No irreversible operation is in scope. The scratch branch starts at the recorded baseline and will be checked against the preserved main working/index state before fast-forward.

- Completed the bounded approval preparation: 2 of 37 schema fields resolved from the live CoreDNS Service; 35 remain null with exact questions. Both final offline renderer invocations refused with exit 2 and no manifests. All 34 foundation tests passed after the review corrections.
- Read-only native observation revalidated target and certificate authentication, recorded absent target namespaces and unavailable Gateway APIs, and retained sanitized evidence without exporting credentials. Source bytes are bound; a separately dated post-collection local client measurement does not retrospectively attest the original client binary.
- The 4.2 scoped exposure/auth/GC results, original-scope 4.26 qualification and completed offline 4.27 certificate prerequisite are credited explicitly; all five complete dependency gates remain unaccepted.
- Main's unrelated Protection/security work evolved concurrently. Integration uses a fresh immediate before/after state snapshot and non-overlap check, preserving the latest state rather than restoring the initial snapshot. No status or gitlink is changed, no push is authorized.
- This spec is done only for the requested approval package. Explicit user instructions keep sprint Story 4.14 in-progress, so the workflow's normal review-status synchronization is not applied. Story 4.15 remains the next offline preparation; this package does not implement it.

## Review Triage Log

Independent context-free review returned all findings before triage. Each correction is documentation/provenance within this package; no live or renderer capability was added. Operational choices and inherited definition limitations remain explicit blockers for owner review, not silently completed work.

| Finding | Verdict | Disposition and evidence |
|---|---|---|
| R1: DNS timestamp used overall completion | low | Patched both `_provenance` records to the workload command's actual `observedAt`; retained `collectionCompletedAt` separately. Initial inputs preserved with their original hash. |
| R2: Investigation receipt incorrectly described as storing Platform source hashes | low | Patched INPUT-EVIDENCE.md to point to `_provenance` and gates.assessed.json; investigation.json holds separate external-context hashes. |
| R3: Offline 4.27 completion not credited in scoped evidence list | low | Patched the list using original receipt `scopedSpecStatus=done` and 336 tests; `acceptedForLiveApply=false` remains. |
| R4: Generated denials described without full coverage limits | medium | Main package now states missing arbitrary data workload/PVC and TLS ConfigMap writes and incomplete cross-layer coverage. Complete reviewed checks are required; no unknown principal or command is invented. |
| R5: Positive RBAC permission evidence omitted | medium | Added an exact additional owner question and required positive layer/effective-permission evidence before live approval. |
| R6: Staging-only StorageClass gap missing from primary handoff | medium | Main package and static preconditions now require reviewed enforcement/evidence for other class/default/static binding paths. Existing production-only quota is not claimed sufficient. |
| R7: Namespace/policy interval and partial recovery exposure | medium | Main package and preconditions require workload deployment authority withheld until both layers and complete isolation checks succeed, including partial recovery. |
| R8: New PriorityClass recovery name cannot be supplied to renderer | low | Recovery now explicitly requires a separately reviewed offline definition/renderer/reference update because the name is hardcoded. No immutable value update is proposed. |
| R9a: Observer source binding absent | false | native-collector.json already had `sources` with the unchanged observer SHA-256 before review completed. The claim was checked against the actual receipt. |
| R9b: Original client version absent | low | Original version remains honestly unrecorded. Added local post-collection version/binary metadata and timing limits outside the foundation; no new cluster call or backdated assertion. |
| R10: Future read-only commands did not reproduce TLS constraints | medium | Commands now pin server, verification and IP SAN; accompanying text requires intended CA/identity and no proxy/TLS override and distinguishes the sealed-context collector. |
| R11: Module-boundary test scope not specified | low | Main package identifies the four historical unit-test files and separate preparation validation of new artifacts, with a retained verification receipt. |

## Verification

- Final local plan/render attempts: expected exit 2, empty stdout, 35 missing fields, no manifest directory or API call. Earlier preparation attempts and their exact input/static-plan snapshots are retained.
- Foundation suite after corrections: 34 tests passed, zero failures or skips; see evidence `foundation-tests-reviewed.json` and stderr transcript.
- Package validation checks all required fields/questions, per-field source paths/pointers/hashes, dependency sources/statuses, package module independence, local links and native command allowlist. Evidence is retained under `../../../../implementation-artifacts/evidence/epic-4/4-14/live-apply-approval-2026-10-29/` beneath the implementation-artifacts directory.

### [spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md](../../../archive-v6/spec-4-14-build-staging-namespaces-storage-and-pod-and-network-isolation.md)

- Original build status: done.
- Recorded baseline: 251bc9465459b9c28ce1d1738bfbb0525fb07293.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Timesheets Story 3.6 needs `hexalith-staging` and `hexalith-staging-data`, but no isolation definitions exist (both namespaces NotFound) and the gating dependencies 4.1, 4.2, 4.3, 4.27 (in-progress) and 4.28 (backlog) have no accepted evidence.

**Approach:** Add offline, tested operations-repo definitions under `eng/staging-foundation/` — layered manifests, a Calico enforcement probe, and a blocked apply/verify/recovery package with exact commands. Nothing is applied to the cluster. Story 4.14 stays in-progress; Timesheets 3.6 stays in-progress and launch FAIL.

## Boundaries & Constraints

**Always:** Split objects by identity per AR-32: namespaces, StorageClass and PriorityClass in the shared-infrastructure layer; quotas, LimitRanges, NetworkPolicies, PVC rules and data-service TLS in the environment layer. Pod Security `restricted` (enforce) on both namespaces; default-deny ingress+egress; staging PriorityClass lower than the production one; ResourceQuota denies the production StorageClass. Unknown facts (provisioner, encryption attestation, custody holders, production StorageClass name, deploy-identity names) are required inputs the generator refuses to default. Dry-run/read-only only. Preserve historical evidence and gitlinks.

**Never:** Any live mutation, secret value, invented input, helm rollback, change to existing evidence or submodule pointers, edits to the uncommitted Protection work, or marking 4.14, 4.1–4.3, 4.27, 4.28 or Timesheets 3.6 done/passed.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Complete inputs | Valid `inputs.json` | Deterministic manifests for both layers | N/A |
| Missing/placeholder input | Absent provisioner, encryption attestation, custody or prod StorageClass | Render refused naming each field | Non-zero exit, no output |
| Wrong target | Context/UID differs from `jpiquot@local` / `b5860674-…` | Apply plan refuses | Non-zero exit |
| CNI probe | Probe pod reaches a denied peer | Probe fails the check | Report result, cleanup argv emitted |

</frozen-after-approval>

## Code Map

- `eng/timesheets-deployment/{prepare.py,plan.json,test_prepare.py}` -- style model (stdlib python, unittest); `plan.json`/`prepare.py` list 4-14 as backlog — keep that until acceptance.
- `eng/timesheets-deployment/environment-chart/templates/prerequisites.yaml` -- assumes `hexalith-staging`; its NetworkPolicy must stay compatible with default-deny.
- `eng/timesheets-deployment/platform-managed-operations.json` -- blocked proposal naming both namespaces; do not edit approval flags.
- `eng/cluster-management/{QUALIFICATION.md,STAGING-PREREQUISITES.md}` -- Calico CNI, dependency gates.
- `deploy/erasure-root/network-policy.yaml` -- default-deny pattern to reuse.

## Tasks & Acceptance

**Execution:**
- [x] `eng/staging-foundation/inputs.example.json` -- required-input schema with null placeholders -- no fabricated facts
- [x] `eng/staging-foundation/render.py` -- build shared-infra and environment-layer manifests from inputs -- refuses missing inputs
- [x] `eng/staging-foundation/cni_probe.py` -- Calico enforcement probe argv/manifests (allowed vs denied connection) -- AC "test proves the CNI enforces"
- [x] `eng/staging-foundation/apply-plan.json` + `README.md` -- BLOCKED package: target, exact dry-run/apply argv per identity, effects, read-only verification, qualified forward recovery, per-job identity `auth can-i` denial checks
- [x] `eng/staging-foundation/test_*.py` -- unit tests for I/O matrix and policy invariants
- [x] `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` and story file -- 4-14 `in-progress` with blocker note only

**Acceptance Criteria:**
- Given complete inputs, when rendered, then both namespaces carry PSA restricted, default-deny policies, quotas/limits, lower PriorityClass and production-StorageClass quota denial.
- Given the apply plan, when inspected, then `approvalGranted=false`, no executable dispatcher, and unmet dependencies listed.
- Given the repo, when tests run, then they pass and no cluster call is made.

## Implementation Notes

- 2026-10-29: offline package landed in `eng/staging-foundation/` (inputs schema, renderer, CNI probe, blocked apply plan, README, 22 unit tests). Nothing applied; no cluster call.
- Blocker: 4.1, 4.2, 4.3, 4.27 in-progress and 4.28 backlog lack accepted evidence; no owner approval; real inputs (provisioner, encryption attestation, custody holders, production StorageClass, identities, quotas) not supplied. 4.14 stays in-progress; Timesheets 3.6 stays in-progress, launch FAIL.

## Spec Change Log

## Review Triage Log

| Finding | Verdict | Route | Evidence |
|---|---|---|---|
| Missing/invalid inputs JSON gives traceback (edge, gap) | medium | patch | main catches only InputError; matrix promises refusal exit 2 |
| Validation gaps: dict holders, tlsPort range, non-string parameters, duplicates, single-pass reporting | medium | patch | confirmed in validate; invalid manifests would pass offline gate |
| Quota not scoped to staging PriorityClass | medium | patch | staging pod could use production class |
| Denial checks lack update/patch and cross-identity | medium | patch | AR-32 split never verified |
| Target guard compares CLI strings; no live UID read; dry-run ordering | medium | patch | plan carries no re-read argv |
| CNI probe: no readiness, no writable /tmp, loose regex, no control, unguarded cleanup | high | patch | false CNI-enforces pass possible |
| Tests: argv content, quota/LimitRange/PSA/ConfigMap values, validate branches, cni main, behavioural no-cluster-call | medium | patch | gap reviewer demonstrated mutations passing |
| PriorityClass immutability undocumented | low | patch | README direct correction |
| Data-TLS policies span all pods/ports, ignore per-service labels | medium | defer | needs per-service pod labels, a factual input not yet known |
| Data namespace default-deny blocks replication peers | medium | defer | needs data-service topology fact; unverified |
| Quota denies only production class; other unencrypted classes unblocked | medium | defer | needs admission policy (VAP/Kyverno) decision |
| Timesheets boundary compatibility only grepped | low | defer | needs a policy evaluator |
| Timesheets-boundary / default-deny workload egress (Gateway, Dapr, OpenBao) | medium | defer | owned by 4.15/4.16/4.18 |
| Impersonation --as form (serviceaccount) | low | false | identities are caller-provided strings; documented as inputs |
| Atomic writes / stale output dir | low | false | rejected: complexity exceeds everyday risk |
| Spec/sprint inconsistencies, tasks unchecked, 21 vs 22 tests, StorageClass-less static PV | low | false | process-only or workflow-managed; tests counted 22 by unittest |
| Deterministic ordering of jobs | low | false | caller-ordered input is deterministic for equal input |

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/staging-foundation -v` -- expected: all pass
- `python3 -B -m unittest discover -s eng/timesheets-deployment -v` -- expected: unchanged pass

## December 16 offline archive feasibility continuation

The current build slice is limited to the offline evidence in [Next offline action](../staging-sequence.md#next-offline-action) and the [verification plan](../solution-design-s414-alternative-audit-evidence.md#offline-verification-plan-and-hold-rules). Earlier sections record built work and existing operational prerequisites. Preserve the story's in-progress status, acceptance criteria, order, and all HOLD boundaries. Use repository evidence only.

- [x] Extend the existing audit model and tests in `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/audit/`. Preserve the legacy rehearsal and reuse its fixture inventory, object correlation and retention helpers. Exercise independent fixture Ed25519 keys with pinned verification roles, fresh signed source cutoff and matching independently signed durable custody acknowledgement, and a controlled clock. Bind each cutoff to its stream/partition, nonce, epoch, starting and ending positions/heads, event digest and count, run/target/policy scope, generation and timing. Require contiguous complete delivery even for signed zero-event intervals. Exercise the gap, delay, reversal, actor, exact immutable version, bytes and both retention-domain failures in the design. Keep all signing material under wrapper-owned scratch, using only generated fixture keys.
- [x] Extend the existing SQLite rehearsal and tests in `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/registry/`. Exercise the signed evidence through the controlled clock and the guarded decision at the local transaction boundary. Demonstrate an unchanged registry trace and ending configuration without qualified coverage, rollback, exact outcome recovery after lost acknowledgement with no reissued effect, and at most one protected disposition. Exercise changes before, during and after disposition, missing or insufficient guard and clock or signer expiry. Preserve the legacy rehearsal as a comparison. Keep every operational authorization field false.
- [x] Put the Administrator package in `_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/administrator-review-s414-offline-feasibility.md` and link it from the staging sequence. Record the fr-par evidence, gaps and affected authorities for all four requirements, the executed case results, the assumed trust boundaries, and a proposed qualification plan under separate signed scope with both proof phases and the exact 17 prohibited operations from `custody/provisioning/verification.draft.json`. Include the conditional conflict with no second version and the separate prerequisite and approval boundary for Stage 1. Ask the Administrator to decide whether to commission a replacement evaluation because the current proposal lacks an independently verifiable path on the evidence on file.

### Offline feasibility verification

Run the audit and registry unittest discovery suites with `run-with-temp` and `python3 -B` using their custody subdirectories. Record the commands, totals and results in the package. Verify the package carries all 17 exact access cases and leaves all flags false. This slice changes no live entry point, provisioning draft or operational approval.

The [Administrator review package](../administrator-review-s414-offline-feasibility.md) records the completed offline slice. The final rerun passed 30 audit, 37 registry, six provisioning-package, 193 staging foundation and 48 staging secrets tests. The 17 outstanding access checks match the original draft and the historical audit and registry input hashes still match.

### Offline feasibility review

| Quick review finding | Verdict | Resolution |
| --- | --- | --- |
| The exact read after reopening failed because the simulated object inventory was lost. | Medium · patched | The mock effect commits separately from the journal outcome. The recovery test closes the original connection and reads the same version after reopening. |
| A replacement clock could rewind a deadline refusal. | Medium · patched | The registry binds the original fixture clock and refuses further progress on a replacement. |
| The acknowledgement check missed a guard expiring during commit. | Medium · patched | Acknowledgement must meet the guard deadline. A commit crossing it stays held with one exact result available for incident review. |
| Substituting both audit-proof version fields bypassed the readback check. | Medium · patched | An independent reader signs the version metadata and the verifier checks the pinned immutable version. |
| A conflicting signed control interval was lost when verification refused. | Medium · patched | The registry retains the exact signed interval and refusal reason, and a later quiet submission stays held. |
| Malformed nested evidence raised runtime errors. | Medium · patched | The verifier checks the shape before joining transaction records and returns an evidence refusal for malformed rows. |
| The original audit suite breakdown miscounted legacy and signed tests. | Low · patched | The package records final discovery as 16 legacy and 14 signed audit tests. |

### Commissioned independent archive authority offline package — 2026-12-18

On 2026-12-18, the Administrator commissioned the bounded offline independent archive authority design under Platform's sole-operator model, retaining all operational holds (`authorizationGranted: false`, `provisioningAuthorized: false`, `liveQualificationAuthorized: false`, `credentialIssuanceAuthorized: false`, `stage1Released: false`, `applicationDeploymentAuthority: withheld`).

- Added `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/custody/authority/` (`principal-and-coverage-map.draft.json`, `verifier-review-checklist.draft.json`, `check_authority_package.py`, `test_authority_package.py`, `README.md`) encoding the 18 disjoint proposed technical principals, 6 effect-path coverage rows (`EP-01`–`EP-06`), v1 signer namespace parity, dual 30-day `COMPLIANCE` retention domains, 900 s timing ceiling, all 17 carried-forward prohibited access checks plus repeat-conflict/fence/emergency/bootstrap controls, and 8 verifier review areas (`VR-01`–`VR-08`).
- Published the [verifier review package](../verifier-review-s414-independent-archive-authority.md) and recorded the Administrator commission in [staging-sequence.md](../staging-sequence.md#administrator-decision), [design-s414-independent-archive-authority.md](../design-s414-independent-archive-authority.md), and the [Epic 4 ticket](../epic-publish-retained-releases-and-run-the-isolated-staging-environment.md).
- Preserved every pinned historical file in `custody/provisioning/`, `custody/audit/`, `custody/registry/`, and `eng/staging-foundation/`. Story 4.14 remains `in-progress` with provisioning, live qualification, credential issuance, Stage 1, and Timesheets deployment on HOLD.
