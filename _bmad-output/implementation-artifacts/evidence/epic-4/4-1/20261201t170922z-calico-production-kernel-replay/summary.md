---
story: '4.1'
attempt_id: '20261201t170922z-calico-production-kernel-replay'
isolated_replay: pass
production_gate: closed
hop_2_gate: closed
mutation_authorized: false
---

# Calico exact candidate and failure-recovery replay

The December 1 replay upgraded Calico `v3.31.3 → v3.32.4` and Tigera Operator `v1.40.3 → v1.42.8` on isolated Kubernetes `v1.35.11`, using the Linux kernel release recorded for `node1`, `7.0.0-34-generic`. The single-node Kind cluster used a disposable Ubuntu VM, cgroup v2, the source pod and Service CIDRs, IPIP/BGP, iptables and kube-proxy IPVS. All Kubernetes writes and fault injection were confined to that cluster. [Conditional approval and exact inputs](../20261201t0515z-calico-production-approval/summary.md)

- The pinned Administrator signature on the conditional approval and its packet digests verified. The exact Helm executable verified. The 10 effective Helm objects matched the approved objects before the change and in the stored release after revision 2 deployed. The running Operator matched the approved image digest.
- All 32 externally applied CRDs reached Established and NamesAccepted. The 30 existing CRDs preserved their UIDs and stored versions, both legacy CRDs remained present, and the `kubectl` apply field manager was verified. The checks passed again after the rollout. The target `ImageSet` was staged before the Operator upgrade and selected after convergence.
- A temporary registry connection block caused the digest-pinned candidate node to report `ErrImagePull`. The original Typha image and Ready endpoint stayed in service, and an existing Service responded. The observation script initially misread the Pod status array and was corrected during the fault. A separate Pod query confirmed the candidate digest and waiting reason. At `17:14:56Z`, the forward repair removed the temporary block. Kubernetes retried, and the pinned node passed DaemonSet, BIRD and Felix readiness before the Typha hold was released at `17:15:30Z`.
- The pinned target Typha reached one Ready endpoint. All six Tigera status components became Available with Progressing and Degraded False. The aggregated API, IPIP interface, actual IPVS Service entry, CoreDNS, and ingress allow, deny and allow-again checks passed. All 77 Service samples collected through the transition succeeded. The checks ended at `17:16:17Z`. The replay removed the cluster and VM and exited 0.

The rehearsal covers the specific registry-pull failure and its bounded forward repair. It used Kind's stacked etcd and disposable workloads. Production clearance still requires a recorded decision accepting the exact recovery branch, verified independent `node1` access, direct host and etcd checks, fresh usable recovery, owner scheduling and desired-state confirmations, and a signed execution release after current preflight. Velero still depends on an accepted production Calico postflight and separate approval.

The owner-only evidence directory `~/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261201t170922z-calico-production-kernel-replay/` retains the scripts, correction, and raw logs. Its eight-file checksum ledger verified with SHA-256 `3f9623801fd304783747916bfa9a016a447b58d8c8ab88b00f3a57322c37852e`.
