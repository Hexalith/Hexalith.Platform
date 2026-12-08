# Story 4.28 Stage P7B — Separate Exact Cleanup of the 4 Retained Legacy `jpiquot` Objects (AC12)

**Status: Prepared — awaiting separate Administrator detached SSH signature (`hexalith-stage-p7b-legacy-cleanup`).**

Strictly gated on verified passing [Stage P7A](RANCHER-STAGE-P7A-NATIVE-CERT.md) (`s428-stage-p7a-native-cert-20261206/result.json`, `status: passed`): replacement 1-year named native Administrator certificate (`CN=hexalith-admin-jpiquot-20261206`, zero `O`/group fields, dedicated unowned `ClusterRoleBinding/hexalith-native-admin-jpiquot-20261206` UID `63181d14-1d46-45ad-bedf-4c5256b92e42`) passed zero-privilege, revocation, final binding readback, and direct native administration checks.

## 1. Exact 4-Object Removal Scope & Explicit Finalizer Decisions

Every deletion refuses on ANY mismatch in UID, `resourceVersion`, `ownerReferences`, `subjects`, or `finalizers`. No wildcard deletion, no ServiceAccount creation/deletion, no CRD or namespace deletion. All operations execute via the replacement native kubeconfig (`~/.config/hexalith/node1-native-admin-20261206.kubeconfig`).

| Order | API / Object | Exact UID | Exact `resourceVersion` | Explicit Scope & Finalizer Decision |
|---|---|---|---|---|
| 1 | `rbac.authorization.k8s.io/v1` `ClusterRoleBinding/jpiquot-cluster-admin` | `fe4fd46f-c040-4719-931f-b9af54cedcde` | `8310` | Remove first (accounts for `ownerReferences` pointing to `GlobalRoleBinding/jpiquot-platform-admin` UID `95c50881-600d-42cf-8d66-52956fa34694`); removes both `User/jpiquot` and dangling `SA/kubesphere-system/kubesphere.users.jpiquot` grants. |
| 2 | `iam.kubesphere.io/v1beta1` `GlobalRoleBinding/jpiquot-platform-admin` | `95c50881-600d-42cf-8d66-52956fa34694` | `8304` | **Explicit Finalizer Decision #1:** Remove exact finalizer `finalizers.kubesphere.io/globalrolebindings` on UID `95c50881-600d-42cf-8d66-52956fa34694` and delete object. |
| 3 | `iam.kubesphere.io/v1beta1` `User/jpiquot` | `0a138b8e-cd87-4d62-ae7e-0f73b194773d` | `25663947` | **Explicit Finalizer Decision #2:** Remove exact finalizer `finalizers.kubesphere.io/users` on UID `0a138b8e-cd87-4d62-ae7e-0f73b194773d` and delete object. |
| 4 | `v1` `Secret/kubesphere-system/kubeconfig-jpiquot` | `41fb8295-bee3-439c-8f9d-7dec999b87ae` | `8345` | Retain encrypted/owner-only custody snapshot outside Git (`~/.config/hexalith/s428-stage-p7b-custody/`, mode `0600`) with readback digest check, then delete exact Secret. |

- **`LoginRecord/jpiquot-dgjhn`** (historical UID `501f5739-eacd-4448-b7d6-f1994c0551cf`): verified **absent** (`404 NotFound`) before and after cleanup; never recreated or included in removal scope.

## 2. Post-Cleanup Proofs & Default Kubeconfig Cutover

1. Native readback via `~/.config/hexalith/node1-native-admin-20261206.kubeconfig` confirms all 4 objects return `NotFound`, zero ClusterRoleBindings reference `User/jpiquot` or `kubesphere-system/kubesphere.users.jpiquot`, and `LoginRecord/jpiquot-dgjhn` remains `NotFound`.
2. Legacy `CN=jpiquot` kubeconfig (`~/.kube/config`) returns `auth can-i '*' '*' = no` and `get ns kube-system = Forbidden`.
3. Back up legacy `~/.kube/config` to `~/.config/hexalith/kubeconfig-legacy-jpiquot.bak` (`0600`) and promote `~/.config/hexalith/node1-native-admin-20261206.kubeconfig` to `~/.kube/config` (`0600`), verifying direct native `kubectl` administration (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `node1` `Ready=True`, 28 Bound PVCs unchanged).
4. Write sanitized `result.json` + `SHA256SUMS`.

## 3. Signing & Execution Commands

```bash
# 1. Administrator signs separate Stage P7B legacy cleanup decision (4-hour UTC window)
./eng/cluster-management/sign_stage_p7b_decision.sh

# 2. Execute exact 4-object cleanup & post-cleanup verification
./eng/cluster-management/run_stage_p7b_legacy_cleanup.sh --apply
```
