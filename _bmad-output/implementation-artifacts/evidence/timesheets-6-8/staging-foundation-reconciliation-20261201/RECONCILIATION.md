# Timesheets Story 6.8 staging foundation reconciliation

**First stage blocked for approval.** Three of the original 42 checks now have observed values for offline use. The other 39 still prevent the candidate from rendering. Stories 4.1, 4.3 and 4.28 lack accepted closeouts for the foundation sequence. The first stage has a defined four-object scope and still needs named operators, exact rendered bytes and a recovery and approval window. The cluster was accessed through TLS-verified GETs. Story 6.8 remains open. [Original approval checkpoint](../staging-foundation-20261201/APPROVAL-CHECKPOINT.md) · [Prior continuation](../staging-foundation-continuation-20261201/continuation-evidence.json) · [Operator handoff](../../../../../eng/timesheets-deployment/story-6-8-operator-handoff.md)

## What passed

| Check | Result |
| --- | --- |
| Evidence integrity | All 10 checkpoint and both continuation checksum entries matched. All 22 checkpoint source digests matched their recorded Platform commit, and all four historical Timesheets Git object pins matched. The checkpoint's named local branch is absent in this checkout. The referenced commit and both chart trees are available, and the two trees match current Platform HEAD. The downloaded Gateway API Standard asset matched the pinned digest and size. |
| Archived and updated candidate | Archived assessment reproduced byte-for-byte against its original source snapshot and observation time. Updated assessment reproduced at the new observation time. Both refuse after their target windows expire. All five dependency source references in the updated assessment match the current pinned bytes. |
| Actual inputs | `candidate.py assess`, `render` and `plan` each exited 2 with the same 39 field refusals during the new observation window. No manifest directory or plan was emitted. |
| Complete synthetic inputs | `assess/render/plan` each exited 0. Verified all five manifest digests, the plan digest, all eight stages marked non-executable, the four first-stage objects and the absent application binding. A modified manifest caused plan exit 2. |
| Repository suites | Foundation 107/107, staging secrets 48/48, Timesheets deployment 72/72. The final Timesheets run used repository-pinned Helm 4.2.0 and covered offline chart rendering with fixture values. |
| Downstream secret inputs | The real Story 4.15 assess command exited 2 with 43 field refusals. Its owner-specific input requirements are tracked independently. [Story 4.15 inputs](../../../../../eng/staging-secrets/MISSING-INPUTS.md) |
| Target inventory | Observed Kubernetes `v1.35.11` from 18:55:15–18:55:18 UTC, on `2026-12-01`. The two proposed roles, two proposed bindings, two staging namespaces, Gateway API CRDs, and native validating policies and bindings were absent. OpenEBS provisioner and binder inventory corroborated the previous observation. No server dry-run or runtime probe ran. |

[Updated inputs](candidate.inputs.json) · [Assessment](candidate.assessment.json) · [Target observation](target-observation.json) · [Verification receipt](verification.json) · [Package SHA-256 ledger](SHA256SUMS)

The retained 39-check assessment uses the observation time. After the window, an ordinary CLI run also reports the expired target. To replay the retained result offline from the repository root, use the candidate's time seam.

```sh
run-with-temp env PYTHONPATH=eng/staging-foundation python3 -B - <<'PY'
import json
from pathlib import Path
import candidate

evidence = Path("_bmad-output/implementation-artifacts/evidence/timesheets-6-8")
review = evidence / "staging-foundation-reconciliation-20261201"
inputs = json.loads((review / "candidate.inputs.json").read_bytes())
at_observation = candidate.timestamp(inputs["target"]["observedAt"])
actual = candidate.encoded(candidate.assess(inputs, now=at_observation))
assert actual == (review / "candidate.assessment.json").read_bytes()
PY
```

## Reconciliation of the original 42 checks

The user confirmed they are the project's sole contributor and operator. The Owner column identifies the responsibility under which each decision or receipt is prepared, with the user as the single point of contact for project-owned work. The candidate requires separate Kubernetes usernames and qualified credential and grant evidence for the Administrator, shared, environment, application and observer roles. The table retains the original 42-check baseline. For a successor candidate, select `storage.custodyMode: sole-operator-off-host`, supply `storage.recoveryAuthority` in place of `storage.deputy`, and bind the off-host recovery and restore evidence under `storage.custodyEvidence`. [Operator clarification](SCOPE-APPROVAL.md#sole-operator) · [Sole-operator foundation design](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md#sole-operator-custody-and-acceptance)

| Candidate field | Owner | Current evidence and exact outstanding input |
| --- | --- | --- |
| `storage.provisionerPrincipal` | OpenEBS owner | **Supplied for offline use.** `system:serviceaccount:kube-system:localpv-provisioner` matches the Deployment's ServiceAccount. Storage compatibility still needs the authenticated PV provision request and successful staging admission. |
| `storage.binderPrincipal` | Kubernetes control-plane owner | **Supplied for offline use.** `system:serviceaccount:kube-system:persistent-volume-binder` is supported by the retained controller flags and binding evidence. The ServiceAccount UID still matches. Storage compatibility needs the authenticated bind request and successful staging admission. |
| `network.dns.resolverAddresses` | Kubernetes DNS owner | **Supplied for offline use.** `["169.254.25.10"]` comes from kubelet `clusterDNS` and NodeLocalDNS inventory. Verify the effective staging Pod resolver and actual packet path under the DNS qualification checks below. |
| `storage.productionStorageClassName` | Storage owner | Exact designated, non-staging production StorageClass name and selection record. The two observed OpenEBS classes share `/var/openebs/local`. |
| `priority.productionClassName` | Scheduling owner | Exact reserved production PriorityClass name. API inventory contains only the two system priorities. |
| `storage.basePath` | Storage owner | Canonical absolute staging LocalPV path on its own qualified mount, with the path-to-device mapping. |
| `storage.productionBasePath` | Storage owner | Canonical absolute production LocalPV path and mapping. Prove it does not overlap the staging path. |
| `storage.backingDevice` | Storage/node owner | Canonical device path and verified mount/device identity for staging, including through encryption. |
| `storage.productionBackingDevice` | Storage/node owner | Canonical device path and verified mount/device identity for production, with separate backing storage. |
| `storage.administrator` | Administrator and key-custody owner | Named storage recovery custodian authorized to act as Administrator. |
| `storage.deputy` | Administrator and key-custody owner | Named independent storage recovery deputy and the exact recovery scope. |
| `identities.administrator` | Platform Administrator | Actual Kubernetes username for installing the grants, bound to separate stage credential evidence. |
| `identities.sharedInfrastructure` | Platform Administrator and shared infrastructure owner | Actual Kubernetes username for the shared grant subject and the later admission and namespace operator. |
| `identities.environmentLayer` | Platform Administrator and environment owner | Actual Kubernetes username for the later environment layer and bounded data-provider authority. |
| `identities.applicationDeploy` | Platform Administrator and release owner | Exact future application deploy username for the effective-denial matrix. This stage issues no application binding. |
| `identities.observer` | Platform Administrator and independent acceptance owner | Actual distinct Kubernetes username for the observer binding, isolated from deploy privileges. |
| `storage.compatibilityEvidence` | Storage, OpenEBS and Kubernetes owners | Digest-bound receipt for exact Kubernetes/admission/provisioner versions, XFS `prjquota` support and enforcement, and genuine staging provision/bind control paths with authenticated request identities, class and PVC/PV linkage. |
| `storage.encryptionEvidence` | Storage security owner | Digest-bound evidence tying encryption-at-rest and key custody to the actual staging backing device and mount. |
| `storage.custodyEvidence` | Backup and key-custody owners | Digest-bound independent Administrator/deputy recovery custody and usable, tested recovery for the intended storage. |
| `priority.productionEvidence` | Scheduling owner | Digest-bound proof that the reserved production class is qualified at `1000`, distinct from staging, with the relevant admission/defaulting behavior. |
| `identities.qualificationEvidence` | Platform Administrator and separate observer | Digest-bound records for each distinct username, its public credential fingerprint or equivalent, effective groups, inherited grants and positive/negative authorization outcomes. |
| `rbac.inventoryEvidence` | Platform RBAC, provider and release owners | Digest-bound owner approval of complete namespaced resource scope and ownership, including environment ConfigMap names and the rendered application/provider resource inventory. |
| `network.qualificationEvidence` | Calico owner and independent observer | Digest-bound evidence for the target CNI and actual staging paths, with separately observed ingress and egress decisions and positive controls on the effective policy composition. |
| `network.dns.qualificationEvidence` | Kubernetes DNS and Calico owners | Digest-bound evidence of the staging Pod resolver and verified TCP/UDP 53 reachability and restrictions, including NodeLocal host networking and any translation. |
| `network.flowReviewEvidence` | Platform network and service owners | Digest-bound owner sign-off of the five named flow reviews, their exact peers, ports and protocols where required, and links to separately owned policy bytes for flows outside the candidate's staging scope. |
| `capacity.compositionEvidence` | Capacity, scheduling and storage owners | Digest-bound node placement and capacity budget after system/production reservations, including both namespace limits, temporary storage, eviction headroom, persistent storage quotas and usable reserve. |
| `probe.imageQualificationEvidence` | Platform release owner and independent probe observer | Digest-bound image qualification for non-root `sh`, `date +%s`, `timeout -s KILL`, `httpd -f` and `nc -z -w`, including scratch permissions and deadline behavior. |
| `rbac.providerResources` | Platform provider and RBAC owners | Exact approved `apiGroup`/plural `resources` list for additional namespaced provider CRDs, or an explicitly approved empty list. Observed Dapr CRDs are covered by separate built-in grants. |
| `rbac.applicationPackageResources` | Platform RBAC owner and Timesheets release owner | Exact approved `apiGroup`/plural `resources` list for the unbound application Role. Chart source enumerates Deployment, Service, ConfigMap and HTTPRoute. The owner must bind that inventory to approved renders and identify all required kinds and ownership. |
| `network.dns.peers` | Kubernetes DNS and Calico owners | Exact permitted resolver host CIDRs (`/32` or `/128`) or exact namespace-name and Pod-label pairs proven on the staging datapath. The reported resolver IP alone does not determine the enforcement peer. |
| `network.dataServices` | Platform environment, Redis, EventStore and network owners | Per reachable data service, supply unique name, exact server and client Pod labels, native TLS TCP port, TLS requirement and digest-bound provider contract. Include both independent Redis state boundaries where reachable from staging. |
| `network.additionalFlows` | Platform network owner | Approved in-staging source and destination namespaces and Pod labels, protocol, port and purpose for each additional flow, or approved `[]` with all five reasons. APP-to-DATA flows belong in the native-TLS inventory. |
| `network.flowReview.replication` | Data/Redis and EventStore owners | Exact replication peer/port justification or an explicit topology-specific reason no flow is needed. |
| `network.flowReview.ha` | Data service and HA owners | Exact HA/quorum/health peer and port justification or approved non-applicability for the chosen topology. |
| `network.flowReview.monitoring` | Observability owner | Exact collector/target flow with selectors, port and direction, or approved non-applicability. |
| `network.flowReview.backup` | Backup owner | Exact backup/restore controller or endpoint flow with direction, port and scope, or approved non-applicability. |
| `network.flowReview.custody` | PKI and key-custody owners | Exact issuing or key-custody flow with direction, port and scope, or approved non-applicability. |
| `capacity.allocatableCpu` | Cluster capacity owner | CPU quantity reserved for staging after other allocations. Current quotas require at least 16 CPU across the two namespace limits. |
| `capacity.allocatableMemory` | Cluster capacity owner | Staging memory quantity after system and production reservations. Current limits require at least 32Gi. |
| `capacity.allocatableEphemeralStorage` | Cluster capacity and storage owners | Staging ephemeral-storage quantity after reservations and eviction headroom. Current limits require at least 16Gi. |
| `capacity.stagingUsableStorage` | Storage capacity owner | Usable staging filesystem capacity and reserve calculation for the qualified device, covering at least the 100Gi data quota. |
| `probe.image` | Platform release and probe owners | Exact registry/repository `@sha256:<digest>` reference for the qualified non-root probe image. |

Every evidence field requires a repository-relative regular-file `path` and matching `sha256`. Retain sanitized evidence and custody references in the package. Raw node allocatable, installed class names, CRD scope and chart kinds are inventory observations. [Candidate input contract](../../../../../eng/staging-foundation/CONTINUATION-PACKAGE.md) · [Prior resolver, storage and chart observations](../staging-foundation-continuation-20261201/continuation-evidence.json)

## Operational gates for the foundation sequence

| Gate | Owner | Missing input and current credit |
| --- | --- | --- |
| Story 4.1 | Administrator and Kubernetes maintenance owner | Signed production Calico release and accepted postflight, separately approved Velero update and postflight, OpenEBS compatibility, refreshed recovery and preflight, signed V3/Hop 2 gate, Hop 2 closeout and signed overall `upgrade-result.json`. Hop 1 passed and the matching-kernel Calico replay passed its isolated checks. Production Calico and Hop 2 gates remain closed. [Replay](../../epic-4/4-1/20261201t170922z-calico-production-kernel-replay/summary.md) |
| Story 4.3 | Administrator and Forgejo runner owner | Signed `runner-relocation-result.json` with approved placement, live job matrix and in-job isolation, cutover, revocation, source removal, secure erasure and provider residual proof. The bounded `same-host-rootless` option now has design approval. The repository records static exclusions and still lacks an accepted live cutover. [Story 4.3](../../../4-3-relocate-the-privileged-forgejo-runner.md) |
| Stories 4.2 and 4.27 | Administrator, access and retirement owners | Both closeouts are credited. Bind their scope to the approval target, and obtain current recovery and access evidence for the new window. The archived 4.27 recovery window is past. [Story 4.2 closeout](../../../4-2-close-public-admin-exposure-and-anonymous-registry-reads.md) · [Story 4.27 retirement result](../../epic-4/4-27/s427-accept-20261130t1623z/result.json) |
| Story 4.28 | Administrator and Rancher management owner | Accepted private install/import and managed-cluster identity, verified artifact provenance, local-admin/MFA decision, named native certificate transition, retained authority disposition, workload preservation and fenced restore with native administration proof. Story 4.28 is in backlog and requires accepted 4.1. [Story 4.28](../../../4-28-deploy-rancher-and-register-the-existing-cluster.md) |
| Exact authorization and recovery | Platform Administrator and independent acceptance owner | Signed approval for the defined scope and order, exact manifest and plan digests, qualified stage principal and group record, fresh target/drift checks, finite window, current recovery point and verified independent native access. Complete prerequisite acceptance in the checkpoint sequence. The candidate plan explicitly requires all five before namespace creation and leaves live approval to their entitled owners. |

## Smallest first-stage proposal

Use the candidate plan's `access-bootstrap` stage, which is the first foundation manifest. Scope the approval to `00-access-cluster.yaml`. The checkpoint sequences a separate Gateway API Standard install before the candidate manifests. The Administrator must confirm the sequence when approving the package. The Gateway install is a separate cluster-scoped change and has its own recovery and verification requirements. The first-stage packet covers RBAC only. [Candidate plan implementation](../../../../../eng/staging-foundation/candidate.py#L673) · [Checkpoint apply order](../staging-foundation-20261201/APPROVAL-CHECKPOINT.md#apply-order-for-a-later-approved-window)

**Target.** Context `jpiquot@local`, API `https://192.168.1.30:6443`, `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`. The CA, kubectl `v1.36.1` binary digest and inventory certificate fingerprint match the archived observation. The refreshed receipt gives the exact hashes. Its attempt `ts68-reconcile-20261201t185518z` ends at `2026-12-01T19:10:18Z`. The recorded `jpiquot` certificate was checked against the prior inventory receipt. Obtain a fresh API-verified binding for the Administrator's own approved credential and a separately verified binding for each later principal. Requalify affected compatibility and discovery evidence against the post-upgrade target version. [Target receipt](target-observation.json)

| Object in the first stage | Scope |
| --- | --- |
| ClusterRole `staging-shared-deploy` | `get/update/patch` on named staging namespaces, the staging StorageClass/PriorityClass and the candidate admission policy/binding names. `create` on those resource kinds is cluster-scoped because Kubernetes create rules cannot match by resource name. |
| ClusterRoleBinding `staging-shared-deploy` | Binds the matching role to the exact named shared infrastructure User. |
| ClusterRole `staging-verification-observer` | `get/list/watch` on namespaces, PVs, StorageClasses, PriorityClasses, native validating admission policies/bindings and cluster RBAC. `create` on SubjectAccessReviews for permission queries. |
| ClusterRoleBinding `staging-verification-observer` | Binds the matching role to the exact named independent observer User. |

The Administrator applies the four objects. The two binding subjects are distinct from each other and from the Administrator. Keep shared deploy credentials fenced between the grant install and admission qualification. At that point, native admission can scope namespace and class creation. Native admission policies and bindings themselves remain under the reviewed exact-byte workflow, with no native self-protection. The environment and application identities participate in later validation of denied writes. The first-stage approval excludes namespaces, namespace roles or bindings, admission objects, classes, Gateway API, Secrets, storage volumes, workloads, and ingress. The application role stays unbound.

### Artifacts to bind

| Artifact | Identity |
| --- | --- |
| Platform source | `8dcd94f243f79049b9f5dafa930cde975f082db9` |
| Candidate renderer SHA-256 | `dcbc8d2ff38520286f9cf56cc617d255a524104a0777c6179c592cf7f3c39a62` |
| Updated input SHA-256 | `7df63cc6e0be4d11a57057a4b00115de2d19d379f514846f68e8162a4826e9bf` |
| Updated assessment SHA-256 | `02b14d4b7d0e4aea475ecd9eb57886670e65a0f2ce7b1fe236d6de6b0fe6e2ff` |
| Target receipt SHA-256 | `1252a5c9ee5edd1ac300c84530bb57f6e1b75d20cf398bc227ea7091f012c33e` |
| First-stage manifest and plan | **Missing.** Platform preparer must run the supported all-layer renderer after the 39 inputs are supplied, then bind the exact `00-access-cluster.yaml` SHA-256/size, the full manifest ledger, input/source hashes, and `planSha256`. Sign authorization for the four objects and named subjects only. |
| Separate Gateway API Standard v1.6.1 bundle | SHA-256 `24d931f22abd8e40c973264319ead7cfa09d0fb7716b7ab1ee2ff174cb063a73`, 1,170,953 bytes. Ten CRDs and the `safe-upgrades.gateway.networking.k8s.io` policy and binding. Edge and Kubernetes owners must bind their exact window and validation to these bytes if this prior step is retained. [Archived upstream lock](../staging-foundation-20261201/upstream-artifacts.json) |

### Validation and recovery for a later approved window

1. Fold owner receipts into new inputs and run `candidate.py assess`, `render` and `plan` in a private scratch workspace. Compare the four exact objects, every rule and both subjects against the signed scope. Check bytes, input/source hashes and plan digest and qualify the exact RBAC in matching isolated Kubernetes. Account for effective inherited/group grants. Confirm the shared User's cluster-scoped create boundary and custody controls before granting it.
2. Record pre-change inventory and current recovery custody. Immediately before testing or applying on the target, recheck API origin/SAN, CA, cluster UID, tool hash/version, expiry, exact collision inventory and the Administrator's actual username, groups and public credential binding. During the authorized window, use strict server-side dry-run on only the reviewed manifest with the intended field manager. Stop on conflict, unexpected objects or grants, drift, or mismatched dry-run output.
3. After the separately authorized exact-byte apply, read back four UIDs, labels, rules, roleRefs, subjects and field ownership. Verify intended shared and observer permissions through their qualified contexts. Confirm the observer lacks workload writes, Secret reads and impersonation, and check the recorded denials for cross-layer and application deployment authority. Confirm the four-object scope and the absence of staging namespaces and workload bindings. Repeat the target and identity checks and hand the exact readback to the independent acceptance owner. Keep the shared credential fenced pending the next authorized admission step.
4. On failure, stop before admission or namespace work. Keep the shared credential fenced, record what actually applied and preserve object UIDs, resource versions, rules, subjects, field ownership, target identity, evidence hashes and diagnostics. The Administrator and independent acceptance owner compare against the pre-change baseline and determine whether any grant took effect. After a fresh target and drift check, use a reviewed strict dry-run and forward convergence with the same bytes or submit a separately approved correction. If immediate revocation is needed, the Administrator uses the pre-approved exact binding withdrawal with the observed UID and resourceVersion preconditions, then verifies loss of effective permission including inherited paths. Obtain that withdrawal authorization in the stage window. Keep namespace, PVC/PV and state recovery outside this procedure.

## Story 6.8 remains open

The first grant stage does not qualify the staging environment. Namespace admission, isolated network and storage, provider TLS/recovery, staging Dapr, edge and private runner paths still need their own owner evidence. The current EventStore pin `d118c1f86b53b1bc723fcecb7107335b993f5951` has recorded hosted publication-authority fixture success, and the Kafka Phase A attempt passed 12/12 vectors. The production catalog and target-bound delivery evidence for Timesheets still need EventStore approval and readback. [Platform readiness record](../../../../planning-artifacts/implementation-readiness.md) · [Broker qualification](../../../../../docs/implementation/story-4-17-next-candidate-intake.md)

Keep the Timesheets tracker open until the approved deployment qualifies its real Project workflow and persists sanitized results in the launch register. Require the EventStore production trust/receiver observations, dedicated TLS catalog authority state, signed activation and independent participant readback, durable delivery, authoritative opening generations and committed promotion evidence. The run must demonstrate committed commands and projection catch-up, human and SDK ledger parity and comment suppression, restart and rebuild continuity, and second-tenant denial with authoritative no-change evidence for absent and existing owner streams. [Operator handoff](../../../../../eng/timesheets-deployment/story-6-8-operator-handoff.md) · [Timesheets launch register](../../../../../references/Hexalith.Timesheets/docs/launch-readiness.md)
