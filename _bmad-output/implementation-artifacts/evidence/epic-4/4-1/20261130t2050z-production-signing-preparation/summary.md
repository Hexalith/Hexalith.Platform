---
story: '4.1'
attempt_id: '20261130t2050z-production-signing-preparation'
approval_status: incomplete
hop_2_gate: closed
mutation_authorized: false
---

# Story 4.1 production signing preparation

The Calico and Velero isolated qualifications passed. This checkpoint captures the Velero candidate render and the remaining inputs to the two production add-on approval records. The Hop 2 approval follows the add-on windows and fresh proof collection. [Calico topology rehearsal](../20261130t2040z-calico-topology/summary.md) · [Velero Scaleway rehearsal](../20261130t2020z-hop2-rehearsal/summary.md) · [Add-on approval draft](../20261130t1955z-hop2-preparation/add-on-change-approval.md)

## Candidate manifests

- Calico shows the change from the live `calico` Helm values to the candidate `v3.32.4` render. The production packet needs the reviewed digest pinning, inventory and ownership treatment of the separate CRDs and exact signed manifests. [Calico production render](../20261130t2040z-calico-topology/production-calico-render.json)
- Velero chart `12.2.5` renders the same candidate bytes on `v1.35.11` and `v1.36.7` using the current release values and the exact digests for server, node agent and plugin. The production storage-location spec and operational server flags are preserved. The candidate disables the chart CRD job, its role, binding and service account so the exact upstream `v1.19.0` CRDs can be applied first using the rehearsed client-side method. The receipt is an offline render projection. [Velero production render](velero-production-render.json) · [CRD differences](../20261130t1955z-hop2-preparation/velero-crd-diff.json)

## Inputs required for the signatures

| Record | Missing decision or proof |
| --- | --- |
| Calico add-on decision | Name the UTC window, incident channel, operator, Administrator, CNI and storage recovery owners and workload-owner acknowledgements. Bind the exact manifests, rechecked source baseline and the approved and tested recovery action. |
| Velero add-on decision | Name the UTC window, incident channel, operator, Administrator and backup recovery owner. Complete the retained backup history and record any Restic decision. Bind the exact manifests, current baseline and the approved and tested recovery action. |
| Hop 2 procedure and gate | Require post-add-on acceptance, fresh Story 4.0, external etcd, node recovery, storage and workload proofs, direct host preflight, exact CoreDNS disposition and the approved outage. |

The production change records and Hop 2 gate remain unsigned. [Maintenance V3](../../../../../../eng/kubernetes-upgrade/MAINTENANCE-V3.md) · [Fresh proof plan](../20261130t1955z-hop2-preparation/fresh-proof-plan.md)
