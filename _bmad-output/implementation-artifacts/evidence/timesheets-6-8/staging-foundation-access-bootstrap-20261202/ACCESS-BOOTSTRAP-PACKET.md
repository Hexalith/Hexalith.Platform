# Timesheets Story 6.8 — First-Stage `access-bootstrap` Packet (Sole-Operator Candidate)

**Status: `BLOCKED_NOT_FOR_EXECUTION`.** `approvalGranted=false`, `liveAcceptance=false`, `firstStageManifestRendered=false`, `clusterContactPerformed=false`.

This offline preparation packet continues the [December 1 reconciliation](../staging-foundation-reconciliation-20261201/RECONCILIATION.md), [scope and sole-operator authorization](../staging-foundation-reconciliation-20261201/SCOPE-APPROVAL.md), and [December 1 sole-operator prep](../staging-foundation-sole-operator-prep-20261201/provenance.json) for the four approved Stage 1 (`access-bootstrap`) RBAC objects in `00-access-cluster.yaml`.

- **No cluster contact or mutation occurred.** All checks ran strictly offline.
- **No additional inputs among the 39 missing substantive fields** could be filled from existing repository evidence without improperly promoting raw inventory observations or unqualified defaults.
- **Candidate `assess` and `render` both exited 2.** `render` created no output directory, so no `00-access-cluster.yaml` manifest or `planSha256` exists to bind yet.
- **Timesheets Story 6.8 remains open** (`backlog` in Timesheets sprint tracking, launch decision `FAIL`) until deployed qualification and EventStore production catalog/delivery evidence pass. Platform Story 4.14 remains `in-progress`.

---

## 1. Bound Provenance and Integrity Checks

All prior checksum ledgers (`staging-foundation-20261201`, `staging-foundation-continuation-20261201`, `staging-foundation-reconciliation-20261201`, and `staging-foundation-sole-operator-prep-20261201`), all six Story 4.15 historical foundation pins (`eng/staging-secrets/source-evidence.json`), and all five dependency source files (`4.1`, `4.2`, `4.3`, `4.27`, `4.28`) verified cleanly offline at current Platform HEAD.

| Artifact | Path / Identity | SHA-256 |
| --- | --- | --- |
| Platform HEAD | `d7df5ae2dd226378a91d9f46ad83bc1bbeb3402d` | — |
| Candidate renderer | `eng/staging-foundation/candidate.py` | `f8cae2e0fdfc336e2ee13e8ccfddc04143814fc5bd740fd22cd8f52e18d72133` |
| Continuation design | `eng/staging-foundation/CONTINUATION-PACKAGE.md` | `3a66c33c67ae5867491685917e1fe5cfa40d2de9863eddebe2d171d8636fcb38` |
| Sole-operator spec | `_bmad-output/implementation-artifacts/spec-staging-foundation-sole-operator.md` | `758c546e31f920c3d1adaf24a236d8dcbfc73266f915439287148bb8670e3be8` |
| Dec 1 reconciliation | `.../staging-foundation-reconciliation-20261201/RECONCILIATION.md` | `162a2dc2fb5924029e6e830d863703603b8de1704667a6293d7e0ccdd2de991c` |
| Scope & sole-operator authorization | `.../staging-foundation-reconciliation-20261201/SCOPE-APPROVAL.md` | `1b95f0337624ca279e50540a2adc708eb26d4118ffe8dc681c98066c9260006f` |
| Sole-operator prep provenance | `.../staging-foundation-sole-operator-prep-20261201/provenance.json` | `66b3b0e2fda6ca7ea25790d56242c1f836f9adb8377e1f859177936c46a75e0c` |
| Prior target observation (expired `2026-12-01T22:48:57Z`) | `.../staging-foundation-sole-operator-prep-20261201/target-observation.json` | `ec704587a41e335ded34e75b5370bd56b32f76e4161d07b3981eb393f3ce125c` |
| Carried-forward inputs | [candidate.sole-operator.inputs.json](candidate.sole-operator.inputs.json) | `294b15d0a9189d77f9ca8e7bff38a3b8660815f2d4010c67fa89e4530b5dd9d6` |
| At-observation assessment (39 refusals) | [candidate.sole-operator.assessment.at-observation.json](candidate.sole-operator.assessment.at-observation.json) | `7bba9446af2eb0bbc56173229c0c7eae27c4058512eb8a1678ceea4bc02724c4` |
| Live-clock assessment (40 refusals) | [candidate.sole-operator.assessment.live-clock.json](candidate.sole-operator.assessment.live-clock.json) | `ad26c263190b05d019481238ea49620e410c7ec7ec9efe37b6facf2f1fb870f9` |
| Render refusal transcript (exit 2, no dir) | [candidate.render-refusal.txt](candidate.render-refusal.txt) | `9428f99a103f2e6fa92f1b1c67b903f30edf5eb6ff6b895c454085a767bdf52c` |
| First-stage manifest (`00-access-cluster.yaml`) & `planSha256` | **Not rendered.** Blocked by the 39 missing substantive inputs and expired target window. | — |

---

## 2. Offline Evidence Audit Result

The sole-operator candidate already carries forward the approved design defaults (`sole-operator-off-host` custody mode, `openebs.io/local`, `hexalith-staging`, XFS `prjquota` defaults, `-1000`/`1000` priority values, `Calico`, `LimitRange`, `ResourceQuota`, `rbac.environmentConfigMaps: ["data-service-tls-contract"]`) plus the three offline-corroborated cluster observations:

- `storage.provisionerPrincipal`: `system:serviceaccount:kube-system:localpv-provisioner`
- `storage.binderPrincipal`: `system:serviceaccount:kube-system:persistent-volume-binder`
- `network.dns.resolverAddresses`: `["169.254.25.10"]`

An offline audit of all repository evidence (`_bmad-output/implementation-artifacts/evidence/epic-4/{4-0,4-1,4-2,4-3,4-14,4-26,4-27}/*`, `timesheets-6-8/*`, `eng/staging-foundation/`, `eng/staging-secrets/`, `eng/timesheets-deployment/`) confirmed **0 additional fields** among the 39 missing inputs can be filled offline. Existing inventory records were intentionally **not promoted**:

| Observed artifact in repo | Why it cannot fill a candidate input |
| --- | --- |
| `openebs-hostpath` & `openebs-hostpath-retain` sharing `/var/openebs/local` | Neither class is designated as `storage.productionStorageClassName` nor backed by a separate device/mount from staging. |
| `system-cluster-critical` (`2000000000`) & `system-node-critical` (`2000001000`) | System priorities are not the reserved `1000` production PriorityClass (`priority.productionClassName`). |
| Raw `node1` allocatable (`31600m` CPU, `127653983951` B memory, `959218776Ki` ephemeral; limits already at `62700m` / `198%` CPU and `84836Mi` / `69%` memory) | Raw node inventory is not an owner-approved staging reservation budget after system/production reservations and eviction headroom. |
| `jpiquot` SelfSubjectReview certificate (`fe031370...`) | Retained inventory credential scheduled for replacement in Story 4.28; not an approved stage Administrator, deploy, or observer principal. |
| Story 4.0 Scaleway recovery env files (`~/.config/hexalith-recovery/*.env`) and 2026-10-01 backup run | Story 4.0 bucket `hexalith-recovery-points` is not designated or rehearsed as the Story 4.14 staging LocalPV `storage.recoveryAuthority` or `storage.custodyEvidence`. |
| 2026-10-01 `storage-proof-summary.json` | Tested `openebs-hostpath*` before Kubernetes `v1.35.11`, without `hexalith-staging`, XFS `prjquota`, or `ValidatingAdmissionPolicy` provision/bind proof. |
| 2026-12-01 Calico production-kernel Kind VM replay | Isolated upgrade rehearsal in Kind; does not establish target-cluster staging-path bidirectional ingress/egress CNI qualification (`network.qualificationEvidence`) or DNS datapath qualification (`network.dns.qualificationEvidence`). |
| 13 cluster namespaced CRD groups & Timesheets chart kinds (`ConfigMap`, `Deployment`, `HTTPRoute`, `Service`) | Inventory observations only; require owner approval and digest-bound `rbac.inventoryEvidence`. |
| `docker.io/library/busybox@sha256:73aaf090...` in `llm/llm-healthz` | Unrelated zero-replica deployment in namespace `llm`; not a qualified non-root CNI probe image (`probe.image`, `probe.imageQualificationEvidence`). |

### Rerun `assess` and `render` Results

- **Replay at recorded observation time (`2026-12-01T22:33:57Z`)**: `offlineComplete: false`, **39** missing-input problems, byte-identical to `staging-foundation-sole-operator-prep-20261201/candidate.sole-operator.assessment.json`.
- **Live-clock CLI `candidate.py assess`**: exit `2`, `offlineComplete: false`, **40** problems (the same **39** substantive missing inputs **plus** `target.observedAt/expiresAt: stale/expired target attempt; fresh authorized observations required`, because `2026-12-01T22:48:57Z` has passed).
- **Live-clock CLI `candidate.py render`**: exit `2`, 40 refusal lines on stderr, **no output directory created**.

---

## 3. Exact First-Stage Scope: Four Approved RBAC Objects (`00-access-cluster.yaml`)

Approved for preparation by the user on 2026-12-01 ([SCOPE-APPROVAL.md](../staging-foundation-reconciliation-20261201/SCOPE-APPROVAL.md)).

- **Target coordinates (to be re-verified fresh before any live window):** context `jpiquot@local` (inventory baseline only; Administrator applies with approved stage credential), API `https://192.168.1.30:6443`, `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, CA SHA-256 `6d694314b130ce94db7648c3c677f94ca5c9be7137c0cc8f7e8dbc69c50f9379`.
- **Stage owner / installer:** `identities.administrator` (pending).
- **Common labels emitted on all 4 objects by `candidate.py`:**
  - `app.kubernetes.io/managed-by: hexalith-platform`
  - `hexalith.com/environment: staging`
  - `hexalith.com/layer: shared-infrastructure`

### Object 1 — `ClusterRole/staging-shared-deploy`

Exact rules emitted by `candidate.access_layer()`:

| `apiGroups` | `resources` | `resourceNames` | `verbs` |
| --- | --- | --- | --- |
| `[""]` | `["namespaces"]` | `["hexalith-staging", "hexalith-staging-data"]` | `["get", "update", "patch"]` |
| `[""]` | `["namespaces"]` | *(none — Kubernetes cannot scope `create` by name)* | `["create"]` |
| `["storage.k8s.io"]` | `["storageclasses"]` | `["hexalith-staging"]` | `["get", "update", "patch"]` |
| `["storage.k8s.io"]` | `["storageclasses"]` | *(none)* | `["create"]` |
| `["scheduling.k8s.io"]` | `["priorityclasses"]` | `["hexalith-staging"]` | `["get", "update", "patch"]` |
| `["scheduling.k8s.io"]` | `["priorityclasses"]` | *(none)* | `["create"]` |
| `["admissionregistration.k8s.io"]` | `["validatingadmissionpolicies", "validatingadmissionpolicybindings"]` | `["staging-pvc", "staging-pv", "staging-pod", "staging-owned-objects"]` | `["get", "update", "patch"]` |
| `["admissionregistration.k8s.io"]` | `["validatingadmissionpolicies", "validatingadmissionpolicybindings"]` | *(none)* | `["create"]` |

*Boundary caveat:* Cluster-scoped `create` cannot be restricted by `resourceNames` in Kubernetes RBAC. Keep the `sharedInfrastructure` credential fenced between Stage 1 (`00-access-cluster.yaml`) and Stage 2 (`10-admission.yaml`) qualification; native admission policies/bindings themselves remain governed by RBAC and exact-byte review (no native admission self-protection). No workload, Secret, wildcard, `delete`, `bind`, `escalate`, `impersonate`, or token-request verbs are granted.

### Object 2 — `ClusterRoleBinding/staging-shared-deploy`

- `roleRef`: `{ apiGroup: "rbac.authorization.k8s.io", kind: "ClusterRole", name: "staging-shared-deploy" }`
- `subjects`: `[{ apiGroup: "rbac.authorization.k8s.io", kind: "User", name: "<identities.sharedInfrastructure — PENDING>" }]`

### Object 3 — `ClusterRole/staging-verification-observer`

Exact rules emitted by `candidate.access_layer()`:

| `apiGroups` | `resources` | `verbs` |
| --- | --- | --- |
| `[""]` | `["namespaces", "persistentvolumes"]` | `["get", "list", "watch"]` |
| `["storage.k8s.io"]` | `["storageclasses"]` | `["get", "list", "watch"]` |
| `["scheduling.k8s.io"]` | `["priorityclasses"]` | `["get", "list", "watch"]` |
| `["admissionregistration.k8s.io"]` | `["validatingadmissionpolicies", "validatingadmissionpolicybindings"]` | `["get", "list", "watch"]` |
| `["rbac.authorization.k8s.io"]` | `["clusterroles", "clusterrolebindings"]` | `["get", "list", "watch"]` |
| `["authorization.k8s.io"]` | `["subjectaccessreviews"]` | `["create"]` |

*Boundary caveat:* Read-only cluster inspection plus `SubjectAccessReview` creation only. No Secret reads, no workload/object writes, no `impersonate`, no `bind`/`escalate`, no token requests.

### Object 4 — `ClusterRoleBinding/staging-verification-observer`

- `roleRef`: `{ apiGroup: "rbac.authorization.k8s.io", kind: "ClusterRole", name: "staging-verification-observer" }`
- `subjects`: `[{ apiGroup: "rbac.authorization.k8s.io", kind: "User", name: "<identities.observer — PENDING>" }]`

### Explicit Exclusions from Stage 1

Stage 1 installs **only** the four objects above. Excluded: staging namespaces (`hexalith-staging`, `hexalith-staging-data`), namespaced Roles/RoleBindings (`25-access-namespaced.yaml`), `ValidatingAdmissionPolicy`/`Binding` (`10-admission.yaml`), `StorageClass`/`PriorityClass` (`20-shared-infrastructure.yaml`), quotas/LimitRanges/NetworkPolicies/TLS ConfigMap (`30-environment-layer.yaml`), Gateway API Standard v1.6.1 CRDs and `safe-upgrades` policy, Secrets, storage volumes, workloads, and ingress. The `staging-application-deploy` Role remains unbound at every stage.

---

## 4. Exact Inputs Still Needed from the Sole Operator

Because `candidate.py` renders all five foundation manifests (`00-access-cluster.yaml` through `30-environment-layer.yaml`) and `build_plan()` atomically from one complete input file, **all 39 substantive inputs plus a fresh target observation window** must be supplied before `candidate.py assess` returns 0 and emits `00-access-cluster.yaml` and `planSha256`.

### Part A — Decisions & Receipts Directly Governing Stage 1 (`access-bootstrap`)

1. **Five distinct Kubernetes usernames** (Stage 1 binds `sharedInfrastructure` and `observer` and is applied by `administrator`; `environmentLayer` and `applicationDeploy` are validated for uniqueness by `candidate.py`):
   - `identities.administrator` (per Story 4.28: named one-year native client cert with unique CN, no `O` group, unowned `ClusterRoleBinding` — not legacy `jpiquot`)
   - `identities.sharedInfrastructure` (exact `User` for `ClusterRoleBinding/staging-shared-deploy`)
   - `identities.observer` (exact `User` for `ClusterRoleBinding/staging-verification-observer`)
   - `identities.environmentLayer` (distinct `User` for Stage 4/5)
   - `identities.applicationDeploy` (distinct `User` for denial matrix; Role stays unbound)
   *(Must all be distinct from each other and from `storage.provisionerPrincipal`, `storage.binderPrincipal`, and `storage.recoveryAuthority`; no whitespace, no `system:masters` or `system:anonymous`, no workload-namespace ServiceAccount.)*
2. **`identities.qualificationEvidence`** (`{path, sha256}`): Sanitized repository-relative receipt recording each distinct username, its public credential fingerprint, effective groups, inherited grants, and positive/negative authorization checks.
3. **Fresh `target` observation window (`target.observedAt` / `target.expiresAt` / `target.attemptId` / `target.identityEvidence`)**: Fresh TLS-verified read-only inventory within 15 minutes of `render`/`plan` (expiry `<= 1h` after `observedAt`), confirming API origin, CA SHA-256, `kube-system` UID, `kubectl` binary SHA-256/version, and absence of colliding first-stage objects.
4. **Administrator operational decisions for Stage 1 execution window** (outside the JSON schema):
   - Confirm whether Gateway API Standard v1.6.1 (`24d931f22abd8e40c973264319ead7cfa09d0fb7716b7ab1ee2ff174cb063a73`, 1,170,953 bytes) stays sequenced before Stage 1 or moves to its own later window.
   - Pre-approve the exact Stage 1 binding-withdrawal authority (UID + `resourceVersion` preconditions on `ClusterRoleBinding/staging-shared-deploy` and `staging-verification-observer`) in case immediate revocation is required during the Stage 1 window.
   - Pin the independent read-only verifier source, runtime, trigger inputs, and signer trust outside the apply job.

### Part B — Remaining Candidate Inputs Needed to Unblock `candidate.py render` and `plan`

#### B1. Decisions (values to choose and record — 23 fields beyond the 5 usernames above)

| Category | Exact JSON fields | Validation rules & what you need to decide |
| --- | --- | --- |
| **Storage classes, paths & devices (5)** | `storage.productionStorageClassName`, `storage.basePath`, `storage.productionBasePath`, `storage.backingDevice`, `storage.productionBackingDevice` | Designate non-staging production StorageClass name (`!= hexalith-staging`); choose canonical absolute non-root, non-overlapping staging vs. production mount paths and encrypted backing devices. |
| **Sole-operator storage custody (2)** | `storage.administrator`, `storage.recoveryAuthority` | Name the storage recovery Administrator (`storage.administrator`; may match `identities.administrator`) and the public off-host recovery principal (`storage.recoveryAuthority`; distinct from `storage.administrator` and all 7 Kubernetes principals, cannot start with `system:`). Leave `storage.deputy` omitted/null. |
| **Priority (1)** | `priority.productionClassName` | Exact reserved production PriorityClass name (`value: 1000`, `!= hexalith-staging`). |
| **RBAC resource inventories (2)** | `rbac.providerResources`, `rbac.applicationPackageResources` | Approve exact `[{apiGroup, resources}]` list for extra namespaced provider CRDs (or explicitly `[]`), and exact `[{apiGroup, resources}]` list for the unbound application Role (must include at least `apps/deployments`, `""/services`, `gateway.networking.k8s.io/httproutes`; cannot include forbidden/environment-Dapr kinds). |
| **DNS & data-service network peers (3)** | `network.dns.peers`, `network.dataServices`, `network.additionalFlows` | Exact narrow TCP/UDP 53 DNS peers (`/32` or `/128` `ipBlock` covering `169.254.25.10` and/or exact `namespaceSelector`+`podSelector`); complete list of reachable staging native-TLS data services (each with `name`, `podLabels`, `clientPodLabels`, `tlsPort`, `nativeTlsRequired: true`, `providerContractEvidence`, covering both Timesheets read-model Redis and EventStore catalog-authority Redis if reachable); explicit in-staging `additionalFlows` list (or `[]` with all 5 flow reviews). |
| **Network flow reviews (5)** | `network.flowReview.replication`, `network.flowReview.ha`, `network.flowReview.monitoring`, `network.flowReview.backup`, `network.flowReview.custody` | Explicit non-placeholder topology justification or non-applicability statement for each of the five categories. |
| **Staging capacity budget (4)** | `capacity.allocatableCpu`, `capacity.allocatableMemory`, `capacity.allocatableEphemeralStorage`, `capacity.stagingUsableStorage` | Staging capacity reserved *after* system/production reservations and eviction headroom: must satisfy `>= 16` CPU, `>= 32Gi` memory, `>= 16Gi` ephemeral storage, and `>= 100Gi` usable staging filesystem storage. |
| **CNI probe image (1)** | `probe.image` | Exact digest-pinned (`registry/repo@sha256:<64 hex>`) non-root probe image supporting `sh`, UTC `date +%s`, `timeout -s KILL`, `httpd -f`, `nc -z -w`. |

#### B2. Qualification & Rehearsal Evidence Receipts (10 additional `{path, sha256}` files beyond `identities.qualificationEvidence`)

Every evidence field must be a sanitized repository-relative regular file (no symlinks, no traversal) paired with its lowercase SHA-256:

1. `storage.compatibilityEvidence` — Exact Kubernetes `v1.35.11` / OpenEBS `4.4.0` / admission compatibility, XFS `prjquota` support and enforcement, and genuine staging provision (`localpv-provisioner`) and bind (`persistent-volume-binder`) request identity + PVC/PV linkage proof.
2. `storage.encryptionEvidence` — Node-level encryption-at-rest and key custody tied to the actual staging `backingDevice` and `basePath` mount.
3. `storage.custodyEvidence` — Pre-apply `sole-operator-off-host` qualification: source cluster & device, off-host recovery store, key/policy ID, `recoveryAuthority`, authentication boundary, retention & audit settings, plus isolated fenced-restore rehearsal (backup version, expected integrity baseline, restore result, and ordinary Administrator/node/deploy credential denial results).
4. `priority.productionEvidence` — Proof that `priority.productionClassName` is qualified at `1000`, distinct from staging, with expected admission/defaulting behavior.
5. `rbac.inventoryEvidence` — Owner sign-off of complete namespaced resource scope and ownership (`rbac.environmentConfigMaps`, `rbac.providerResources`, `rbac.applicationPackageResources`).
6. `network.qualificationEvidence` — Target-cluster Calico bidirectional ingress and egress enforcement proof with positive controls on effective policy composition.
7. `network.dns.qualificationEvidence` — Staging Pod effective resolver observation and verified TCP/UDP 53 reachability/restrictions across NodeLocalDNS `hostNetwork: true` and any translation.
8. `network.flowReviewEvidence` — Owner sign-off of all five `network.flowReview.*` categories and links to separately owned policy bytes for out-of-scope flows (shared edge, Dapr control plane, private HTTPS proxy, Kubernetes API, OIDC/OAuth, EventStore).
9. `capacity.compositionEvidence` — Node placement and capacity budget calculation after system/production reservations (accounting for current `node1` allocations), eviction headroom, and usable staging storage reserve.
10. `probe.imageQualificationEvidence` — Qualification receipt for `probe.image` verifying non-root `sh`, UTC `date +%s`, `timeout -s KILL`, `httpd -f`, `nc -z -w`, `fsGroup=65532` scratch permissions, and deadline exit behavior.

*(Plus per-entry `providerContractEvidence` `{path, sha256}` inside each object of `network.dataServices`.)*

### Part C — Operational Dependency Gates (Outside Offline Renderer)

| Dependency | Current status in repo | Still needed before live namespace/foundation progression |
| --- | --- | --- |
| **Story 4.1** | `in-progress` (Hop 1 signed; Dec 1 Calico matching-kernel replay passed in isolated Kind VM) | Signed production Calico release & postflight, separate Velero approval & postflight, OpenEBS compatibility, refreshed recovery & preflight, signed V3/Hop 2 gate, Hop 2 closeout, signed overall `upgrade-result.json`. |
| **Story 4.2** | `done` (credited within recorded scope) | Re-bind to current approval target and fresh recovery/access window. |
| **Story 4.3** | `in-progress` (`same-host-rootless` design approved; static workflow checks recorded) | Signed `runner-relocation-result.json` with live job matrix & in-job isolation, cutover, revocation, source removal, secure erasure, and provider residual proof. |
| **Story 4.27** | `done` (credited within recorded scope; archived recovery window expired) | Re-bind to current approval target and fresh recovery window. |
| **Story 4.28** | `backlog` (requires accepted 4.1) | Accepted private Rancher install/import, artifact signature/SBOM verification, local-admin/MFA decision, named one-year native Administrator certificate transition (replacing `jpiquot`), retained-authority removal, workload preservation, and fenced restore proof. |

---

## 5. Stage 1 Verification, Readback, and Forward-Recovery Procedure (For a Later Approved Window)

Once all 39 inputs and a fresh target window are supplied and `candidate.py assess`, `render`, and `plan` all exit `0`:

1. **Freeze digests offline**: Record and review exact SHA-256 and byte length of `00-access-cluster.yaml`, all five rendered manifests, `candidate.sole-operator.inputs.json`, and `planSha256`. Verify all four objects, every rule, and both binding subjects (`sharedInfrastructure`, `observer`) match Section 3 exactly. Qualify the RBAC rules in isolated matching Kubernetes (`v1.35.11` or post-4.1 version), accounting for inherited/group grants.
2. **Pre-apply checks & strict dry-run**: Immediately before dry-run/apply, re-verify API origin/SAN, CA SHA-256, `kube-system` UID, `kubectl` digest/version, attempt expiry, absence of colliding `staging-shared-deploy` / `staging-verification-observer` objects, current recovery point, and the Administrator's approved stage credential (`SelfSubjectReview` + public cert fingerprint). Run strict `--dry-run=server` on `00-access-cluster.yaml` only. Stop on any conflict, drift, or mismatch.
3. **Authorized apply & independent readback**: After explicit signed Stage 1 approval, apply exact reviewed bytes of `00-access-cluster.yaml`. Read back through the pinned independent read-only verifier: four object UIDs, labels, rules, `roleRef`s, `subjects`, and field ownership; `SubjectAccessReview` positive checks for `sharedInfrastructure` and `observer`; negative checks proving `observer` lacks workload writes, Secret reads, and impersonation, and confirming `environmentLayer` and `applicationDeploy` have no grants; absence of staging namespaces and workload bindings. Keep `sharedInfrastructure` credentials fenced until Stage 2 (`10-admission.yaml`) qualification.
4. **Failure & pre-approved binding withdrawal**: On partial apply or drift, stop before Stage 2 (`10-admission.yaml`), keep `sharedInfrastructure` fenced, preserve object UIDs, `resourceVersion`s, rules, subjects, field ownership, and diagnostics. Converge forward with the exact reviewed bytes after a fresh dry-run, or — if immediate revocation is needed — execute the pre-approved UID + `resourceVersion`-preconditioned binding withdrawal for the affected `ClusterRoleBinding`(s) and verify loss of effective permission (including inherited paths).

---

## 6. Offline Reproduction Commands

```sh
packet=_bmad-output/implementation-artifacts/evidence/timesheets-6-8/staging-foundation-access-bootstrap-20261202
(cd "$packet" && sha256sum -c SHA256SUMS)
python3 -B -m unittest discover -s eng/staging-foundation
python3 -B -m unittest discover -s eng/staging-secrets
python3 -B eng/staging-foundation/candidate.py assess --inputs "$packet/candidate.sole-operator.inputs.json"
# Exits 2 (40 refusals: 39 missing inputs + expired target window)
```

---

## 7. Story Status Preservation

- **Timesheets Story 6.8 (`6-8-qualify-the-deployed-project-workflow`)**: Remains **open** (`backlog` in `references/Hexalith.Timesheets/_bmad-output/implementation-artifacts/sprint-status.yaml`; overall launch decision `FAIL` in `references/Hexalith.Timesheets/docs/launch-readiness.md`) until the approved staging deployment passes full Project workflow qualification and EventStore production catalog/delivery evidence is recorded.
- **Platform Story 4.14**: Remains **`in-progress`**.
