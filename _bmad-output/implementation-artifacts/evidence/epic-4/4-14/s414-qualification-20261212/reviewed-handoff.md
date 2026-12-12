# Story 4.14 post-4.28 Administrator handoff

**December 12 replacement requests prepared. Stage 1 remains held.**
All five story predecessors have been accepted. The four replacement requests
are ready in external custody. The Administrator decision is awaiting fresh
preflight, confirmed custody and signature. Stage 1 is still the first
foundation apply packet and covers only four `access-bootstrap` RBAC objects.
This handoff is unsigned.

## What changed

| Predecessor | Accepted scope and source |
| --- | --- |
| 4.1 Kubernetes upgrade | [Signed Hop 2 closeout](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md), including both hops and post-upgrade checks. Retained workload baseline: Kubernetes `v1.36.7`, OpenEBS LocalPV `4.6.0`, Calico `v3.32.4`, CoreDNS `v1.14.2`. |
| 4.2 Admin exposure and registry | [Group 3 closeout](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-close-public-admin-exposure-and-anonymous-registry-reads-plan.md#group-3-closeout--2026-12-01), with its recorded waiver and deferred coverage. |
| 4.3 Forgejo runner relocation | [Final sanitized closeout](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-3/20261202t1735z-relocation/summary.md) records verification of the signed owner-custody bundle, replacement with the same-host rootless runner and removal of the in-cluster runner. |
| 4.27 KubeSphere retirement | [Signed retirement result](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-27/s427-accept-20261130t1623z/result.json). Historical recovery windows are not renewed. |
| 4.28 Private Rancher and native administration | [Signed Administrator closeout](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-closeout-20261208/decision.json) accepts all 4.28 criteria. It explicitly withholds live operations, restored-manager reconnection, 4.14 and G1. |

[Successor inputs](inputs.post-428.candidate.json) carry forward the
[December 2 sole-operator decisions](../../_bmad-output/implementation-artifacts/evidence/timesheets-6-8/staging-foundation-sole-operator-decisions-20261202/owner-decisions/owner-decisions-summary.md)
and replace the five predecessor pointers with accepted, SHA-256-bound
references. The offline tool reports five accepted claims with valid source
bytes. It deliberately cannot authenticate live authority or qualify namespace
creation. The dated October/November reports and December evidence bundles
remain historical. The December 1 four-object scope approval was for
preparation, not permission to install those objects.

The candidate now uses `hexalith-admin-jpiquot-20261206` for the
Administrator and same-operator storage ownership entry. The signed closeout
names this CN, and the [P7A native certificate receipt](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p7a-native-cert-20261206/result.json)
records its public fingerprint, absence of an X.509 organization group, and
direct native access independent of Rancher. Both receipts are hash-bound in
the candidate. This reconciles the name only. It does not qualify the current
five-principal setup, the storage custody arrangement, or Story 4.14 authority.

The [read-only storage receipt](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/node1-read-only-storage-20261208t153146z/observation.json)
confirms the staging XFS mount at `/var/lib/hexalith-staging-localpv`, backed
by the LUKS2 image on the OS partition `/dev/nvme0n1p2`. Production
`/var/openebs/local` is mounted from `/dev/nvme1n1p1`. Staging had 117.6 GiB
available with project quota accounting and enforcement both on. The
candidate now carries the observed staging backing device and receipt hash.
No unlock, remount or reboot was performed. Persistence, fail-closed behavior
if the mount is absent, off-host recovery and reserved capacity remain open.

The [boot and role inventory](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/node1-read-only-boot-guard-20261208t155251z/observation.json)
found the active mount in systemd's kernel mount table, with no unit fragment,
matching `fstab` entry or configured staging cryptsetup unit. No explicit
staging mount dependency appeared on kubelet. This does not rule out an
operator-run recovery procedure or nonstandard guard. The documented
certificate directory was absent on both the operator workspace and
`node1` during that inventory. The later issuer readbacks supersede that
inventory for certificate issuance and custody.

The [isolated storage rehearsal](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/isolated-storage-fence-20261208/summary.md)
demonstrated an immutable empty fallback directory. In the disposable
Kubernetes `v1.36.7` / OpenEBS LocalPV `4.6.0` lab, staging remained
unbound with the encrypted mount locked while a separate control claim
bound. The original quota grace values of `"0"` were rejected after unlock.
A fresh lab using `"0%"` passed both phases, including staging write/read on
XFS and the separate control claim. The candidate now requires `"0%"` for
both soft and hard grace. Offline rendering verifies that the StorageClass
and its admission guard use the same corrected annotation. There was no
change to `node1` and no live qualification was granted.

## Exact inputs still missing

The successor assessment reports **9 unresolved fields and one expired target
attempt**. Keep the approved choices below as proposals or dated observations
until the relevant evidence is available. Every evidence input is a sanitized
repository-relative regular file and its SHA-256 (`{path, sha256}`), without
secrets, private keys or kubeconfig material. File/hash validation is not
authentication. Bind the real evidence, outcomes, target and versions in the
Administrator record.

| Missing fields | What would resolve them |
| --- | --- |
| `storage.encryptionEvidence` | Qualify persistent mount identity and fail-closed behavior if the mount is absent. The read-only receipt already proves the current LUKS2 mapper, XFS `prjquota` accounting/enforcement and distinct production backing. It does not show how the correct encrypted filesystem is restored after reboot or how LocalPV is fenced until then. Scope any proof that requires interruption or host changes separately. |
| `storage.compatibilityEvidence` | The candidate's zero-grace spelling is corrected and its annotation is verified offline. Confirm the actual OpenEBS LocalPV and binder identities and compatibility with the current Kubernetes/CEL stack. Demonstrate the proposed class's annotation-based BasePath and quota, `WaitForFirstConsumer` + `Retain`, genuine controller-only provision/bind and PVC/PV linkage. The upgrade storage tests used the existing classes, not the staging class. Repeat the applicable checks against actual staging during foundation verification. |
| `storage.custodyEvidence` | Qualify the proposed dedicated off-host recovery principal and its separate authentication. Bind the device, off-host store, protected key/policy ID, retention and audit settings, exact backup version, expected integrity baseline and fenced restore result. Show that routine Administrator, node and deploy credentials cannot recover or alter the material, key, policy, retention or audit trail. Use a pre-apply rehearsal with the original node and ordinary Administrator credential unavailable, then retain a separate authenticated recovery receipt for the actual staging volume after apply. Rancher and Story 4.0 recovery receipts do not substitute. |
| `priority.productionEvidence` | Attest the distinct `hexalith-production` reservation at `1000` and qualify priority admission/defaulting for staging `-1000` with preemption `Never`, including controller-created Pods and omission, default and system-priority denials. Do not substitute a Kubernetes system class. |
| `identities.qualificationEvidence` | Record the five exact role principal names, each public credential fingerprint, effective groups, inherited grants and allowed/denied access. Reconfirm the reconciled native Administrator against the intended cluster and current credential. Do not reuse the historical `jpiquot` inventory credential or Rancher proxy authority. Resolve the issued credentials' disposition and qualify effective Calico access for the separate shared, environment, future application and observer identities. The future application role remains unbound. See the [credential decision](#next-administrator-decision). |
| `network.qualificationEvidence` | Qualify Calico on the matching datapath for restricted staging workloads. The five-phase check needs healthy unchanged peers, positive controls before, between and after independent ingress and egress denials, exact policy and Pod identities, separately approved policy writers and active measurement, and read-only observer readback. Obtain pre-apply rehearsal evidence without claiming actual staging proof. Confirm cluster image pull/mirror, clock, non-root scratch and deadlines during runtime verification. The pinned BusyBox image already passed the local command check. |
| `network.dns.peers`, `network.dns.qualificationEvidence` | Confirm the actual resolver address and packet path from restricted Pods. `169.254.25.10` is a dated observation. Determine whether NodeLocal/host networking or translation is involved, select an exact namespace+Pod selector or per-resolver `/32` or `/128` peer as applicable, and qualify TCP and UDP 53 through default deny. Neither a historic CoreDNS selector nor a guessed host CIDR proves the actual path. |
| `capacity.compositionEvidence` | Provide post-runner-relocation, post-Rancher placement/allocatable measurements and a reservation calculation after production and system allocations and eviction headroom. Qualify the selected `16` CPU, `32Gi` memory, `64Gi` ephemeral and `110Gi` usable storage. The pre-relocation inventory and advertised node allocatable do not establish reserved staging headroom. |
| `target` replacement | Collect a new TLS-verified read-only receipt as the final preflight. Cross-check the historical workload API `https://192.168.1.30:6443` and `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, but obtain the actual context, SAN/CA hash, public inventory credential fingerprint, absolute kubectl path/hash/version, collision and ownership observations, new attempt ID and UTC observation/expiry. Observe within 15 minutes of render/plan and use an expiry no more than one hour after observation. This supersedes the December 2 attempt that expired at `08:09:52Z`. The inventory credential is distinct from the approved stage-specific identity binding. |

Carry forward the owner-approved RBAC inventory, the two Redis native-TLS flow
contracts and the five flow dispositions. Recheck the assumptions against the
intended foundation and provider scope. A new provider/CRD, public endpoint or
external backup/monitoring flow requires exact reviewed inputs, not an implicit
rule. If collecting facts needs host changes, credential setup, a fenced
rehearsal or active probes, enumerate and authorize that work separately. The
Stage 1 signature must not be used retrospectively for its prerequisites.

The four candidate non-Administrator usernames are listed in the
[credential decision](#next-administrator-decision).
The observed LocalPV and binder names are
`system:serviceaccount:kube-system:localpv-provisioner` and
`system:serviceaccount:kube-system:persistent-volume-binder`. Confirm them on
the current stack. The proposed recovery principal is
`scaleway:iam:app/hexalith-staging-recovery`. Its approval and effective
denials cannot be inferred from its name or from the Rancher backup store.

## What the Administrator signs

After the outstanding evidence is supplied, use the same complete input file for
`assess`, `render` and `plan`. The current renderer validates the entire
candidate before writing any file. **There is no partial Stage 1 render path.**
The generated plan remains non-executable even when all offline checks pass.
Use it to assemble a new exact, signed Story 4.14 decision, with these bindings.

1. **Decision and target.** Record the decision/attempt IDs, stage ID
   `access-bootstrap`, UTC start/expiry, signer and pinned public trust, native
   target and client-tool hashes, approved Administrator actor fingerprint/groups,
   both binding subjects and the independent observer principal. Bind the fresh
   read-only target and collision evidence, the current scoped recovery point and
   its verified readback/recovery basis, and the five predecessor evidence
   digests. An old upgrade or retirement window is not a current recovery point.
2. **Exact bytes and operations.** Bind the source revision, exact input
   SHA-256/size, `planSha256`, generated manifest hashes/sizes and applicable
   evidence and procedure hashes. Authorize only the exact stage argv/effects:
   strict API-server dry-run and exact-byte apply of `00-access-cluster.yaml`
   under the approved native Administrator credential, after matching the
   immediate preflight. It contains only the ClusterRole and ClusterRoleBinding
   for each of `staging-shared-deploy` and `staging-verification-observer`. Pin
   the rules, `roleRef` and both subjects. No credential issuance, namespaces,
   classes, admission policies, namespaced grants, Gateway API, workload, Secret,
   PVC/PV or provider resources are included. Gateway API is a separate
   operation before Traefik Gateway enablement, following the December 2 decision.
3. **Independent checks and stop conditions.** Pin the verifier source, runtime,
   trigger, signer and evidence retention outside the apply job. Recheck target,
   actor/tool, freshness, non-collision and recovery binding immediately before
   dry-run/apply and target/actor immediately after. Capture object UIDs,
   resourceVersions, rules, subjects and field ownership. Verify intended grants
   and absence of inherited authority, Secret reads, workload writes,
   impersonation and any application binding. Fence the shared credential until
   Stage 2 admission is separately authorized and qualified. Cluster-scoped
   Kubernetes `create` cannot be narrowed by RBAC object name. Stop on any
   mismatch, partial failure or expiry rather than progressing to Stage 2.
4. **Forward recovery and signature.** State exactly what may be done after a fresh
   dry-run to converge with reviewed bytes. If immediate revocation should be in
   scope, authorize only withdrawal of the affected Stage 1 ClusterRoleBinding
   with verified UID and resourceVersion preconditions, then verify permission
   loss. Otherwise keep recovery changes held for a new decision. No namespace,
   PVC or PV deletion, credential or data rewind, or Helm rollback. Have the
   Administrator sign the exact decision bytes and verify the detached signature
   against pinned trust before any authorized server operation. Do not reuse the
   4.28 decision or its signature. Keep the decision, signature, input/plan and
   sanitized evidence on record.

Only after that window and independent readback pass should the next stages be
released in order. Apply admission, then the shared namespaces/classes, then
namespaced grants, then environment controls, each under its named identity and
reviewed scope. The limited foundation milestone must prove admission,
permissions, quotas, priority, storage, encryption/custody and DNS/CNI before
any separately approved provider bootstrap. That packet needs exact provider
bytes/digests, accounts, TLS/secret custody and finite recovery bounds. Final
acceptance needs actual native TLS identity and handshake, plaintext and
unauthorized/cross-environment denials with positive controls, and authenticated
observer and restore receipts. Application deploy authority remains withheld
throughout and takes its own decision. Full 4.15/4.16 acceptance, restored Rancher
reconnection and G1 are not gates for this limited milestone.

## Next operator handoff

1. **Review and sign the replacement issuance decision.** Confirm original
   credential disposition, collect the fresh preflight and set the UTC window
   before signing. See the [replacement decision draft][replacement].
2. **Qualify reboot and off-host recovery behavior.** The encrypted volume
   already exists and is mounted. Do not run the [host script](provision-node1-ssd.sh)
   to create or open it now. Identify any existing reopen procedure. Use
   the isolated rehearsal to scope a staging-only host guard and verified
   reopen, with no change to the production class or its backing disk.
   The lab did not qualify real boot-time unlock, the host's mount ordering
   or the off-host recovery arrangement. Scope host changes, reboot testing
   and the off-host recovery rehearsal separately.
3. **Recalculate staging capacity on the current stack.** The closeout
   records 25.1 allocatable CPU after the Rancher reservation. Even removing
   the old runner's 0.61 CPU request from the December 2 baseline of 13.9
   leaves only 11.81 CPU before any further headroom, if other demand is
   unchanged. That is a reason to measure, not a current shortfall finding.
   Keep the selected 16 CPU and `capacity.compositionEvidence` unchanged
   until current placement and reservations are measured.

Collect the short-lived Kubernetes target receipt last, after the remaining
qualifications and rehearsals. Render offline and bring back the exact,
still-unsigned Stage 1 decision for review. Until then there are no Stage 1
manifest bytes or plan digest to sign.

## Next Administrator decision

### Evidence at the hold

- **December 8, 20:26 UTC.** The one-attempt [signed issuance decision][decision]
  covered the four exact native client CSRs. The [issuance receipt][issuance]
  records four approved CSRs, certificate fingerprints and authenticated native
  usernames, each with `system:authenticated`. The run stopped before saving
  any certificate to authorized external custody. The
  [issuance readback][issuance-readback] confirmed all four issued results and
  the inherited `calico-tiered-policy-passthrough` binding. The signing
  window expired at 21:07:26 UTC on December 8. The
  [handoff bytes bound to that decision][historical-handoff] are archived with
  the signed record.
- **December 9, 05:36–05:42 UTC.** The [dependency readback][dependency]
  identified the operator-managed binding for `system:authenticated`, which
  grants policy read and write verbs on namespaced and global policies through
  the aggregated Calico API. Effective access for the staging identities
  remains unresolved. The [partial access review][partial-review] recorded
  Administrator controls on the aggregated and direct CRD paths, including
  an empty global-policy inventory. It reached no staging-identity tests and
  sent no policy mutation requests. The [latest readback][latest] found all
  four exact CSR names returned `404 NotFound` and all four authorized
  certificate files were absent. This establishes unavailability at that
  readback. The cause of CSR disappearance, certificate revocation status
  and effective staging access remain open.
- **December 12, 10:46 UTC.** The [read-only review][review] matched the native
  target and Administrator, and all four external key files matched the public
  digests bound to the original requests. The four named CSRs still returned
  `NotFound` and the four certificate files were still absent. The key check
  establishes current local possession. Continuous custody, other copies and
  historical use remain unverified. Administrator controls passed on both
  Calico paths. For the four recorded usernames and groups, all 128
  authorization reviews returned denials without evaluation errors. These
  checks covered the aggregated API's `calico-system` tier permissions and
  the direct CRD permissions for the reviewed namespaced and global resources.
  Both global-policy lists were empty. Authenticated staging readbacks remain
  pending.
- **December 12, replacement preparation.** Four new P-256 keys and exact
  client CSRs were prepared in the restricted external custody directory, and
  each request signature, subject and public key was verified locally. The
  candidate points to the four new usernames. The earlier keys remain in
  restricted external custody pending the named custodian's disposition.
  Their certificate fingerprints and observed custody state are recorded in
  the [replacement decision draft][replacement].

| Previous username | Candidate username | Reviewed role boundary |
| --- | --- | --- |
| `hexalith-staging-shared` | `hexalith-staging-shared-20261212` | Shared-infrastructure grant only through Stage 1. Keep fenced until separately authorized admission verification. |
| `hexalith-staging-env` | `hexalith-staging-env-20261212` | Environment-layer binding after shared foundation creation. |
| `hexalith-staging-app` | `hexalith-staging-app-20261212` | Unbound throughout Story 4.14. |
| `hexalith-staging-observer` | `hexalith-staging-observer-20261212` | Separate read-only verification. Stage 1 covers only its reviewed cluster grant. Namespaced grants are a later stage. |

### Scope for the replacement decision

The [replacement decision draft][replacement] binds the request bytes by
SHA-256 and proposes four-hour client certificates for a single
qualification session. The proposed execution window is 45 minutes. The
Administrator must confirm original credential disposition, name the
custodian, bind the fresh native preflight and set actual UTC timestamps
before signing. The draft's authorization flag is false.

Use the signed scope to verify each actual native identity and its permitted
and denied access on both Calico paths. Keep the application identity unbound.
Stop on missing controls or unexpected access. Authenticated evidence is
required before populating `identities.qualificationEvidence`. Any shared
Calico change requires its own approved scope and preservation proof.

Stage 1 stays held while that field or any other candidate gate is open. Its
later decision still requires the complete render and fresh target, recovery
and observer evidence specified above. The limited provider milestone and
subsequent staging work wait on their own gates.

[decision]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/authorization.json
[issuance]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/issuance-receipt.jsonl
[historical-handoff]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/reviewed-handoff.md
[issuance-readback]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-readback-20261208t203133z/observation.json
[dependency]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-dependency-20261209t053640z/observation.json
[partial-review]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-access-20261209t054134z/observation.json
[latest]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-access-20261209t054200z/observation.json
[review]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-administrator-read-only-review-20261212t104628z/observation.json
[replacement]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/authorization.draft.json
