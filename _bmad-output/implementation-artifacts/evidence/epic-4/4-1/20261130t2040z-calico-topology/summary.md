---
story: '4.1'
attempt_id: '20261130t2040z-calico-topology'
hop_2_gate: closed
mutation_authorized: false
---

# Story 4.1 Calico topology rehearsal

The isolated rehearsal used disposable Ubuntu 24.04 guests on kernel `6.8.0-147-generic` with cgroup v2 and loaded IPIP and IPVS modules. It used the Calico Kubernetes datastore, Docker Hub registry, IPIP pool, BGP enabled, iptables dataplane, kube-proxy IPVS mode and the aggregated Calico v3 API. The candidate is Calico `v3.32.4` with Tigera Operator `v1.42.8`. The two single-node labs model the live network settings. The live host kernel, external etcd, installed production workloads and production access controls still require the approved operational checks. [Exact image and chart identities](../20261130t1955z-hop2-preparation/summary.md#exact-kubernetes-and-add-on-identities) · [Operator version](operator-version.txt)

## Source results

On exact Kubernetes `v1.35.11`, the Calico `v3.31.3 → v3.32.4` upgrade held Typha at `v3.31.3` until the new node DaemonSet was Ready. Typha then rolled to `v3.32.4` and had a Ready endpoint. The overlapping Typha replica briefly reported a port scheduling conflict and reconciled with the single replica and the configured maximum of one unavailable. All 70 sampled Service requests succeeded during the transition. The final checks verified the kernel IPVS entry for the synthetic Service, the IPIP tunnel, BIRD readiness, the aggregated Calico API, CoreDNS, and ingress allow, deny and allow again. [Source receipt](source-rehearsal.json)

## Target results

On exact Kubernetes `v1.36.7`, Calico `v3.32.4` and Typha rolled out. The final checks verified the same IPVS, IPIP, BIRD, aggregated API, DNS and ingress policy behavior. The first target lane stopped before Calico when a startup-log probe did not see the IPVS marker. The retry observed the kernel’s IPVS entry for the working Service directly. Each lab had one control-plane node, so BIRD readiness covered the live single-node shape with zero peers. Both labs and their VMs were removed. [Target receipt](target-rehearsal.json)

## Helm values and API review

With the live Calico release's values, the candidate charts rendered the same objects and image versions on both Kubernetes patches. Compared with the source charts, the candidate adds `ClusterNetworkPolicy` and `Istio` CRDs and omits the two legacy administrative policy CRDs. The legacy CRDs remain live with zero instances at the read-only check. Preserve them in the change and recheck desired state for consumers. The candidate still renders the aggregated API server and renders no new admission-policy or webhook kinds. The Installation template makes the live replica count `2` and privilege mode `Disabled` explicit and sets previously omitted node-selector and toleration values to empty collections. Bind these four fields and the separately applied CRD artifact to the exact approval. [Sanitized render diff](production-calico-render.json) · [Tigera upgrade guidance](https://docs.tigera.io/calico/3.32/operations/upgrading/kubernetes-upgrade)

## Production approval

Use this rehearsal with the [Velero Scaleway results](../20261130t2020z-hop2-rehearsal/summary.md), [draft add-on approval](../20261130t1955z-hop2-preparation/add-on-change-approval.md) and [fresh proof plan](../20261130t1955z-hop2-preparation/fresh-proof-plan.md). The Administrator still needs the exact effective Calico and Velero manifests, historical backup and Restic disposition, approved add-on windows, owners and tested recovery decisions. Fresh Story 4.0, etcd, node recovery, storage, workload and host preflight evidence belongs to the later Hop 2 gate. These checks used read-only access to the production API. No production changes were made.
