# Story 4.1 Calico production approval packet

The candidate upgrades Helm release `tigera-operator/calico` from Calico `v3.31.3` / Tigera Operator `v1.40.3` to `v3.32.4` / `v1.42.8` on Kubernetes `v1.35.11`. The owner-only packet is under `~/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261201t0515z-calico-production-approval/`. It contains the approval JSON, the exact manifests and ordered procedure, the production baseline, registry and CRD records, and the SHA-256 ledger. The Administrator signed conditional approval and the production execution gate is closed. [November 30 approval intent](../20261130t2106z-addon-approval/summary.md)

## Production and rehearsal results

- At 05:17 UTC December 1, the native API and kubelet reported `v1.35.11`. The API was ready and `node1` was Ready and schedulable, with kernel `7.0.0-34-generic` and containerd `2.3.3`. All 30 PVCs were Bound. Calico and Tigera reported healthy, Typha had one Ready endpoint, and the CoreDNS and NodeLocalDNS controllers were Ready. The API showed IPVS, IPIP/BGP, iptables and the aggregated Calico v3 API. Direct host SSH was unavailable because the historical access identity was missing and current public-key authentication was rejected. Kernel dataplane behavior and direct etcd health require window preflight.
- The production candidate holds source Typha, applies 32 standalone CRDs, stages the target digest ImageSet, upgrades the existing Helm release with `manageCRDs: false`, and releases Typha after the digest-pinned Calico node is Ready. Thirty CRDs update in place. The candidate adds `ClusterNetworkPolicy` and `Istio` CRDs and retains the two legacy CRDs. Both legacy APIs were empty. The platform's tracked YAML and seven installed Helm release manifests showed no legacy policy objects. Other desired-state sources still need owner confirmation. [Tigera 3.32 upgrade procedure](https://docs.tigera.io/calico/3.32/operations/upgrading/kubernetes-upgrade)
- Offline Helm renders match on both exact Kubernetes patches. The retained topology rehearsal recorded 70 successful Service samples during the source Typha hold and rollout. It used the original tag-based Helm values. The final digest-pinned and externally managed CRD layout needs an isolated source replay with the agreed failure recovery. The signed Hop 1 Typha/CoreDNS recovery was reverified and is scoped to the earlier outage. The historical Story 4.0 gate and etcd/node recovery evidence expire December 1. [Topology rehearsal](../20261130t2040z-calico-topology/summary.md) · [Hop 1 closeout](../20261130t1740z-hop1/summary.md)

## Window and execution conditions

The proposed **December 2, 19:00–20:15 UTC** window (20:00–21:15 Europe/Paris) is in the future and inside the Administrator's maintenance amendment. Operational clearance is pending. Outlook required reauthentication. The live `forgejo-hourly` backup is scheduled at 19:00 and 20:00 UTC, and the Stalwart and Memories TLS reload jobs are scheduled at 19:17 and 19:23 UTC. The owners need to agree on scheduled work and availability. [Window amendment](../20261129t160215z-maintenance-window-amendment.json)

The Administrator confirmed ownership of all roles and acknowledged the bound workload scope for the exact December 2 candidate. This conversation is the recorded incident channel. The signed decision covers the proposed 19:45 UTC recovery checkpoint. Execution still requires verified host access, a fresh usable recovery point, the tested failure response, a scheduling decision and current preflight.

Velero requires its own signed approval and an accepted, passing Calico postflight. Its earliest proposed start is 20:15 UTC.

## SHA-256

| Packet record | SHA-256 |
|---|---|
| `approval.json` | `ff6d31ea1a72f4a23d9f6de128d6ddf61eaa71640cf0058cda090383da8a348e` |
| `SHA256SUMS` | `1ea470a61b37d0bf6c309fbaef9ca4c92033431eb3f93ea5918b41f701579021` |
| `manifests/operator-effective.v1.35.11.yaml` | `036da8900444824b4629d6cd921f8beb83434a44b6623891264785ee78972315` |
| `manifests/calico-crds.v3.32.4.yaml` | `4d03d2f286c8a3876d2652072ebda1b3559867911e76e3d317fd373266ea5689` |
| `manifests/calico-imageset.v3.32.4.yaml` | `84c68ac74bda4cb6d871b880c985687e273539eb2a8931206c1063e2ac02ed61` |
| `evidence/node1-baseline.json` | `cb4b12c3bc6881520e02eeee38c6b9c14c21a1bbadd76169554749a144b98aa7` |

Run `sha256sum -c SHA256SUMS` inside the owner-only packet to verify the bound contents.

The owner-only `20261201t0541z-calico-administrator-approval/` companion directory contains the separate decision, detached signature, verification receipt and checksum ledger. The detached signature verified under `hexalith-upgrade` for `jpiquot@itaneo.com` against the pinned Administrator key.

| Signed decision record | SHA-256 |
|---|---|
| `administrator-approval.json` | `81dd2170ad96c2f69130afaac5f66ac107898bc1a4202ce778897eba7f6fb2ca` |
| `administrator-approval.json.sig` | `56ec6025bb3b72793eac312a8bef6d9a768fc050ed6d33516eec389cc8d7b3b6` |
