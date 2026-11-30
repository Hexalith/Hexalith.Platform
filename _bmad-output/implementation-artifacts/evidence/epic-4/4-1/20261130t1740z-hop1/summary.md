---
attempt_id: '20261130t1740z-hop1'
classification: 'sanitized summary of signed operational records'
hop_1_outcome: 'pass'
hop_2_started: false
---

# Story 4.1 first-hop closeout — 2026-11-30

The Administrator-signed closeout records `node1` Ready and schedulable on Kubernetes **v1.35.11** at `2026-11-30T19:12:17Z`, upgraded from `v1.34.9`. The API server, controller manager, scheduler, kubeadm, kubelet, kubectl and kube-proxy reported `v1.35.11`. CoreDNS reported `v1.13.1`, containerd `2.3.3` and external etcd `3.6.5`.

## First-hop gate and execution

- The signed `1.34 → 1.35` gate opened at `2026-11-30T18:29:13Z` and had an evidence deadline of `2026-12-01T16:00:00Z`. It binds the exact V2 procedure and the Administrator's approval of the full outage and the Forgejo smoke scope. Fresh Story 4.0 recovery `20261130t174204z` passed 112 validation checks with independent readback of 15 immutable objects. The gate also used the accepted Story 4.27 post-retirement etcd, isolated-restore and node recovery evidence.
- Terminal quiesce was recorded at `18:39:38Z`. The node was cordoned and drain exited `0` with only three control-plane static pods and five approved DaemonSets remaining. Kubeadm apply exited `0`.
- Cordoned verification stopped twice, first on transient API unavailability with a bind conflict and then on missing Calico Typha endpoints and a stale explicit CoreDNS image tag. The Administrator authorized continuation after sustained API, node, control-plane and etcd readiness, then separately signed the limited Typha/CoreDNS recovery. Cordoned checks passed after the dependency recovered and the approved CoreDNS add-on phase succeeded. Restoration records also capture Dapr Placement's dependency on Sentry and the isolated workloads' dependency on their identity provider.
- Both OpenEBS storage classes passed provision, write, independent read, deletion and provider-directory cleanup before the hop and again while cordoned before uncordoning. The probes preserved all 30 workload PVC bindings. API and admission postflight passed, including restricted Pod Security checks, both aggregated APIs and all 137 CRDs' stored-version checks.

## Workload outcomes

| Workload | Recorded outcome |
| --- | --- |
| Keycloak | Two PostgreSQL instances Ready with zero observed streaming lag. Private OIDC/admin and public realm discovery passed. Public master-realm routes returned `404`. |
| OpenBao | Three initialized and unsealed voters shared the committed index. The canary write, read and permanent deletion passed with zero retained values. |
| Memories | API and MCP Ready. Persistence and workflow/stream reconciliation passed. The approved authenticated zero-tenant smoke returned `200` for tenant listing and `403 TENANT_FORBIDDEN` for an absent-tenant search. |
| Forgejo and runner | Approved public UI/API smoke passed, the runner was Ready, and no active jobs remained. The read-only consistency check reproduced the five orphaned OAuth2 authorization codes. |
| Additional outage scope | The signed health record confirms restoration of the workload scope, three CronJobs and the intended zero-replica state of five Deployments. Both registry authentication gates passed. |

## Evidence verification

The local audit verified five `hexalith-upgrade` signatures against the pinned Administrator fingerprint, all entries in the retained closeout checksum ledger, all nine references from the signed health record and every locally available hash referenced by the signed gate and hop outcome. Six referenced logs were unavailable as individual files. The audit verified the encrypted operational archive's SHA-256 without opening its contents. It also verified the retained Story 4.0 and 4.27 signatures, bindings and freshness at the signed gate time.

| Retained record | SHA-256 |
| --- | --- |
| `MAINTENANCE-V2.md` | `da7b0074131c6caea2759e0e4e974f5dbe1414b4b92ec0d773e3ee8e1460f1e7` |
| `MAINTENANCE-V2.md.sig` | `a80747646a2184a165fb8745b57d9aa9e3766451f52cd96512b4a688e8e5ed0f` |
| `hop-gate-1.34-to-1.35.json` | `80cc66c28271c9c3b364df5d6c8f0f8af82788a6b9951baeb6828017c042e5e7` |
| `hop-gate-1.34-to-1.35.json.sig` | `d696c3d7ba1dfc2bb99df40c0b8f1a5aeaf1743b99d257e666fb75ca87a7474e` |
| `phase3-typha-coredns-authorization.json` | `6ab94d815f9660be40b8c3f6ec295fbe4a089dab7dfd5571e3ac8bc526b3cb4b` |
| `phase3-typha-coredns-authorization.json.sig` | `12124188350e90bea0489db9942e2bfb8e618277953747c39fe52e34c250f8ce` |
| `minor-hop-1.34-to-1.35.json` | `dc2d66ed33c6586c5526f69e748a040d83b19f75db26c016d1aaa4b8f6fd58fb` |
| `minor-hop-1.34-to-1.35.json.sig` | `4b5f60ed887e139670ff70178a5f54f6d58b5350530f7430de716ddd1f075410` |
| `post-upgrade-health.json` | `a8b9b582557b17386076c92d146dd8001bd2ae84e6ed7f9a73741bdd821fa317` |
| `post-upgrade-health.json.sig` | `5429944366cb05ea97dd6087e68585c64f23242487d284cfa02a33dda658634b` |
| `hop1-operational-logs.tar.age` | `fa0bba0cce25c2b556595f0b10c3be47e1f83d0aad809eb2ded4fdd24816480e` |

Story 4.1 remains `in-progress`. The signed first-hop record says Hop 2 had yet to start. The `1.36.x` hop needs qualified Calico and Velero versions, OpenEBS LocalPV verification or upgrade, refreshed post-Hop-1 recovery and per-hop checks, and separate Administrator approval. The signed overall `upgrade-result.json` follows verification of the selected target and workload outcomes. [Hop 2 preparation](../../../../../../eng/kubernetes-upgrade/README.md#hop-2-preparation)
