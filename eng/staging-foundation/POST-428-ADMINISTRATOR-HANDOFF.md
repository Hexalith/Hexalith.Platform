# Story 4.14 post-4.28 Administrator handoff — 2026-12-08

**Five predecessors accepted. Live foundation held.** This is an unsigned
preparation handoff, not an execution or acceptance decision. The first
operational packet is for the four `access-bootstrap` RBAC objects only. No
cluster or host contact, server dry-run, credential issuance, probe, signing,
or mutation was performed for this refresh.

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

## Exact inputs still missing

The successor assessment reports **10 unresolved fields and one expired target
attempt**. Keep the approved choices below as proposals or dated observations
until the relevant evidence is available. Every evidence input is a sanitized
repository-relative regular file and its SHA-256 (`{path, sha256}`), without
secrets, private keys or kubeconfig material. File/hash validation is not
authentication. Bind the real evidence, outcomes, target and versions in the
Administrator record.

| Missing fields | What would resolve them |
| --- | --- |
| `storage.backingDevice`, `storage.encryptionEvidence` | Identify the real, separately backed staging device and mounted filesystem at the selected `/var/lib/hexalith-staging-localpv`. Prove LUKS2, XFS `prjquota`, persistent mount identity, and separation from the production class `openebs-hostpath-retain` and its recorded `/var/openebs/local` backing on `/dev/nvme1n1p1`. The chosen target is 120 GiB. If it does not exist, the host work needs its own exact device/mount, risk and approval scope. The old disk inventory is not permission to format a device. |
| `storage.compatibilityEvidence` | Confirm the actual OpenEBS LocalPV and binder identities and compatibility with the current Kubernetes/CEL stack. Demonstrate the proposed class's annotation-based BasePath and quota, `WaitForFirstConsumer` + `Retain`, genuine controller-only provision/bind and PVC/PV linkage in a matching rehearsal. The upgrade storage tests used the existing classes, not the staging class. Repeat the applicable checks against actual staging during foundation verification. |
| `storage.custodyEvidence` | Qualify the proposed dedicated off-host recovery principal and its separate authentication. Bind the device, off-host store, protected key/policy ID, retention and audit settings, exact backup version, expected integrity baseline and fenced restore result. Show that routine Administrator, node and deploy credentials cannot recover or alter the material, key, policy, retention or audit trail. Use a pre-apply rehearsal with the original node and ordinary Administrator credential unavailable, then retain a separate authenticated recovery receipt for the actual staging volume after apply. Rancher and Story 4.0 recovery receipts do not substitute. |
| `priority.productionEvidence` | Attest the distinct `hexalith-production` reservation at `1000` and qualify priority admission/defaulting for staging `-1000` with preemption `Never`, including controller-created Pods and omission, default and system-priority denials. Do not substitute a Kubernetes system class. |
| `identities.qualificationEvidence` | Record the five exact role principal names, each public credential fingerprint, effective groups, inherited grants and allowed/denied access. The old candidate's `hexalith-admin-2026` was a proposal. The signed 4.28 closeout names the actual native certificate CN `hexalith-admin-jpiquot-20261206`. Confirm the correct native Administrator principal and update `identities.administrator` and the storage ownership entry as appropriate. Do not reuse the historical `jpiquot` inventory credential or Rancher proxy authority. Qualify the proposed separate shared, environment, future application and observer identities. The future application role remains unbound. |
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

The four proposed non-Administrator usernames are `hexalith-staging-shared`,
`hexalith-staging-env`, `hexalith-staging-app` and `hexalith-staging-observer`.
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

Name or confirm the five principals and the actual staging backing device or
the exact bounded host-preparation proposal for it. Identify which post-upgrade
qualification and recovery receipts already exist. Prepare any needed separate
fact-collection scopes first. Collect the short-lived target receipt last, then
render offline and bring back the exact, still-unsigned Stage 1 decision for
review. Until then there are no Stage 1 manifest bytes or plan digest to sign.
