# Staging Foundation Network Flow Review Approval

- **Approved by:** Sole contributor and operator (`apply recommended`, 2026-12-02)
- **Scope:** Story 4.14 / Timesheets Story 6.8 offline staging foundation candidate (`sole-operator-off-host`)
- **Live acceptance:** `false` (offline owner flow-review sign-off only; bidirectional Calico enforcement and DNS datapath qualification remain gated by `network.qualificationEvidence` and `network.dns.qualificationEvidence`)

## Additional In-Staging Flows (`network.additionalFlows`)

Approved value: **`[]`** (no additional in-staging pod-to-pod flows beyond default-deny, qualified DNS TCP/UDP 53, and the explicit native-TLS `network.dataServices` inventory).

## Reviewed Flow Categories (`network.flowReview`)

| Category | Approved Topology-Specific Disposition |
| --- | --- |
| `replication` | Not applicable for single-replica staging Redis StatefulSets; no inter-pod replication traffic inside `hexalith-staging-data`. |
| `ha` | Not applicable on single-node cluster `node1` with single-replica staging data services; no Sentinel, Raft, or quorum traffic. |
| `monitoring` | Deferred to Story 4.21 (per-environment telemetry sink); no in-staging scrape or collector flow permitted at foundation bootstrap. |
| `backup` | Not applicable for pod-to-pod staging traffic; off-host storage recovery uses the sole-operator off-host custody path outside staging network policies. |
| `custody` | Not applicable for in-staging pod-to-pod traffic; certificates and secrets are delivered through Story 4.15 external boundaries under separately owned policy bytes. |

## Flows Outside Candidate Staging Scope

Shared and cross-namespace flows outside `hexalith-staging` / `hexalith-staging-data` — including shared Traefik edge ingress, Dapr control plane (`dapr-system`), Kubernetes API (`10.233.0.1:443`), OIDC/OAuth issuers, EventStore Gateway/authority, OpenBao/Story 4.15 secret delivery, and Story 4.21 telemetry — are excluded from candidate manifests and require separately reviewed and retained policy bytes before their dependent workloads start.
