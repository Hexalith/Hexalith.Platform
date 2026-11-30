---
status: proposed
story: '4.1'
created: '2026-11-30'
supersedes_historical_proposal: 'eng/kubernetes-upgrade/MAINTENANCE.md'
historical_proposal_sha256: '834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5'
bound_story_427_acceptance_sha256: '4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1'
bound_retirement_procedure_sha256: 'ac8c59c48066af88c486eb20d093f37537f9fe2278c43f7ccfc8e018091c8c93'
maintenance_window_amendment: '_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261129t160215z-maintenance-window-amendment.json'
procedure_approved: false
mutation_authorized: false
---

# Post-retirement node1 two-hop Kubernetes upgrade and recovery procedure (v2)

This successor procedure supersedes the historical unapproved proposal in [MAINTENANCE.md](MAINTENANCE.md) (`SHA-256: 834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5`), which remains preserved byte-for-byte. It is derived from the **2026-11-30 post-retirement live cluster census** taken after Story 4.27's cryptographically verified KubeSphere retirement (`s427-accept-20261130t1623z/result.json`, `SHA-256: 4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1`).

This document is a **proposed procedure for Administrator review and exact SHA-256 approval**. It does not open a mutation gate, authorize package/binary changes, or substitute for fresh signed operational proofs.

## Current window, roles, and hard blockers

- **Maintenance window:** Immediate start (`2026-11-29T16:02:15Z`) through **2026-12-31 Europe/Paris** (exclusive end `2026-12-31T23:00:00Z`), recorded in `20261129t160215z-maintenance-window-amendment.json`.
- **Accountable roles:** Administrator (`jpiquot@itaneo.com`, key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) is incident commander, recovery owner, and workload owner for Keycloak, OpenBao, Memories, Forgejo, and Forgejo runner.
- **Hard blockers keeping the Hop 1 mutation gate closed as of 2026-11-30T16:36Z:**
  1. **Expired Story 4.0 backup gate:** Run `20261129t163256z` had `backup-gate.json` `expiresAt = 2026-11-30T16:33:07Z` (and policy window `exclusiveEnd = 2026-11-30T16:00:00Z`). A fresh signed Story 4.0 backup/isolated-restore/validation run with independent validator S3 readback is required before Hop 1.
  2. **Exact procedure and extended outage scope approval:** Administrator must approve this exact `MAINTENANCE-V2.md` SHA-256, the full post-retirement outage scope below (including `ext-secrets-1-isolated`, Zot registries, Stalwart, and the Traefik relay), and the stop/recovery decisions.
  3. **Live Hop 1 kubeadm preflight and host cgroup v2 check:** Must execute read-only `kubeadm upgrade plan` with the checksummed standalone target `v1.35.x` binary, confirm `node1` runs cgroup v2 (`cgroup2fs`, required by Kubernetes 1.35 KEP-5573), and pre-pull target control-plane images.
  4. **Fresh pre-hop disposable storage probes:** Must pass provision/write/read/delete and provider-directory absence checks on both `openebs-hostpath` and `openebs-hostpath-retain` immediately before Hop 1.
  5. **Forgejo consistency disposition and authenticated smoke expectations:** Administrator must record the disposition for Forgejo's previously observed five orphaned database objects and approve concrete authenticated pre/post smoke criteria for all protected and additional workloads.
  6. **Administrator-signed `hop-gate-1.34-to-1.35.json`:** No quiesce, cordon, drain, binary replacement, or `kubeadm upgrade apply` may occur without a fresh signed-open per-hop gate.

## Two-hop target plan (sequential, no automatic chaining)

Source cluster (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `node1` UID `46d8d528-420d-4501-a6d8-12680d8a6ac6`):
- Observed live Kubernetes API/kubelet/kube-proxy: **`v1.34.9`** (1.34 reached EOL on `2026-10-27`)
- Host OS/kernel/runtime: Ubuntu 24.04.3 LTS, kernel `7.0.0-34-generic`, **`containerd://2.3.3`** (already containerd 2.x; compatible with both 1.35 and 1.36)
- Kubeadm config: `kubeadm.k8s.io/v1beta4`, external etcd `https://192.168.1.30:2379` (etcd `3.6.5`), `kubelet-config` `cgroupDriver: systemd`
- Node binaries: Manually installed binaries (no Kubernetes dpkg packages/apt repo); follow the effective systemd executable paths verified from the private node inventory.

| Hop | Source | Current patch observed (`2026-11-30`) | Official `linux/amd64` SHA-256 (refresh immediately before hop) | Infrastructure readiness |
| --- | --- | --- | --- | --- |
| **Hop 1** | `v1.34.9` | **`v1.35.11`** | `kubeadm`: `7071b814f9badee75b99482fbd75e6c79aa06a9a3013339660337a490eb4b98e`<br>`kubelet`: `17f0007724a6c3b1866a66483dd4e8f7e60199601ff346c7b0ce3923d1aaf4a2`<br>`kubectl`: `eeddea383a302f9a633a292af1d886054c7cf152fb407f827f12bfe286dc46d6` | All installed infrastructure components are within their supported Kubernetes 1.35 matrices. Zero KubeSphere runtime pods or blocking webhooks remain. |
| **Hop 2** | Accepted `1.35.x` | **`v1.36.7`** | `kubeadm`: `ebecea5fe2db2efc6ccd17f590d158bad5d4e81d597e0f04542f6c43b72b624e`<br>`kubelet`: `549ae8c93ab608130176f109015757602c409e84e86dc40c1ef3c13a8f29b97f`<br>`kubectl`: `b08f96b43904747897fe569b3c51056b00ddfc67847f6db1bf9fe0c9583a2d26` | **BLOCKED until post-Hop-1 component upgrades:** Calico `v3.31.3` supports `1.32–1.35` only (`<1.36`) and MUST be upgraded to `v3.32+`/`v3.33+`; Velero `v1.18.1` certifies `1.33–1.35` and MUST be upgraded to `v1.19+` (or vendor-verified); verify OpenEBS LocalPV `4.4.0` vs `4.6+` on 1.36. |

> **Rancher 2.15 alignment:** Rancher 2.15 supports imported Kubernetes `1.34`, `1.35`, and `1.36` (not `1.37`). Completing Hop 1 already moves the cluster onto a supported Kubernetes minor (`1.35.x`) compatible with Rancher 2.15; Hop 2 (`1.36.x`) runs ONLY after Hop 1 is accepted, Calico/Velero upgrades pass, fresh post-Hop-1 backups/etcd/node recovery are verified, and a separate signed `hop-gate-1.35-to-1.36.json` is opened.

## Post-retirement compatibility and admission summary (2026-11-30 census)

- **Deprecated/removed Kubernetes APIs:**
  - Zero live resources use deprecated/removed builtin Kubernetes APIs for 1.35 or 1.36.
  - Zero `gitRepo` volumes (removed in 1.36) across all Pods, Deployments, StatefulSets, and DaemonSets.
  - Zero Services using `.spec.externalIPs` (deprecated in 1.36).
  - All 137 CRDs are `apiextensions.k8s.io/v1` with single, served `storedVersions`.
  - All 7 Helm releases emit GA `v1` Kubernetes APIs only (plus `dapr.io/v1alpha1 Configuration`).
  - `kube-proxy` runs `mode: ipvs`: deprecated in 1.35 (logs startup warning; functional through 1.35/1.36; planned default-off 1.40 / removal 1.43). Plan future migration to `nftables` outside this outage.
  - Pod Security `latest` enforcement applies to `openbao` (`restricted`) and `ext-secrets-1-isolated` (`restricted`) plus `calico-system` (`privileged`); `keycloak`, `registry-distribution`, and `registry-private` pin `v1.34`. Re-verify pod creation/admission in `openbao` and `ext-secrets-1-isolated` against target 1.35/1.36 `restricted` rules.
- **Installed component matrix:**
  - **Calico `v3.31.3` / Tigera Operator `v1.40.3`**: 1.35 ✅ (`1.32–1.35`); 1.36 ❌ (upgrade to `v3.32+`/`v3.33+` before Hop 2).
  - **CoreDNS `v1.12.1` (kubeadm-managed) & NodeLocalDNS `1.26.4`**: 1.35 ✅; 1.36 ✅ (refresh target kubeadm CoreDNS image identity per hop).
  - **kube-proxy `v1.34.9` (kubeadm-managed)**: upgraded with each hop (`v1.35.11` / `v1.36.7`); IPVS warning expected and non-blocking.
  - **OpenEBS LocalPV `4.4.0`**: 1.35 ✅; 1.36 ⚠️ (verify 4.4.0 vs 4.6+ before Hop 2; hostpath local provisioner, no CSI driver).
  - **CloudNativePG `1.30.0` + Barman Cloud `v0.15.0`**: 1.35 ✅; 1.36 ✅ (`1.34–1.36`).
  - **Dapr `1.19.2`**: 1.35 ✅; 1.36 ✅ (follows Kubernetes version skew policy; note `ext-secrets-1-isolated/eventstore` and `tenants` currently run `daprd:1.18.1` sidecars — record and monitor restart cleanly).
  - **Traefik `v3.7.6` (chart `41.0.2`) & relay `v3.7.13`**: 1.35 ✅; 1.36 ✅.
  - **cert-manager `v1.21.2`**: 1.35 ✅; 1.36 ✅ (`1.33–1.36`).
  - **Velero `v1.18.1` (chart `12.1.0`)**: 1.35 ✅ (`1.33–1.35`); 1.36 ⚠️ (upgrade to `v1.19+` before Hop 2).
  - **metrics-server `v0.9.0`**: 1.35 ✅; 1.36 ✅ (`1.34+`).
  - **KubeSphere**: **Retired** (`0` runtime pods, `0` KubeSphere webhooks, `0` KubeSphere APIServices; inert archive CRDs/Secrets and 4 `jpiquot` active-authority objects retained for Story 4.28 with `reviewDate: 2026-12-31`).
- **Remaining admission and aggregation map (5 webhooks + 1 CRD conversion + 2 APIServices):**
  1. `ValidatingWebhookConfiguration/cert-manager-webhook` (`Fail`, `v1`, `cert-manager.io` / `acme.cert-manager.io`) — does not intercept kubeadm writes.
  2. `MutatingWebhookConfiguration/cert-manager-webhook` (`Fail`, `v1`, `cert-manager.io/certificaterequests`) — does not intercept kubeadm writes.
  3. `ValidatingWebhookConfiguration/cnpg-validating-webhook-configuration` (`Fail`, `v1`, `postgresql.cnpg.io`) — does not intercept kubeadm writes.
  4. `MutatingWebhookConfiguration/cnpg-mutating-webhook-configuration` (`Fail`, `v1`, `postgresql.cnpg.io`) — does not intercept kubeadm writes.
  5. `MutatingWebhookConfiguration/dapr-sidecar-injector` (`Ignore`, `v1`/`v1beta1`, `""/pods CREATE`) — `failurePolicy: Ignore`, cannot block kubeadm static/control-plane or infrastructure Pod creation when stopped.
  6. CRD conversion webhook: `subscriptions.dapr.io` (`dapr-system/dapr-webhook:443/convert`) — scoped only to `subscriptions.dapr.io`.
  7. Non-local APIServices: `v1beta1.metrics.k8s.io` (`kube-system/metrics-server`) and `v3.projectcalico.org` (`calico-system/calico-api`) — both `Available: True`.

## Complete post-retirement outage scope (to approve)

All non-DaemonSet workloads on `node1` share one outage domain. Approval of this procedure covers interruption, UID-bound scaling/hibernation, and restoration of all groups below (exact UIDs/replicas verified at 2026-11-30T16:36Z and re-checked immediately before each hop):

1. **Five core protected workloads:**
   - `keycloak`: `Cluster/keycloak-postgres` (2 instances, PostgreSQL 15.15, declarative hibernation), `Deployment/keycloak` (2 replicas); preserve `Deployment/postgres` at `0`.
   - `openbao`: `StatefulSet/hexalith-keys` (3 replicas, OpenBao `2.6.2`).
   - `hexalith-memories`: `Deployment/memories-mcp` (2), `Deployment/memories` (2), `Deployment/memories-access-telemetry` (1), `StatefulSet/redis-stack` (1), `StatefulSet/falkordb` (1), `StatefulSet/access-telemetry-postgresql` (1); preserve `Deployment/memories-access-telemetry-clock` at `0`.
   - `forgejo`: `Deployment/forgejo` (1, Forgejo `16.0.5`).
   - `forgejo-runner`: `Deployment/forgejo-runner` (1).
2. **Additional live application workloads on `node1` (must be covered by outage approval):**
   - `ext-secrets-1-isolated`: Deployments `eventstore` (1), `ext-secrets-1-custody` (1), `inventory` (1), `registry-idp` (1), `tenants` (1); StatefulSets `ext-secrets-1-hmac-authority` (1), `registry-idp-db` (1), `registry-state` (1).
   - `registry-distribution/Deployment/distribution-registry` (1) and `registry-private/Deployment/private-registry` (1).
   - `stalwart/Deployment/stalwart` (1).
   - `traefik/Deployment/hexalith-tache-ai-relay` (1).
3. **Zero-replica workloads preserved at `0` (never start during upgrade):**
   - `hexalith-memories/Deployment/memories-access-telemetry-clock`, `keycloak/Deployment/postgres`, `llm/Deployment/{envoy-gateway, llm-healthz, ollama}`.
4. **Infrastructure controllers (quiesced cleanly in dependency order after apps/DBs, recovered before uncordon where required):**
   - `velero/Deployment/velero` (1)
   - `dapr-system`: Deployments `dapr-operator` (3), `dapr-sentry` (3), `dapr-sidecar-injector` (3); StatefulSets `dapr-placement-server` (3), `dapr-scheduler-server` (3)
   - `cnpg-system`: Deployments `cnpg-controller-manager` (1), `barman-cloud` (1) — **stop ONLY AFTER `keycloak-postgres` reaches `Hibernated`**
   - `cert-manager`: Deployments `cert-manager` (1), `cert-manager-cainjector` (1), `cert-manager-webhook` (1)
   - `tigera-operator/Deployment/tigera-operator` (1) — **stop BEFORE `calico-system/*` Deployments so it does not recreate them**
   - `calico-system`: Deployments `calico-apiserver` (2), `calico-kube-controllers` (1), `calico-typha` (1), `goldmane` (1), `whisker` (1)
   - `kube-system`: Deployments `coredns` (2), `localpv-provisioner` (1), `metrics-server` (1)
5. **Three CronJobs suspended before quiesce and restored to original `suspend: false` only after dependencies recover:**
   - `openbao/CronJob/openbao-raft-snapshot` (`30 0 * * *`)
   - `hexalith-memories/CronJob/postgresql-tls-reloader` (`23 * * * *`)
   - `stalwart/CronJob/stalwart-tls-reloader` (`17 * * * *`)
6. **Approved drain exceptions (control-plane static pods + exact 5 DaemonSets ONLY):**
   - Static mirror pods: `kube-system/kube-apiserver-node1`, `kube-system/kube-controller-manager-node1`, `kube-system/kube-scheduler-node1`.
   - DaemonSets: `calico-system/calico-node` (`d07c4be0-ba5d-408c-8628-7b9ec39b8a22`), `kube-system/kube-proxy` (`65843d45-8228-403b-aa56-bd1a0592d484`), `kube-system/nodelocaldns` (`874acc3b-b776-4995-8447-10f8d63f16ef`), `traefik/traefik` (`ed2da1ec-13a1-4b4e-b941-35bfb06597dc`), `velero/node-agent` (`5659019b-006f-4469-9d6a-cde6a5326221`).
7. **Storage and PDB preservation:**
   - All **30 Bound PVCs** (`19` on `openebs-hostpath-retain`, `11` on `openebs-hostpath`) retain identical UIDs, PV bindings, and reclaim policies. Never modify, unbind, or replace a workload PVC.
   - All **11 PodDisruptionBudgets** are respected by scaling/hibernating their target workloads cleanly before `kubectl drain`. Never pass `--disable-eviction`, `--force`, or `--delete-emptydir-data`.

## Per-hop execution sequence (gated by signed-open `hop-gate-<from>-to-<to>.json`)

### Phase 0 — Pre-hop verification and approval (no mutation)

1. Verify the signed-open `hop-gate-<from>-to-<to>.json` binds:
   - Fresh, unexpired Story 4.0 `backup-gate.json`, 3 restore proofs, and final `validation/validation.json` (8/8 verified SSH signatures, independent S3 validator readback, matching input/gate/manifest/policy/recoveryId hashes).
   - Accepted Story 4.27 retirement (`4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1`) and fresh independent private native access.
   - Fresh external-etcd recovery point, fenced isolated restore (matching revision/key-count/hash/canaries + signed cleanup), and matching 128-file encrypted node recovery bundle with verified independent S3 readback (for Hop 1, Story 4.27's post-retirement postflight bundle expires earliest at `2026-12-01T16:00:00Z` across acceptance/health/console-denial, with etcd/node recovery artifacts expiring at `2026-12-01T16:21:00Z`; refresh if expired or after Hop 1).
   - Fresh live `kubeadm upgrade plan` using checksummed standalone target `kubeadm`, host cgroup v2 check, pre-pulled verified target images, Pod Security `restricted`/`latest` admission verification for `openbao` and `ext-secrets-1-isolated`, pre-hop recording of `ext-secrets-1-isolated` `daprd:1.18.1` sidecars against the `1.19.2` control plane, and cleared compatibility matrix (including Calico `>=3.32` & Velero `>=1.19` before Hop 2).
   - Fresh pre-hop disposable storage probes on `openebs-hostpath` and `openebs-hostpath-retain` (including explicit Retain PV cleanup and hostpath directory absence).
   - Exact Administrator approval of this `MAINTENANCE-V2.md` SHA-256, outage scope, Forgejo 5-orphaned-object disposition, and authenticated pre/post smoke expectations.
   - Fresh UID/resourceVersion/replica/PVC census recorded in private encrypted custody (`pre-upgrade-health.json`).
2. Any missing, stale, unsigned, failed, or drifted check closes the gate immediately.

### Phase 1 — Ordered quiesce to terminal state

1. Administrator announces interactive, Git push, registry write, CI dispatch, mail/relay, and EventStore publisher freeze in the incident channel.
2. Suspend the 3 CronJobs (`openbao-raft-snapshot`, `postgresql-tls-reloader`, `stalwart-tls-reloader`) and verify zero active Jobs across all namespaces (including Velero kopia maintenance jobs and Forgejo runner jobs). Scale `forgejo-runner/Deployment/forgejo-runner` to `0` only after active jobs are terminal.
3. Quiesce **Memories** under the approved quiescence playbook (`61a7766e4d21a411a02f12edf38cc662d1950b54036a7dc3c09ddc7623ca20d5`): scale `memories-mcp` (`2 -> 0`) and `memories-access-telemetry` (`1 -> 0`), verify zero EventStore publisher pods across all namespaces (first scaling `ext-secrets-1-isolated` Deployments `eventstore`, `tenants`, `inventory`, `ext-secrets-1-custody`, `registry-idp` to `0`), verify two clean Memories drain samples >= 60 s apart (`activeWorkflows == 0`, zero pending/lag, unchanged stream), then scale `memories` (`2 -> 0`).
4. Scale `keycloak/Deployment/keycloak` (`2 -> 0`), `forgejo/Deployment/forgejo` (`1 -> 0`), `registry-distribution/Deployment/distribution-registry` (`1 -> 0`), `registry-private/Deployment/private-registry` (`1 -> 0`), `stalwart/Deployment/stalwart` (`1 -> 0`), and `traefik/Deployment/hexalith-tache-ai-relay` (`1 -> 0`).
5. **Hibernate CNPG while `cnpg-controller-manager` is still running:**
   ```bash
   kubectl --context=jpiquot@local -n keycloak annotate clusters.postgresql.cnpg.io keycloak-postgres --overwrite cnpg.io/hibernation=on
   ```
   Wait for condition `cnpg.io/hibernation=True` (`Hibernated`), zero `keycloak-postgres-*` pods, and unchanged PVC UIDs (`keycloak-postgres-1`, `keycloak-postgres-2`). Never scale `spec.instances` to `0`.
6. Perform bounded persistence checks and scale down stateful data stores: `hexalith-memories` (`redis-stack`, `falkordb`, `access-telemetry-postgresql`), `ext-secrets-1-isolated` (`ext-secrets-1-hmac-authority`, `registry-idp-db`, `registry-state`), and `openbao/StatefulSet/hexalith-keys` (recording pre-stop healthy/unsealed raft status and commit/applied index without secret values).
7. Stop infrastructure controllers in dependency order:
   - `velero/Deployment/velero` (`1 -> 0`)
   - `dapr-system` Deployments (`dapr-operator`, `dapr-sentry`, `dapr-sidecar-injector`) then StatefulSets (`dapr-placement-server`, `dapr-scheduler-server`)
   - `cnpg-system` (`cnpg-controller-manager`, `barman-cloud`)
   - `cert-manager` (`cert-manager`, `cert-manager-cainjector`, `cert-manager-webhook`)
   - `tigera-operator/Deployment/tigera-operator` (`1 -> 0`) **first**, then `calico-system` Deployments (`calico-apiserver`, `calico-kube-controllers`, `calico-typha`, `goldmane`, `whisker`)
   - `kube-system` Deployments (`metrics-server`, `localpv-provisioner`, `coredns`)
8. Verify zero unexpected running non-DaemonSet/non-static pods remain and record terminal quiesce in this hop's `maintenance-transition.json` entry.

### Phase 2 — Cordon, drain, and sequential kubeadm upgrade

1. Cordon `node1` and independently observe `spec.unschedulable=true`.
2. Drain `node1` with `--ignore-daemonsets` ONLY (no `--force`, no `--disable-eviction`, no `--delete-emptydir-data`), verifying terminal exit `0` and that ONLY the 3 static control-plane pods and 5 exact approved DaemonSets remain. Record command, exit code, and timestamps in `maintenance-transition.json`.
3. Follow the official target-minor kubeadm upgrade guide (`v1-35.docs.kubernetes.io` for Hop 1; `v1-36.docs.kubernetes.io` for Hop 2):
   - Replace effective `kubeadm` binary with the freshly SHA-256-verified target binary; run `kubeadm upgrade plan` and verify zero errors (never pass `--ignore-preflight-errors`).
   - Run `kubeadm upgrade apply v1.35.11` (or freshly resolved current patch for that hop); record exact command, tool version, exit code, and resulting static-pod/CoreDNS/kube-proxy versions in `minor-hop-<from>-to-<to>.json`.
   - Replace effective `kubelet` and `kubectl` binaries with the freshly SHA-256-verified target binaries; run `systemctl daemon-reload && systemctl restart kubelet`.
   - Verify `kube-apiserver`, `kube-controller-manager`, `kube-scheduler`, `kubelet`, `kube-proxy`, and `kubectl` versions and version-skew compliance.

### Phase 3 — Cordoned pre-uncordon verification gate

1. Keep `node1` cordoned (`spec.unschedulable=true`) and applications quiesced.
2. Keep `tigera-operator/Deployment/tigera-operator` at `0` during cordoned verification so operator reconciliation does not strip temporary tolerations from `calico-system/*` Deployments. Add ONLY the `node.kubernetes.io/unschedulable:NoSchedule` toleration to the minimal infrastructure controller templates required for DNS/CNI/storage/admission verification, preserving all original tolerations, affinities, and security contexts, and scale them back up from `0` in dependency order:
   - `kube-system`: `coredns` (`0 -> 2`), `localpv-provisioner` (`0 -> 1`), `metrics-server` (`0 -> 1`)
   - `calico-system`: `calico-typha` (`0 -> 1`), `calico-kube-controllers` (`0 -> 1`), `calico-apiserver` (`0 -> 2`), `goldmane` (`0 -> 1`), `whisker` (`0 -> 1`)
   - `cert-manager`: `cert-manager` (`0 -> 1`), `cert-manager-cainjector` (`0 -> 1`), `cert-manager-webhook` (`0 -> 1`)
   - `cnpg-system`: `cnpg-controller-manager` (`0 -> 1`), `barman-cloud` (`0 -> 1`)
3. Require ALL pre-uncordon checks to pass:
   - API `/readyz` == `ok`, `node1` `Ready=True`, external etcd `https://192.168.1.30:2379` healthy.
   - CNI (`calico-node` + `calico-system/*`), CoreDNS, NodeLocalDNS, `metrics-server`, `localpv-provisioner`, `cert-manager`, `cnpg-system`, and both non-local APIServices (`Available=True`) healthy.
   - Cleared target API/deprecation scan and valid component version skew.
   - Fresh cordoned-node disposable storage probes (`openebs-hostpath` and `openebs-hostpath-retain`) using scheduler-managed pods (NOT `nodeName`, exercising `WaitForFirstConsumer`) with explicit `node.kubernetes.io/unschedulable:NoSchedule` toleration: provision, write, independent read, delete, and direct hostpath provider-directory absence proof (`dynamic-storage-proof.json` phase `after-hop-before-uncordon`).
4. **Stop immediately on any failure.** Never uncordon to hide a failed probe.

### Phase 4 — Uncordon and ordered service restoration

1. Uncordon `node1`, independently observe `spec.unschedulable=false`, and remove the temporary `unschedulable` tolerations from the infrastructure Deployments (restoring exact original templates).
2. Restore remaining infrastructure controllers in dependency order: `tigera-operator/Deployment/tigera-operator` (`0 -> 1`), `dapr-system` StatefulSets (`dapr-placement-server`, `dapr-scheduler-server`) then Deployments (`dapr-operator`, `dapr-sentry`, `dapr-sidecar-injector`), and `velero/Deployment/velero` (`0 -> 1`).
3. Restore protected data services and applications while keeping external intake frozen:
   - Remove `cnpg.io/hibernation` annotation on `keycloak/Cluster/keycloak-postgres` (restoring exact original annotation state); wait for 2/2 instances Ready and streaming replication healthy.
   - Restore `openbao/StatefulSet/hexalith-keys` (3/3), verifying Pod Security `restricted`/`latest` admission, all 3 voters initialized and unsealed via the approved static-seal/custodian path, and healthy raft quorum.
   - Restore `hexalith-memories` StatefulSets (`redis-stack`, `falkordb`, `access-telemetry-postgresql`) and verify persistence/census against the pre-outage baseline; then restore `keycloak/Deployment/keycloak` (2/2) and `hexalith-memories/Deployment/memories` (2/2) + `memories-access-telemetry` (1/1).
   - Complete Keycloak private OIDC/admin + public `auth.tache.ai/realms/tache` checks, OpenBao approved write/read/delete canary (no retained values), and Memories API persistence/telemetry/workflow/stream reconciliation BEFORE reopening callers and restoring `memories-mcp` (`0 -> 2`).
   - Restore `forgejo/Deployment/forgejo` (1/1), `registry-distribution` (1/1), `registry-private` (1/1), `stalwart` (1/1), `traefik/hexalith-tache-ai-relay` (1/1), `ext-secrets-1-isolated` StatefulSets then Deployments (verifying Pod Security `restricted`/`latest` admission and healthy startup of the `daprd:1.18.1` sidecars on `eventstore`/`tenants` and `1.19.2` sidecars on `inventory`/`ext-secrets-1-custody`/`ext-secrets-1-hmac-authority`), and `forgejo-runner` (1/1).
   - Restore original `suspend: false` on the 3 CronJobs ONLY after their dependencies are healthy. Keep all 5 intentionally zero-replica Deployments at `0`.
4. Verify all **30 PVC UIDs/bindings unchanged**, all pre/post authenticated workload smoke checks pass (Keycloak private OIDC/admin + public `auth.tache.ai/realms/tache` + denied `/realms/master`, OpenBao approved read/write/delete canary with zero retained values, Memories API/MCP `/ready` + persistence/telemetry + approved search expectation, Forgejo UI/API/consistency-compared-to-baseline + runner status, plus `ext-secrets-1-isolated`, Zot registries auth gate, Stalwart, relay), and record `post-upgrade-health.json`.
5. Release the intake freeze ONLY after all post-upgrade health checks pass.

### Phase 5 — Hop 1 acceptance and optional Hop 2 (`1.35.x → 1.36.x`)

- Record actual versions, command exits, and workload outcomes in `minor-hop-1.34-to-1.35.json`.
- **STOP HERE before any Hop 2 work.** To proceed to Hop 2 (`1.35.x → 1.36.x`):
  1. Complete and verify **Calico upgrade (`v3.31.3 → v3.32+/v3.33+`)** and **Velero upgrade (`v1.18.1 → v1.19+`)** (plus verify OpenEBS LocalPV 1.36 compatibility).
  2. Capture fresh post-Hop-1 signed Story 4.0 backup/isolated-restore/validation evidence with independent validator readback AND fresh post-Hop-1 external-etcd snapshot/isolated-restore + 128-file node recovery bundle.
  3. Refresh upstream `v1.36.x` binary/image identities, run live `kubeadm upgrade plan` for `v1.36.x`, run fresh pre-Hop-2 disposable storage probes, and obtain a **new Administrator-signed `hop-gate-1.35-to-1.36.json`**.
  4. Repeat Phases 1–4 for Hop 2 and record `minor-hop-1.35-to-1.36.json`, `post-upgrade-health.json`, and Administrator-signed `upgrade-result.json` + sanitized summary.

## Accountable stop and recovery decisions

- **No kubeadm downgrade and no live PVC replacement.** If any step fails during quiesce, drain, control-plane upgrade, kubelet restart, cordoned verification, or service restoration: **STOP immediately**, keep intake closed, preserve the node state and sanitized diagnostics, and escalate to the Administrator (recovery owner).
- **Control-plane / external-etcd recovery:** The verified post-retirement external-etcd snapshot (`rev=53566208`, S3 version `1796055660731686`) and 128-file node recovery bundle (`1796055686271932`) have been verified via independent S3 validator readback and isolated Docker restoration (`sourceAndTargetVisibleStateEqual=true`, `nativeHashkvEqual=true`, 9/9 PKI cert/key pairs matching). Full production OS reconstruction remains a disclosed conditional limitation, not an added Story 4.1 gate. Production etcd restoration requires fencing the old API writers/member first, restoring into a distinct directory with `etcdutl 3.6.5`, and confirming an approved Kubernetes watch-cache revision bump (`+1,000,000,000` with `--mark-compacted`, confirmed above all observed client revisions) before restarting Kubernetes control-plane components.
- **Workload data recovery:** If a protected application data store is corrupted, retain all source PVCs intact and recover only through the signed Story 4.0 backup artifacts into distinct quarantine targets with separately approved cutover.
