# Staging Foundation RBAC Resource Inventory Approval

- **Approved by:** Sole contributor and operator (`apply recommended`, 2026-12-02)
- **Scope:** Story 4.14 / Timesheets Story 6.8 offline staging foundation candidate (`sole-operator-off-host`)
- **Live acceptance:** `false` (offline owner scope approval only; effective RBAC and `SubjectAccessReview` verification remain gated by `identities.qualificationEvidence` and Stage 6)

## Approved Namespaced Inventories

### 1. Additional Provider CRDs (`rbac.providerResources`)

Approved value: **`[]`** (explicitly empty).

- Staging Redis instances in `hexalith-staging-data` are deployed as restricted native Kubernetes `StatefulSet` / `Service` / `ConfigMap` / `PersistentVolumeClaim` workloads, which are already covered by the built-in `staging-environment-deploy` Role in `eng/staging-foundation/candidate.py`.
- The seven observed `dapr.io` CRDs (`components`, `httpendpoints`, `mcpservers` for environment; `configurations`, `resiliencies`, `subscriptions`, `workflowaccesspolicies` for application) are already covered by built-in candidate grants and have verified `Namespaced` scope on the target cluster.
- No additional namespaced provider CRD (such as `postgresql.cnpg.io`) is authorized at foundation bootstrap. Any future provider CRD requires a separately reviewed forward change.

### 2. Application Package Resources (`rbac.applicationPackageResources`)

Approved value for the **unbound** `staging-application-deploy` Role in `hexalith-staging`:

| `apiGroup` | Plural `resources` | Source basis |
| --- | --- | --- |
| `""` | `configmaps`, `services` | `eng/timesheets-deployment/chart/templates/application.yaml` |
| `apps` | `deployments` | `eng/timesheets-deployment/chart/templates/application.yaml` |
| `gateway.networking.k8s.io` | `httproutes` | `eng/timesheets-deployment/chart/templates/application.yaml` |

- **Source binding:** `eng/timesheets-deployment/chart/templates/application.yaml` (SHA-256 `450bb7b5606300a97096db64309ddc229fba5b3adafef58ed143c8df5a2ac22c`, Git tree `7f1fb47546242f5c4a6e47399bc5d814e2e0f975`).
- **Ownership boundary:** Objects rendered by `eng/timesheets-deployment/environment-chart/templates/prerequisites.yaml` (`ServiceAccount`, `Role`, `RoleBinding`, `Component`, `Configuration`, `NetworkPolicy`, and environment-labeled `ConfigMap/timesheets-project-eventstore`) remain separately owned outside `staging-application-deploy`.
- **Authority withheld:** No `RoleBinding` is emitted for `staging-application-deploy` at any foundation stage (`applicationDeploymentAuthority: withheld`).

### 3. Environment-Owned ConfigMaps (`rbac.environmentConfigMaps`)

Approved value: **`["data-service-tls-contract"]`**.
