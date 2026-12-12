# Story 4.14 Read-Only Cluster Inventory (`s414-read-only-inventory-20261212t163825z`)

- **Observed At (UTC):** `2026-12-12T16:38:25Z` – `2026-12-12T16:38:26Z`
- **Source Revision:** `aa1a7e168ef8771eb7370415c9e1895620c10e10`
- **Target:** `https://192.168.1.30:6443` (`hexalith-admin-jpiquot-20261206@node1`, Kubernetes `v1.36.7`, `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, TLSv1.3, IP SAN `192.168.1.30`, CA SHA-256 `6d694314…`)
- **Actor (verified before and after):** `hexalith-admin-jpiquot-20261206` (`system:authenticated`, client cert DER SHA-256 `c2f71b10…`)
- **Tool:** `/usr/local/bin/kubectl` → `/mnt/wsl/docker-desktop/cli-tools/usr/local/bin/kubectl` (`v1.36.1`, SHA-256 `1fffc7210fc3a95ca66a3cfb01b57eb198bafc025e043151c73d44adb778e047`)
- **Receipt:** [observation.json](observation.json) (`sha256: b85f731abd5c475eb0f2cc629dde7f038bee4c21f7129f26ff587bf231e5d561`)
- **Guardrails:** `38` strictly read-only API calls (`GET` + before/after `SelfSubjectReview`), `0` mutations, `0` Secret queries, `hexalith-staging` and `hexalith-staging-data` both `NotFound`. Stage 1 remains **HELD** and Story 4.14 stays **`in-progress`**.

## 1. Capacity and Placement (`capacity.compositionEvidence` — Shortfall Identified)

`node1` (sole cluster node, `32` CPU / `125.66 GiB` RAM / `110` maxPods, Ubuntu `24.04.3 LTS`, kernel `7.0.0-34-generic`, `containerd://2.3.3`) enforces `kubeReserved` (`200m` CPU / `250Mi` RAM), `systemReserved` (`6700m` CPU / `26250Mi` RAM, including the Rancher KVM reservation), `evictionHard` (`memory.available<5%`, `nodefs.available<15%`, `imagefs.available<15%`, `pid.available<10%`), and `evictionSoft` (`memory.available<10%`, `nodefs.available<20%`). No `ResourceQuota` or `LimitRange` currently exists in any namespace.

| Resource | Node Allocatable | Active Pods (71 active; 14 Succeeded excluded) | Remaining Before Staging | Candidate Staging Budget (App + Data) | Headroom vs Candidate |
| --- | --- | --- | --- | --- | --- |
| CPU | `25.100` cores | `13.290` req / `53.600` lim (live usage `1.597` cores) | **`11.810` cores** | `8` req / `16` lim | `+3.810` vs req / **`-4.190` vs lim (shortfall)** |
| Memory | `93.496 GiB` | `20.686 GiB` req / `65.723 GiB` lim (live usage `27.372 GiB`) | **`72.811 GiB`** | `16 GiB` req / `32 GiB` lim | `+56.811 GiB` vs req / `+40.811 GiB` vs lim |
| Ephemeral | `777.565 GiB` | `0` declared req/lim | **`777.565 GiB`** | `4 GiB` req / `16 GiB` lim | `+761.565 GiB` vs lim |
| Pods | `110` (`maxPods`) | `71` active | **`39` pods** | `50` (`30` app + `20` data) | **`-11` pods (shortfall)** |

- **Unrequested infrastructure pods:** `26` active pods (`dapr-system` 15, `calico-system` 7, `cattle-system` 2, `cattle-fleet-system` 1, `tigera-operator` 1) declare `0` CPU and `0` memory requests, so true scheduling headroom is tighter than raw request subtraction implies.
- **Largest current request consumers:** `hexalith-memories` (`7.400` CPU, `12.5 GiB`, 8 active pods), `keycloak` (`1.500` CPU, `3.0 GiB`, 4 pods), `ext-secrets-1-isolated` (`1.400` CPU, `1.625 GiB`, 8 pods), `kube-system` (`0.950` CPU, `0.4 GiB`, 9 pods), `openbao` (`0.750` CPU, `0.75 GiB`, 3 active pods).
- **Disposition:** `capacity.compositionEvidence` remains `null`. Administrator must decide whether to revise the selected staging CPU limits (`8+8=16`) and pod quotas (`30+20=50`) — including updating the hardcoded candidate selections in `eng/staging-foundation/candidate.py` — and/or adjust node `maxPods` / reclaim non-permanent namespaces before capacity can qualify.

## 2. DNS Resolver and Calico Datapath (`network.dns.peers` Resolved; Qualification Still Required)

- **Kubelet `clusterDNS`:** `["169.254.25.10"]` (`clusterDomain: "cluster.local"`).
- **NodeLocal DNSCache:** `kube-system/nodelocaldns` DaemonSet (`registry.k8s.io/dns/k8s-dns-node-cache:1.26.4`, `1/1` Ready, **`hostNetwork: true`**, Pod `nodelocaldns-xd4b8` at `hostIP/podIP 192.168.1.30`, args `-localip 169.254.25.10 -conf /etc/coredns/Corefile -upstreamsvc coredns`). Its Corefile binds `169.254.25.10:53` and forwards `cluster.local`, `in-addr.arpa`, `ip6.arpa`, `mail.tache.ai`, and `rancher.mgmt.hexalith.com` via `force_tcp` to `10.233.0.3` (`kube-system/coredns`), and `.` to `/etc/resolv.conf`.
- **Upstream CoreDNS:** 2 Running non-hostNetwork pods (`coredns:v1.14.2`, `10.233.102.153` and `10.233.102.170`, `k8s-app: kube-dns`), fronted by `kube-system/coredns` (`10.233.0.3:53`) and `kube-system/kube-dns` (`10.233.0.10:53`).
- **CNI & Service Datapath:** Calico `linuxDataplane: Iptables` (`bpfEnabled: false`, `nftablesMode: Disabled`, `ipipMode: Always`, pool `10.233.64.0/18`, `natOutgoing: Enabled`, `hostEndpoint.autoCreate: Disabled`) + `kube-proxy` `v1.36.7` (`mode: ipvs`).
- **Disposition:** Because restricted pods query `169.254.25.10:53` on the node-local interface rather than CoreDNS pod IPs directly, `network.dns.peers` is resolved to `[{"ipBlock": {"cidr": "169.254.25.10/32"}}]` matching `resolverAddresses: ["169.254.25.10"]`. `network.dns.qualificationEvidence` remains `null` until TCP and UDP 53 resolution through Calico `iptables` + `ipvs` + `nodelocaldns` default-deny is empirically proven (including checking any `nodelocaldns` iptables `NOTRACK`/`ACCEPT` interaction).

## 3. PriorityClasses and Admission Capabilities (`priority.productionEvidence` Still Required)

- **PriorityClasses:** Only `system-cluster-critical` (`2000000000`) and `system-node-critical` (`2000001000`) exist; neither is `globalDefault`. **`hexalith-production` (`1000`) does not exist yet.**
- **ValidatingAdmissionPolicy v1:** Available (`HTTP 200`), with `0` existing policies and `0` existing bindings (no collision with `staging-*`).
- **Existing Webhooks to account for:** `rancher.cattle.io` validating webhooks (`failurePolicy: Fail`) intercept `namespaces`, `resourcequotas`, and `limitranges` (backed by Running `cattle-system/rancher-webhook-9bc7758ff-7lt92`), and `dapr-sidecar-injector` mutating webhook (`failurePolicy: Ignore`) intercepts `CREATE pods`. Verify compatibility during Stage 3/5 dry-runs and lab/runtime admission checks.
- **Disposition:** `priority.productionEvidence` remains `null` pending Administrator reservation/attestation of `hexalith-production` (`1000`) and runtime CEL + PriorityClass admission qualification.

## 4. OpenEBS LocalPV and Binder Identities (`storage.compatibilityEvidence` Live Inventory Complete)

- **Provisioner:** `kube-system/localpv-provisioner-688f4854bb-lscwk` (`Running`, `Ready: true`), image `docker.io/openebs/provisioner-localpv:4.6.0` (`@sha256:99f5116f5cb83fb9d046ef5ff5b8ea98da90e7da5250d7b101bd650662238a0a`), `OPENEBS_IO_HELPER_IMAGE=docker.io/openebs/linux-utils:4.6.0`, `OPENEBS_IO_BASE_PATH=/var/openebs/local`, ServiceAccount **`system:serviceaccount:kube-system:localpv-provisioner`** (UID `84fde424-f9f0-4903-bc7f-fcb9bb22a506`, bound via ClusterRoleBinding `localpv-provisioner`).
- **Binder:** **`system:serviceaccount:kube-system:persistent-volume-binder`** (UID `6f745133-bbd4-485a-9e52-6ad397194987`, bound via ClusterRoleBinding `system:controller:persistent-volume-binder`), `kube-controller-manager:v1.36.7` (`@sha256:409b8bf1183ff6e8728faf3519c7d7e6932011c14d18e20bab50ca498281285d`).
- **Existing StorageClasses & PVs:** `openebs-hostpath` (`Delete`) and `openebs-hostpath-retain` (`Retain`, **`is-default-class: "true"`**), both `WaitForFirstConsumer` with `BasePath: /var/openebs/local`. `hexalith-staging` is absent. All `29` existing PVs reside under `/var/openebs/local/*`, confirming zero path overlap with `/var/lib/hexalith-staging-localpv`.
- **Disposition:** Both candidate controller principals match the live cluster verbatim. `storage.compatibilityEvidence` remains `null` pending disposable K8s `v1.36.7` + OpenEBS `4.6.0` + helper `4.6.0` runtime qualification of the rendered CEL `ValidatingAdmissionPolicy` rules with controller-only provision/bind and `XFSQuota` `"0%"` (plus live repeat after apply).
