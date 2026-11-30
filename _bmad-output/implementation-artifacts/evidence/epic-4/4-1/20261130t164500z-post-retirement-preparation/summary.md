---
attempt_id: '20261130t164500z-post-retirement-preparation'
classification: 'sanitized post-retirement preparation and prerequisite audit; unsigned'
upgrade_gate: 'closed'
mutation_authorized: false
---

# Story 4.1 post-retirement preparation and compatibility checkpoint — 2026-11-30

**Story 4.1 remains `in-progress`; both hop gates remain closed.** No cluster mutation, drain, binary/package change, disposable storage probe, or Administrator signing occurred in this checkpoint.

## Cryptographic prerequisite verification (`verify_prerequisites.py`)

1. **Story 4.27 accepted retirement and post-retirement recovery handoff — PASSED:**
   - Verified all **8/8** `hexalith-retirement` SSH signatures against the pinned trust root (`jpiquot@itaneo.com`, `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`), including `s427-accept-20261130t1623z/result.json` (`4f3e49c841bd9d5fc48c7c461ee21f8afde680a782c4581fd497e23c668997c1`, `state: accepted`), `retirement-acceptance.json`, `native-access.json` (`directPrivateAccess: true`), `post-retirement-health.json`, `external-console-denial.json`, `external-etcd-recovery-point.json`, `external-etcd-isolated-restore.json`, and `node-recovery-bundle.json`.
   - Verified cross-hash integrity and current freshness (**earliest overall postflight expiry `2026-12-01T16:00:00Z`** across acceptance/health/console-denial; etcd/node recovery artifacts expire at `2026-12-01T16:21:00Z`) for post-retirement external etcd (`rev=53566208`, `2,238` keys, Scaleway S3 COMPLIANCE version `1796055660731686`), fenced isolated restore (`sourceAndTargetVisibleStateEqual=true`, `nativeHashkvEqual=true`, cleanup verified), and the 128-file node recovery bundle (S3 COMPLIANCE version `1796055686271932`, 9/9 PKI cert/key pairs matching).
2. **Story 4.0 backup/restore gate (`20261129t163256z`) — EXPIRED (CLOSED):**
   - Verified all **8/8** `hexalith-recovery` SSH signatures and exact `validation/validation.json` input, policy, manifest, gate, and recovery-ID bindings.
   - However, both `gate/backup-gate.json` (`expiresAt: 2026-11-30T16:33:07Z`) and `policy.maintenanceWindow.exclusiveEnd` (`2026-11-30T16:00:00Z`) are now in the past. A fresh signed Story 4.0 backup/isolated-restore/validation run with independent validator S3 readback is required before Hop 1.

## Read-only post-retirement live census & upstream targets

- Using checksummed `kubectl v1.34.12` (`90b7b9058ffeb5c10710bb1c73f541eaf426fb1b4e87df435db669de9a2564a2`) and `helm v3.22.0` with **zero Secret reads and zero mutations**:
  - Live cluster: Kubernetes **`v1.34.9`**, `node1` Ready and schedulable, Ubuntu 24.04.3 LTS, kernel `7.0.0-34-generic`, **`containerd://2.3.3`**, `kubeadm.k8s.io/v1beta4`, `kubelet` `cgroupDriver: systemd`, `kube-proxy` `mode: ipvs`.
  - Complete post-retirement inventory: 24 namespaces, 2 StorageClasses (`openebs-hostpath`, `openebs-hostpath-retain`), 38 Deployments, 9 StatefulSets, 5 DaemonSets, 3 CronJobs, 11 PodDisruptionBudgets, 30 Bound PVCs, 137 `apiextensions.k8s.io/v1` CRDs (0 non-v1, 0 multi-stored/unserved), 7 Helm releases (all GA `v1` Kubernetes APIs), **0 KubeSphere runtime pods**, **0 KubeSphere webhooks**, **5 remaining admission webhook configurations** + **1 CRD conversion webhook (`subscriptions.dapr.io`)** + **2 non-local APIServices** (`metrics.k8s.io/v1beta1`, `v3.projectcalico.org`, both `Available=True`), **0 `gitRepo` volumes**, **0 Services with `.spec.externalIPs`**.
  - **Newly discovered live workloads on the `node1` outage boundary** (added to `MAINTENANCE-V2.md`): `ext-secrets-1-isolated` (5 Deployments, 3 StatefulSets, 3 Bound PVCs on `openebs-hostpath-retain`) alongside `registry-distribution`, `registry-private`, `stalwart`, and `traefik/hexalith-tache-ai-relay`.
- **Current upstream Kubernetes patches observed at `2026-11-30T16:37:32Z`** (`https://dl.k8s.io/release/` — refresh immediately before execution):
  - Hop 1: **`v1.35.11`** (superseding dated Oct 3 `v1.35.9`)
  - Hop 2: **`v1.36.7`** (superseding dated Oct 3 `v1.36.5`; Rancher 2.15 supports imported Kubernetes 1.34–1.36)

## Per-hop compatibility findings

- **Hop 1 (`v1.34.9 → v1.35.11`) — NO INFRASTRUCTURE VERSION BLOCKERS:**
  - Calico `v3.31.3` (`1.32–1.35`), CloudNativePG `1.30.0` (`1.34–1.36`), cert-manager `v1.21.2` (`1.33–1.36`), Dapr `1.19.2`, Traefik `v3.7.6`/`v3.7.13`, OpenEBS LocalPV `4.4.0`, Velero `v1.18.1` (`1.33–1.35`), metrics-server `v0.9.0` (`1.34+`), CoreDNS `v1.12.1`, and `containerd 2.3.3` all support Kubernetes 1.35.
  - Non-blocking warning: `kube-proxy` `mode: ipvs` is deprecated in 1.35 (functional through 1.35/1.36; plan future `nftables` migration). Host cgroup v2 (`cgroup2fs`) must still be confirmed on `node1` during live Hop 1 preflight.
- **Hop 2 (`v1.35.11 → v1.36.7`) — BLOCKED BY COMPONENT UPGRADES AFTER HOP 1:**
  - **Calico `v3.31.3`** officially supports `1.32–1.35` only (`<1.36`) — **MUST upgrade to Calico `v3.32+`/`v3.33+` before Hop 2**.
  - **Velero `v1.18.1`** certifies `1.33–1.35` — **MUST upgrade to Velero `v1.19+` before Hop 2**.
  - **OpenEBS LocalPV `4.4.0`** — verify 1.36 compatibility / consider `4.6+` before Hop 2.

## Successor procedure and remaining gates before Hop 1

- Historical [MAINTENANCE.md](../../../../../../eng/kubernetes-upgrade/MAINTENANCE.md) remains byte-for-byte unchanged (`SHA-256: 834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5`).
- Authored proposed post-retirement two-hop successor procedure [MAINTENANCE-V2.md](../../../../../../eng/kubernetes-upgrade/MAINTENANCE-V2.md) (`SHA-256: da7b0074131c6caea2759e0e4e974f5dbe1414b4b92ec0d773e3ee8e1460f1e7`, `procedure_approved: false`, `mutation_authorized: false`).
- Required before Administrator signs `hop-gate-1.34-to-1.35.json`:
  1. Fresh signed Story 4.0 backup/isolated-restore/validation run with independent validator S3 readback.
  2. Live Hop 1 `kubeadm upgrade plan` with checksummed standalone `v1.35.11` `kubeadm`, host cgroup v2 confirmation, and pre-pulled verified target images.
  3. Fresh pre-hop disposable storage probes on `openebs-hostpath` and `openebs-hostpath-retain` (including explicit Retain cleanup).
  4. Administrator disposition of Forgejo's 5 orphaned DB objects, approval of authenticated pre/post smoke expectations, and exact SHA-256 approval of `MAINTENANCE-V2.md` and extended outage scope (including `ext-secrets-1-isolated`, Zot, Stalwart, relay).
  5. Administrator-signed `hop-gate-1.34-to-1.35.json`.

See [verification.json](verification.json) for all exact hashes and structured check results.
