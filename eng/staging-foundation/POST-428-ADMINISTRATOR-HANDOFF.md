# Story 4.14 post-4.28 Administrator handoff

**December 13 checkpoint. Operational certificates were issued and verified. Stage 1 is held and Story 4.14 is `in-progress`.**
All five story predecessors have been accepted. The four short-lived replacement
native client certificates were issued under signed Administrator decision
`s414-qualification-20261212`, verified and stored in external custody, and
used for read-only authenticated Calico and core qualification under signed
Administrator decision `s414-qualification-readback-20261212`.
`identities.qualificationEvidence`, `network.dns.peers` (`169.254.25.10/32`),
`capacity.compositionEvidence` (right-sized to `8` CPU limits and `25` pods
with `+3.810` CPU / `+14` pod headroom on `node1`), and all four pre-apply
disposable Kubernetes `v1.36.7` lab receipts (`storage.compatibilityEvidence`,
`priority.productionEvidence`, `network.dns.qualificationEvidence`, and
`network.qualificationEvidence`) are bound in the successor candidate, with
two real Kubernetes `v1.36.7` defects fixed along the way (`staging-owned-objects`
`globalDefault` `omitempty` CEL guard in `candidate.py`, and omitted `apiVersion`
on Kubernetes `Endpoints`/`EndpointSlice` Pod `targetRef` in `candidate_probe.py`).
On December 13, under signed Administrator decisions `s414-node1-mount-guard-20261213`
and `s414-scaleway-custody-rehearsal-20261213`, both remaining evidence fields
were live-qualified and bound in [successor inputs](inputs.post-428.candidate.json):
- **`storage.encryptionEvidence`** ([receipt](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/storage-encryption-qualification.json)):
  installed `/usr/local/sbin/hexalith-staging-mount-guard` and enabled staging-only
  `hexalith-staging-mount-fence.service` (`Before=kubelet.service`) on `node1`
  with zero downtime, then verified live unmount/close → `boot-fence` empty +
  `chattr +i` → `EPERM` write denial → interactive UUID-pinned LUKS2
  (`41335311-f6f7-40a8-b904-4897a4b51142`) + XFS `prjquota`
  (`6b6997d2-fd66-46d5-a82d-8d7a6761cfdf`) reopen (`Accounting/Enforcement ON`,
  `nosuid,nodev`) with `/var/openebs/local` untouched and zero edits to `fstab`,
  `crypttab`, or `kubelet.service`.
- **`storage.custodyEvidence`** ([receipt](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/storage-custody-qualification.json)):
  provisioned `scaleway:iam:app/hexalith-staging-recovery` (`9c560151-4bf0-470c-b4f9-434cb3aa74b8`)
  with least-privilege IAM policy in `hexalith-recovery`, protected KMS key
  `hexalith-staging-recovery-kek` (`protected=true`), additive bucket policy on
  `hexalith-recovery-points` preserving Story 4.0 verbatim while explicitly
  denying all 7 non-recovery IAM apps plus `user_id:97a06b64-82d5-47bc-8642-06f84b86db99`
  on `staging-storage/*`, restricted external custody (`~/.config/hexalith-staging-recovery/`,
  `0700`/`0600`), 30-day `COMPLIANCE` Object Lock rehearsal + exact `VersionId`
  readback + fenced local restore (`188.09 ms`, `integrityBaselineMatched=true`,
  zero `node1`/Kubernetes contact), `24/24` live HTTP `403` negative denials,
  `7/7` non-recovery IAM rule audits, and `7` live Scaleway Audit Trail events.

## Stage 1 and operational certificate drafts

The December 13 r2 [target observation][stage-target] matched the API server,
serving certificate and IP SAN, CA, native Administrator identity, and
`kube-system` UID before and after the inventory. All 16 staging collision
checks and 14 Gateway API CRD lookups returned `NotFound`. Both storage
controller UIDs, three Calico pins and three built-in inherited ClusterRole
rule sets matched. The five predecessor sources matched their retained hashes.
The 15-minute observation was recorded at `2026-12-13T15:52:29Z` and expires at
`2026-12-13T16:07:29Z`. The collection made zero cluster mutations and queried
zero Secrets. The initial [target receipt][stage-target-r1] and unsigned
[Stage 1][stage-draft-r1] and [issuance][op-draft-r1] drafts are historical.

| Artifact | SHA-256 |
| --- | --- |
| [Target observation][stage-target] | `b867e14d040e52adc87edfbdb20cd5180cd9b4ace5095a69c6167fb6b857cf70` |
| [Separate render inputs][stage-inputs] | `a5331d13e9b4b1cdd11e28317c47ac5e0fef11b07036aa22e98861ea03d8a09f` |
| [Plan file][stage-plan] | `8f82dda1d7f9ea1444594793a8aaf5bef2eba4a0f483bc25f804b8201a2b2fcb` |
| [Stage 1 unsigned draft][stage-draft] | `688bdadcd5af44daad4d98a0089bb5a22ec3500e9f1ab098ceb075567fbe9776` |
| [Operational certificates unsigned draft][op-draft] | `e77838eb13b43e9830080ca72c1856fca511e7d407c391b2b6b2d68eee180d3e` |

The [assessment][stage-assessment] reports `offlineComplete: true` and
`applicationDeploymentAuthority: withheld`. The [plan][stage-plan] records
`planSha256` `5a5e58bd548058a6ada9497d56e7d2fe86b1e0317293d99853a1c5cc0fb2fdc3`
and the final [custody design](CONTINUATION-PACKAGE.md) SHA-256
`a477e8bec762f832cd672ad7eba7f772ea71df6e7f00c92d231a00b4869c549f`.
`approvalGranted`, `liveAcceptance`, and `executable` remain false. The
preserved [successor inputs](inputs.post-428.candidate.json) still refuse
assessment on the expired attempt with exit 2. Both drafts bind the Git base
revision from the observation. Artifact digests identify the exact reviewed
working-tree bytes, including files outside `HEAD`. No commit is required to
prepare or review a draft.

| Rendered manifest | SHA-256 |
| --- | --- |
| [`00-access-cluster.yaml`][stage-scope] | `df9c9d565820e2fd91ce5d3107697b1bf5a7031ac3ae0ff95b80f7939ad92fac` |
| `10-admission.yaml` | `e648c1516f44aa9b09120c35883c5c4755e74c8e8755c9365eed5e700e742b10` |
| `20-shared-infrastructure.yaml` | `84f2a488bc8b2e548bac14c8e83a57bb2bf26763257a05fd4656001e8a452395` |
| `25-access-namespaced.yaml` | `4e458cc9de78d8d8fff29177fc82489bbdbacb5e6f3e0a56bae4ba5f3574cd00` |
| `30-environment-layer.yaml` | `4211e8f1e93b8218d7afa1d418a4899387e71250b243fa6fde7be1b5b84b0d6c` |

| Operational CSR | CSR PEM SHA-256 | Create JSON SHA-256 |
| --- | --- | --- |
| `s414-op-shared-20261213` | `1952973b2f9ccfb78ea9b9eed8e2fb477f6775db4810074983c9ce0c65992692` | `6d20b10020de84868db60f4ab799538baca7d8b96fa1e047e5b3124d8ffaaab9` |
| `s414-op-env-20261213` | `9fbcb2905c5bad0da2db0f76f38883edc7be943245c5623ed61c626cfd8b0fe3` | `877a724e5f635157b08177b8a2f41de6519ca3fe0bd79f0b239d31a831f3ef7d` |
| `s414-op-observer-20261213` | `7f83b5ca21fbe1b949a5e5ee6bba21934ba5ba322f0767284b0121b6fe3a1a94` | `0236c3ed16f987917262eb115a6f06accce8c9b4faf51f2585edaf45f50bc855` |

The three CN-only P-256 keys, CSR PEMs and create JSON files are in external
custody under `~/.config/hexalith-staging-foundation/s414-op-certs-20261213/`
with directory mode `0700` and file mode `0600`. The refreshed draft reused
all three unissued requests and their existing keys. The application principal
remains unbound and excluded from issuance. Signing preparation dry-runs
verified the pinned key, 3 operational-certificate artifacts and 16 Stage 1
artifacts. Both r2 drafts are retained as unsigned historical records.

The [signed operational decision](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/authorization.json)
authorized issuance after a fresh target and CSR collision check. The
[issuance readback](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r3/issuance-readback.json)
verified native authentication for the shared, environment and observer
principals at `2026-12-13T16:30:17Z`. The earliest certificate expires at
`2026-12-13T20:30:15Z`. The application principal remains unissued and unbound.
The observer credential is in separate restricted custody.

Offline verification confirmed the r3 signature against the pinned
Administrator key and checked the issuance artifact hashes at the recorded
readback time. The [r3 target observation][stage-target-r3] supported issuance,
predates that readback, and expires at `2026-12-13T16:41:45Z`. A Stage 1
target observation must be collected after issuance and bind the readback.

Before Stage 1, use the
[Stage 1 runbook][stage-runbook] to bind a signed public recovery attestation,
the independent operational observer's issuance readback, and a fresh target
and collision observation. The r2 Stage 1 draft has `currentRecoveryPoint: null`
and `operationalObserver: null`. Use
`observe-target --operational-issuance <issuance-readback.json>` when collecting
the replacement observation after issuance. The readback binds the exact
operational authorization and detached signature. The observer checks that
authorization was active when the readback was collected, verifies the three
live CSR UIDs and certificate fingerprints against the signed requests, and
refuses any active application CSR. Refresh the target and regenerate the
unsigned packets before signing if fewer than six minutes remain.

Only `00-access-cluster.yaml` is in scope for the separate Stage 1 decision.
The server dry-run and each create use the same exact document bytes, with
request and subprocess timeouts bounded by the signed window. A collision
fails its create and stops subsequent requests. The mutation job uses public
issuance data. The independent job supplies its separately held observer
kubeconfig by explicit path and verifies the signed target and TLS leaf/SAN
before reporting RBAC readback. Later phases and revocations remain held.

### Public recovery attestation for Stage 1

Supply `currentRecoveryPoint` with `attestation` and `signature` repository
references, each containing `path` and `sha256`. The Administrator signs the
exact sanitized JSON using the pinned key in OpenSSH namespace
`hexalith-s414-stage1-recovery-point` after verifying the original Story 4.1
recovery records. Keep originals, storage locators and secret material in
restricted custody.

- Top level requires `kind: s414-stage1-current-recovery-point-v1`,
  `scope: access-bootstrap`, `clusterUid`, `recoveryPointId`, `verifiedAtUtc`
  and `expiresAtUtc`.
- `externalEtcdRecoveryPoint` requires the original `evidenceSha256`,
  `kind: external-etcd-recovery-point`, `sourceClusterUid`, `capturedAt`,
  `independentReadbackAt`, `expiresAt`, positive integer `revision` and
  `keyCount`, and SHA-256 values for `keyHash`, `canarySha256`,
  `snapshotSha256`, `configurationSha256`, `ciphertextSha256` and
  `independentReadbackSha256`. Use the same ciphertext digest and exact
  `immutableOffNodeVersion` and `independentReadbackVersion`. Record
  `objectLockMode: COMPLIANCE`, `retainUntil` at least 30 days after capture,
  `sourceEtcdClusterId`, `sourceMemberId`, `verificationResult: pass`, and
  true `snapshotIntegrityVerified`, `independentReadbackVerified` and
  `encrypted` flags.
- `fencedRestore` requires the original `evidenceSha256` and matching
  `recoveryPointSha256`, `kind: external-etcd-isolated-restore`, the same
  `sourceClusterUid`, `revision`, `keyCount`, `keyHash` and `canarySha256`,
  and `startedAt`, `finishedAt`, `capturedAt` and `expiresAt`. Record
  `verificationResult: pass` and true `isolated`, `sourceFenced`,
  `memberHealthy`, `cleanupVerified`, `sourceAndTargetVisibleStateEqual` and
  `nativeHashkvEqual` flags. Use `targetIdentityKind: external-etcd-cluster-id`
  and `targetClusterUid` and `targetMemberId` distinct from the source IDs.
- The point capture, independent readback, restore start, restore finish,
  restore capture and Administrator verification occur in that order. The
  execution window must fit within every expiry and within 24 hours of the
  point capture.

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

The December 12 [read-only cluster inventory][ro-inventory-summary]
([receipt][ro-inventory]) performed 38 zero-mutation GET/SelfSubjectReview
queries against `https://192.168.1.30:6443` under `hexalith-admin-jpiquot-20261206`
(`0` Secrets queried, both staging namespaces `NotFound`) and established four
live facts on `node1` (`v1.36.7`):
- **Capacity shortfall (`capacity.compositionEvidence` stays open):** `node1`
  reports `25.100` allocatable CPU, `93.496 GiB` RAM, `777.565 GiB` ephemeral
  storage, and `110` `maxPods` (after `kubeReserved` `200m`/`250Mi` and
  `systemReserved` `6700m`/`26250Mi`). `71` active pods (`14` Succeeded excluded)
  request `13.290` CPU (`53.600` limits) and `20.686 GiB` RAM (`65.723 GiB`
  limits), leaving **`11.810` CPU** (`-4.190` cores short of the `16` CPU
  staging limits sum; `+3.810` cores over the `8` CPU requests sum) and
  **`39` pods** (`-11` pods short of the `50`-pod staging quota sum), plus `26`
  active infrastructure/agent pods (`dapr-system` 15, `calico-system` 7,
  `cattle-system` 2, `cattle-fleet-system` 1, `tigera-operator` 1) declaring `0`
  requests. Memory (`+40.811 GiB` vs `32Gi` limits) and ephemeral storage
  (`+761.565 GiB` vs `16Gi` limits) fit comfortably. No `ResourceQuota` or
  `LimitRange` exists yet on the cluster.
- **DNS path and CNI datapath (`network.dns.peers` resolved; qualification stays open):**
  `kubelet` sets `clusterDNS: ["169.254.25.10"]` (`clusterDomain: cluster.local`),
  backed by `kube-system/nodelocaldns` (`k8s-dns-node-cache:1.26.4`, `1/1` Ready,
  `hostNetwork: true`) binding `169.254.25.10:53` and forwarding `force_tcp` to
  `coredns` (`10.233.0.3`, `v1.14.2`, 2 pods) over Calico `linuxDataplane: Iptables`
  (`bpfEnabled: false`, `nftablesMode: Disabled`, `ipipMode: Always`,
  `10.233.64.0/18`) and `kube-proxy` `mode: ipvs`. Because pods query
  `169.254.25.10` directly on the node-local interface rather than CoreDNS pod
  IPs, `network.dns.peers` is bound to `[{"ipBlock": {"cidr": "169.254.25.10/32"}}]`.
- **OpenEBS LocalPV and binder identities (`storage.compatibilityEvidence` live inventory complete):**
  `kube-system/localpv-provisioner` (`docker.io/openebs/provisioner-localpv:4.6.0`,
  `OPENEBS_IO_HELPER_IMAGE=docker.io/openebs/linux-utils:4.6.0`, default
  `BasePath=/var/openebs/local`) and `kube-system/persistent-volume-binder`
  (`kube-controller-manager:v1.36.7`) match the candidate principals verbatim.
  Existing StorageClasses are `openebs-hostpath` (`Delete`) and
  `openebs-hostpath-retain` (`Retain`, cluster default); `hexalith-staging` is
  absent and all `29` existing PVs reside under `/var/openebs/local/*`.
- **PriorityClasses and admission webhooks (`priority.productionEvidence` stays open):**
  Only `system-cluster-critical` (`2000000000`) and `system-node-critical`
  (`2000001000`) exist (`hexalith-production` does not exist yet; no
  `globalDefault` class). `ValidatingAdmissionPolicy` v1 is available and empty
  (`0` policies/bindings). `rancher.cattle.io` validating webhooks
  (`failurePolicy: Fail`) intercept `namespaces`, `resourcequotas`, and
  `limitranges`, and `dapr-sidecar-injector` (`failurePolicy: Ignore`) intercepts
  `CREATE pods`; account for both during dry-runs and admission qualification.

The December 12 [capacity and priority decision record][cap-prio-summary]
resolved the measured shortfall with zero cluster mutations:
- **Capacity budget right-sized (`capacity.compositionEvidence` bound):**
  Administrator approved right-sizing staging to **`8` CPU limits** (`2` req /
  `4` lim in `hexalith-staging` + `2` req / `4` lim in `hexalith-staging-data`,
  `capacity.allocatableCpu: "8"`) and **`25` pods** (`15` app + `10` data),
  retaining memory (`8Gi`/`16Gi` each → `32Gi`), ephemeral (`2Gi`/`8Gi` each →
  `16Gi` / `64Gi` allocatable), storage (`12` PVCs / `100Gi` data / `110Gi`
  usable of `117.6 GiB` free), LimitRange defaults, and `ext-secrets-1-isolated`
  as conservatively active. Post-staging `node1` headroom is **`+3.810` CPU**
  (reserving margin for the `26` unrequested infra/agent pods), **`+40.811 GiB`
  RAM** (`+31.461 GiB` above `10%` soft eviction), **`+713.565 GiB` ephemeral**,
  **`+14` pod slots**, and **`+7.6 GiB` staging XFS** above `110Gi`.
  [capacity-composition-qualification.json][cap-qual] is now bound in
  [successor inputs](inputs.post-428.candidate.json).
- **Production PriorityClass reserved and CEL-qualified (`priority.productionEvidence` bound):**
  Administrator formally reserved `hexalith-production` (`value: 1000`,
  `preemptionPolicy: PreemptLowerPriority`, `globalDefault: false`) distinct
  from `hexalith-staging` (`-1000`, `Never`) and Kubernetes system classes
  ([production-priority-reservation.json][prio-res]), and the subsequent
  disposable Kubernetes `v1.36.7` lab qualified the rendered `staging-pod` and
  `staging-owned-objects` CEL policies ([priority qualification][lab-prio]).

The December 12 [disposable local Kubernetes `v1.36.7` lab qualifications][lab-summary]
ran on isolated internal no-egress Docker networks with zero `node1` or live
cluster contact (matching `v1.36.7`, `kube-proxy` `ipvs`, OpenEBS `4.6.0` +
helper `linux-utils:4.6.0`, Calico `v3.32.4` `Iptables`, CoreDNS `v1.14.2`,
`hostNetwork` `nodelocaldns:1.26.4` at `169.254.25.10`, and pinned
`busybox:1.37.0-musl`) and bound four pre-apply receipts while catching and
fixing two real Kubernetes `v1.36.7` compatibility defects:
- **`storage.compatibilityEvidence` bound ([receipt][lab-storage]):** Caught and
  fixed a real Stage 3 CEL bug in `staging-owned-objects` (`object.globalDefault == false`
  threw `no such key: globalDefault` under Go `omitempty`; fixed to
  `(!has(object.globalDefault) || object.globalDefault == false)`). All 5 AR-32
  stages then passed server dry-run and apply under their exact principals;
  genuine `kube-system/localpv-provisioner` (`4.6.0` + `linux-utils:4.6.0`) and
  `persistent-volume-binder` provisioned and bound `hexalith-staging` on
  LUKS2-backed XFS `prjquota` with `local.pv.quota.success` (`0%` grace),
  `Retain`, claim UID linkage, zero controller admission denials, unaffected
  control PVC on `openebs-hostpath-retain`, `18/18` storage bypass denials, and
  least-privilege observer `SubjectAccessReview` (`--validate=false`) + `6/6`
  readbacks with Secrets denied.
- **`priority.productionEvidence` bound ([receipt][lab-prio]):** Chained with
  [production-priority-reservation.json][prio-res]; direct, Deployment, and
  StatefulSet Pods defaulted to `-1000`/`Never` + LimitRange budgets;
  ephemeral-container patch passed; `13/13` denials passed (omitted priority
  with and without `globalDefault: true`, `hexalith-production`,
  `system-cluster-critical`, `system-node-critical`, controller-created bad
  Deployment, unbounded/`0`/`257Mi`/`Memory` `emptyDir`, inline `csi` via CEL
  whitelist, `hostPath`/privileged via PSA). A live `CREATE pods` mutating
  webhook test proved `staging-pod` executes after `dapr-sidecar-injector` and
  rejects injected unbounded `emptyDir` while admitting bounded `16Mi`
  `emptyDir` (so Stories 4.16/4.22 must bound any Dapr-injected `emptyDir` to
  `<= 256Mi`).
- **`network.dns.qualificationEvidence` bound ([receipt][lab-dns]):** Confirmed
  Calico Felix keeps `-A INPUT -j cali-INPUT` at position 1 ahead of
  `nodelocaldns`'s `INPUT ACCEPT` rules (even with `8` `raw` `NOTRACK` and `4`
  `filter` rules active). Under `default-deny-all` alone, `100%` of UDP/TCP 53,
  port `9254`, and direct CoreDNS probes were blocked in both namespaces (`0`
  bypass). After `allow-qualified-dns` (`169.254.25.10/32`), UDP 53 and full
  `108`-byte DNS-over-TCP wire queries (`10.233.0.1`) succeeded in both
  namespaces while `169.254.25.10:9254` and direct CoreDNS queries stayed
  blocked.
- **`network.qualificationEvidence` bound ([receipt][lab-cni]):** Caught and
  fixed a real Kubernetes `v1.36.7` controller mismatch in `candidate_probe.py`
  (`Endpoints`/`EndpointSlice` Pod `targetRef` omits `apiVersion`; accepted
  omitted/empty `apiVersion` while still refusing mismatches and requiring exact
  `Event` `apiVersion` and creation-time Pod UIDs). All 5 `candidate_probe.py`
  phases passed with stable policy UIDs, healthy unchanged peers, read-only
  observer readbacks (`exec`/`delete` denied), `candidate_probe.evaluate`
  returning `offlineConsistent: true` (`liveAcceptance: false`),
  `cleanup_proposal` attributing all `31` real objects (`19` controller objects),
  and `4/4` staging Redis service-flow checks passing.

## Historical unresolved inputs before the December 12–13 qualifications

The successor assessment now reports **2 unresolved evidence fields and one
expired target attempt** (`identities.qualificationEvidence`,
`network.dns.peers`, `capacity.compositionEvidence`,
`storage.compatibilityEvidence`, `priority.productionEvidence`,
`network.dns.qualificationEvidence`, and `network.qualificationEvidence` are
now bound from the December 12 receipts). Keep the approved
choices below as proposals or dated observations until the relevant evidence is
available. Every evidence input is a sanitized repository-relative regular file
and its SHA-256 (`{path, sha256}`), without secrets, private keys or kubeconfig
material. File/hash validation is not authentication. Bind the real evidence,
outcomes, target and versions in the Administrator record.

| Missing fields | What would resolve them |
| --- | --- |
| `storage.encryptionEvidence` | Qualify persistent mount identity and fail-closed behavior if the mount is absent. The read-only receipt already proves the current LUKS2 mapper, XFS `prjquota` accounting/enforcement and distinct production backing. It does not show how the correct encrypted filesystem is restored after reboot or how LocalPV is fenced until then. Scope any proof that requires interruption or host changes separately. |
| `storage.custodyEvidence` | Qualify the proposed dedicated off-host recovery principal and its separate authentication. Bind the device, off-host store, protected key/policy ID, retention and audit settings, exact backup version, expected integrity baseline and fenced restore result. Show that routine Administrator, node and deploy credentials cannot recover or alter the material, key, policy, retention or audit trail. Use a pre-apply rehearsal with the original node and ordinary Administrator credential unavailable, then retain a separate authenticated recovery receipt for the actual staging volume after apply. Rancher and Story 4.0 recovery receipts do not substitute. |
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
The live LocalPV and binder ServiceAccount principals were confirmed on
December 12 as `system:serviceaccount:kube-system:localpv-provisioner` and
`system:serviceaccount:kube-system:persistent-volume-binder`. The proposed
recovery principal is `scaleway:iam:app/hexalith-staging-recovery`. Its
approval and effective denials cannot be inferred from its name or from the
Rancher backup store.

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
   strict API-server dry-run and create-only submission of `00-access-cluster.yaml`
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

## Historical operator handoff before the December 13 storage decisions

1. **Sign and execute the `node1` staging mount-guard decision (`storage.encryptionEvidence`):**
   - Tooling & unit: [staging_mount_guard.sh](staging_mount_guard.sh) (`sha256: 36f8d7fdcce9fa6fb6c56dcdc8a6ef13f5864a2e6b86a3ad4ccbd59dc8ce7942`) and [hexalith-staging-mount-fence.service](hexalith-staging-mount-fence.service) (`sha256: e80897c3eecab6d87091ce41086bb3fab1f23fab93236a76525635801339227a`).
   - Local mount-namespace qualification: [mount-guard-lab-qualification.json][mg-lab] (`unshare -m --propagation private`, zero `node1` contact) proved zero-downtime `install-guard` via private bind-mount while encrypted XFS stayed mounted, simulated reboot + `boot-fence` enforcing `chattr +i` + `EPERM` write denial with separate synthetic production mount unaffected, negative refusals for wrong LUKS UUID / wrong XFS UUID / non-empty uncovered directory, and UUID-pinned `open` + `verify-fence-reopen` preserving fixture data with XFS `prjquota` accounting and enforcement ON.
   - Unsigned Administrator decision draft & runbook: [authorization.draft.json][mg-draft], [allowed-signers][mg-signers], and [SIGNING-AND-RUNBOOK.md][mg-runbook] (namespace `hexalith-s414-node1-mount-guard`). Never run [provision-node1-ssd.sh](provision-node1-ssd.sh) on the already-provisioned volume; never edit `/etc/fstab`, `/etc/crypttab`, `kubelet.service`, or `/var/openebs/local`.
2. **Sign and execute the Scaleway off-host recovery custody decision (`storage.custodyEvidence`):**
   - Tooling: [staging_custody_rehearsal.py](staging_custody_rehearsal.py) (`sha256: ac507f0151a47fbad830bded0c108de883fa1366827db60fa6e263c2f5552276`).
   - Zero-mutation read-only Scaleway preflight: [preflight-scaleway.json][scw-pre] confirmed org `473492ff-94c0-44dc-bc87-4f0bb3a463b7`, project `hexalith-recovery` (`bed84924-0e48-4275-8b7c-5d9a1f57a8dd`), absent `hexalith-staging-recovery`, all 7 non-recovery IAM apps pinned by UUID, `0` KMS keys in `fr-par`, `hexalith-recovery-points` versioning `Enabled` + `COMPLIANCE` 30-day Object Lock + exact Story 4.0 policy + empty `staging-storage/`, and reachable Audit Trail API (`HTTP 200`, `27` products).
   - Local loopback qualification: [custody-local-rehearsal.json][cust-lab] proved AES-256-GCM + KMS-wrapped DEK with bound AAD, 30-day `COMPLIANCE` Object Lock + exact `VersionId` readback, `53/53` HTTP `403` negative denials across routine K8s Admin / `node1` / deploy / observer / all 7 non-recovery Scaleway IAM apps + non-owner validator user `user_id:97a06b64-82d5-47bc-8642-06f84b86db99` / self-delete / retention-shorten / policy-tamper / KMS-delete / Audit-Trail-tamper, ciphertext & AAD tamper refusals, and fenced restore (`liveClusterFenced: true`).
   - Unsigned Administrator decision draft & runbook: [authorization.draft.json][scw-draft], [allowed-signers][scw-signers], [proposed-bucket-policy.json][scw-bpol], and [SIGNING-AND-RUNBOOK.md][scw-runbook] (namespace `hexalith-s414-scaleway-custody-rehearsal`).
3. **Verify live Stage 3/5 webhook compatibility and repeat lab proofs on `node1` during Stage 6.**
   The four disposable local Kubernetes `v1.36.7` lab qualifications are complete
   ([summary][lab-summary]). When advancing to live stages, run live server
   dry-runs against `rancher.cattle.io` `Fail`-policy webhooks on Stages 3/5,
   confirm `-A INPUT -j cali-INPUT` precedes `nodelocaldns` `INPUT ACCEPT` rules
   on `node1`, and repeat storage, priority, DNS, and CNI checks on live staging
   during Stage 6. Note that the four December 12 qualification certificates
   expire at `2026-12-12T20:20:14Z..16Z`; issue fresh bounded operational
   credentials under a separate decision if Stage 1 runs after expiry.

Both `storage.encryptionEvidence` and `storage.custodyEvidence` remain `null` in
[inputs.post-428.candidate.json](inputs.post-428.candidate.json) until the
Administrator signs and executes both decisions above and binds the resulting
live receipts. Collect the short-lived Kubernetes target receipt last, after
both receipts are bound. Render offline and bring back the exact, still-unsigned
Stage 1 decision for review. Until then there are no Stage 1 manifest bytes or
plan digest to sign.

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
- **December 12, signed issuance and authenticated qualification (16:02–16:25 UTC).**
  The fresh read-only [qualification preflight][qual-preflight] matched the
  native target, Administrator credential, `kubectl` binary, absent new and
  retired CSR names, zero direct RBAC bindings, unchanged Calico pins, and 184
  pre-grant authorization denials. Under the signed [replacement issuance decision][qual-auth]
  (after Administrator confirmation of prior credential disposition), all four
  exact 4-hour CSRs were created and approved once, then execution stopped
  fail-closed at certificate readback because Kubernetes `csrsigning` backdates
  `NotBefore` by 300 seconds (`NotAfter - NotBefore = 14700s`, expiring at
  `2026-12-12T20:20:14Z..16Z`) whereas the decision required exact `14400s`
  ([readback at stop][qual-stop]). Under the zero-cluster-write signed
  [readback and qualification decision][qual-rb-auth], all four already-issued
  certificates passed CA, subject, SPKI, EKU, and direct mTLS `SelfSubjectReview`
  checks (`system:authenticated` only, zero direct bindings), were stored in
  restricted custody (`0600`), and completed authenticated read-only checks with
  fresh Administrator Calico positive controls ([qualification observation][qual-obs]).
  Across all four issued identities, **72/76** authenticated HTTP `GET` checks
  returned `403 Forbidden`, **4/76** returned `404 NotFound` on the non-existent
  `GlobalNetworkPolicy` `calico-system.s414-access-review` (when zero global
  policies exist; `LIST` and existing-object `GET` returned `403 Forbidden`, and
  zero `200 OK` responses occurred), and **248/248** authenticated
  `SelfSubjectAccessReview` checks on `calico-system` tier, `default` tier,
  `crd.projectcalico.org`, and core/foundation resources returned `allowed: false`
  with zero evaluation errors. Outer `calico-tiered-policy-passthrough` RBAC
  (`12/12` per identity on raw `projectcalico.org/v3` routes to `calico-apiserver`)
  is recorded alongside the denied tier enforcement. The Administrator accepted
  this evidence to populate `identities.qualificationEvidence`; the application
  identity remains unbound and Stage 1 remains held.

| Previous username | Candidate username | Reviewed role boundary |
| --- | --- | --- |
| `hexalith-staging-shared` | `hexalith-staging-shared-20261212` | Shared-infrastructure grant only through Stage 1. Keep fenced until separately authorized admission verification. |
| `hexalith-staging-env` | `hexalith-staging-env-20261212` | Environment-layer binding after shared foundation creation. |
| `hexalith-staging-app` | `hexalith-staging-app-20261212` | Unbound throughout Story 4.14. |
| `hexalith-staging-observer` | `hexalith-staging-observer-20261212` | Separate read-only verification. Stage 1 covers only its reviewed cluster grant. Namespaced grants are a later stage. |

### Status after authenticated identity qualification

`identities.qualificationEvidence` is now bound in
[inputs.post-428.candidate.json](inputs.post-428.candidate.json) to the
[authenticated qualification observation][qual-obs]. The four issued
qualification certificates are short-lived (`2026-12-12T20:20:14Z..16Z`) and
grant no Kubernetes roles; keep `hexalith-staging-app-20261212` unbound and
obtain fresh bounded operational credentials under a separate decision if Stage
1 runs after expiry. Any shared Calico change still requires its own approved
scope and preservation proof.

The December 13 checkpoint supersedes this identity-qualification cut. The
limited provider milestone and subsequent staging work wait on their own gates.

[decision]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/authorization.json
[issuance]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/issuance-receipt.jsonl
[historical-handoff]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-20261208t201910z/reviewed-handoff.md
[issuance-readback]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-issuance-readback-20261208t203133z/observation.json
[dependency]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-dependency-20261209t053640z/observation.json
[partial-review]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-access-20261209t054134z/observation.json
[latest]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-calico-access-20261209t054200z/observation.json
[review]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-administrator-read-only-review-20261212t104628z/observation.json
[replacement]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/authorization.draft.json
[qual-preflight]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/preflight.json
[qual-auth]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/authorization.json
[qual-stop]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-20261212/readback-at-stop.json
[qual-rb-auth]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-readback-20261212/authorization.json
[qual-obs]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-qualification-readback-20261212/qualification-observation.json
[ro-inventory]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-read-only-inventory-20261212t163825z/observation.json
[ro-inventory-summary]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-read-only-inventory-20261212t163825z/summary.md
[cap-qual]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/capacity-composition-qualification.json
[prio-res]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/production-priority-reservation.json
[cap-prio-summary]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-capacity-and-priority-decision-20261212/summary.md
[lab-summary]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/summary.md
[lab-storage]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/storage-compatibility-qualification.json
[lab-prio]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/priority-production-qualification.json
[lab-dns]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/network-dns-qualification.json
[lab-cni]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-disposable-lab-qualification-20261212/network-cni-qualification.json
[mg-lab]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/mount-guard-lab-qualification.json
[cust-lab]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-storage-guard-and-custody-prep-20261213/custody-local-rehearsal.json
[mg-draft]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/authorization.draft.json
[mg-signers]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/allowed-signers
[mg-runbook]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-node1-mount-guard-20261213/SIGNING-AND-RUNBOOK.md
[scw-pre]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/preflight-scaleway.json
[scw-draft]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/authorization.draft.json
[scw-signers]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/allowed-signers
[scw-bpol]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/proposed-bucket-policy.json
[scw-runbook]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-scaleway-custody-rehearsal-20261213/SIGNING-AND-RUNBOOK.md
[stage-target]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r2/target-observation.json
[stage-inputs]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r2/inputs.stage1-rendered.json
[stage-assessment]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/assessment.json
[stage-plan]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/plan.json
[stage-draft]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/authorization.draft.json
[stage-scope]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/rendered-manifests/00-access-cluster.yaml
[stage-runbook]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213-r2/SIGNING-AND-RUNBOOK.md
[op-draft]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r2/authorization.draft.json
[op-runbook]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213-r2/SIGNING-AND-RUNBOOK.md
[stage-target-r1]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213/target-observation.json
[stage-target-r3]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-prep-20261213-r3/target-observation.json
[stage-draft-r1]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-stage1-access-bootstrap-20261213/authorization.draft.json
[op-draft-r1]: ../../_bmad-output/implementation-artifacts/evidence/epic-4/4-14/s414-op-certs-20261213/authorization.draft.json
