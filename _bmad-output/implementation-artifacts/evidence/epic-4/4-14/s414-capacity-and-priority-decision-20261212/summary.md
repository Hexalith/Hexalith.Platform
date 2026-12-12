# Story 4.14 Capacity Composition Qualification & Production Priority Reservation (`2026-12-12`)

- **Approver:** Sole Administrator (`jpiquot@itaneo.com`, native identity `hexalith-admin-jpiquot-20261206`)
- **Source Revision:** `50029d2633f485771587a453245122e2791e0fc8`
- **Cluster Mutations Performed:** `false` (strictly offline Administrator decisions; Stage 1 remains **HELD**, Story 4.14 remains **`in-progress`**)
- **Bound Live Inputs:**
  - [Read-only cluster inventory](../s414-read-only-inventory-20261212t163825z/observation.json) (`sha256: b85f731abd5c475eb0f2cc629dde7f038bee4c21f7129f26ff587bf231e5d561`)
  - [Read-only storage receipt](../node1-read-only-storage-20261208t153146z/observation.json) (`sha256: 008631dd904103df239f86842bba609b36ccf88824a2d0566e634e6cf3bfbea5`)
  - [Signed Rancher closeout](../../4-28/s428-closeout-20261208/decision.json) (`sha256: 12b55cac8023e07c0c10afb47a8b1312201ab532b2b97966c5f7eb8d27b0d140`)

## 1. Staging Capacity Composition Qualification (`capacity.compositionEvidence` — Bound)

- **Record:** [capacity-composition-qualification.json](capacity-composition-qualification.json) (`sha256: f23abbe6da3c1b9dd54fdc774de882fef6d0e95c61f3da0c8d2804ea2338b0ba`)
- **Decision:** Right-size staging CPU limits from `16` to **`8`** (`2` req / `4` lim for `hexalith-staging` + `2` req / `4` lim for `hexalith-staging-data`) and staging pod quotas from `50` to **`25`** (`15` app + `10` data), while retaining existing memory (`8Gi`/`16Gi` each → `32Gi` total), ephemeral (`2Gi`/`8Gi` each → `16Gi` total / `64Gi` allocatable), storage (`12` PVCs / `100Gi` data / `110Gi` usable), and container LimitRange defaults (`100m`/`128Mi` req, `500m`/`512Mi` lim). `ext-secrets-1-isolated` (`8` pods / `1.400` CPU) remains conservatively accounted for as active.

| Resource | `node1` Allocatable | Remaining Before Staging | Approved Staging Budget (App + Data) | Headroom Remaining After Staging |
| --- | --- | --- | --- | --- |
| CPU | `25.100` cores | `11.810` cores | `4` req / **`8` lim** (`allocatableCpu: "8"`) | **`+3.810` cores** vs lim (`+7.810` vs req; reserves margin for `26` unrequested infra pods) |
| Memory | `93.496 GiB` | `72.811 GiB` | `16 GiB` req / **`32 GiB` lim** | **`+40.811 GiB`** vs lim (`+31.461 GiB` above `10%` soft eviction) |
| Ephemeral | `777.565 GiB` | `777.565 GiB` | `4 GiB` req / `16 GiB` lim (`64 GiB` cap) | **`+713.565 GiB`** vs cap (`+558.052 GiB` above `20%` soft eviction) |
| Pods | `110` (`maxPods`) | `39` pods | **`25` pods** (`15` app + `10` data) | **`+14` pod slots** for rolling updates and CronJobs |
| Staging XFS | `117.6 GiB` free | `117.6 GiB` | `100 GiB` data quota (`110 GiB` usable) | **`+7.6 GiB`** over usable (`+17.6 GiB` over data quota) |

Offline reservation math qualifies the candidate budgets without substituting for live kubelet accounting, cgroup throttling, XFS quota enforcement under load, or eviction checks during foundation verification.

## 2. Production PriorityClass Reservation (`priority.productionEvidence` — Reservation Recorded; Runtime Proof Pending)

- **Record:** [production-priority-reservation.json](production-priority-reservation.json) (`sha256: d6c6f989a7fbe2c298652bdb1813347bdabf12922a1c7f25bdbd05c94fd0cd75`)
- **Decision:** Formally reserves `hexalith-production` (`value: 1000`, `preemptionPolicy: PreemptLowerPriority`, `globalDefault: false`) strictly for future production workloads, distinct from `hexalith-staging` (`-1000`, `preemptionPolicy: Never`) and Kubernetes system classes (`system-cluster-critical`, `system-node-critical`).
- **Remaining gate:** `priority.productionEvidence` remains `null` in `inputs.post-428.candidate.json` until disposable Kubernetes `v1.36.7` runtime CEL admission and priority defaulting checks pass (including controller-created Pods and omission/default/production/system-priority denials).
