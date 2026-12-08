# Story 4.28 Stage P6 — Generic Import of Existing `node1` Workload Cluster (`hexalith-node1`)

**Status: Prepared — awaiting Administrator detached SSH signature (`hexalith-stage-p6-import`).**

Grounded in verified [Stage P4](RANCHER-STAGE-P4-INSTALL.md), verified [Stage P5](RANCHER-STAGE-P5-AUTH.md) (`result.json` `status: passed`), and signed [Stage P3 AC10 gate](RANCHER-STAGE-P3-ARTIFACTS.md). Covers **AC3, AC5–6** only. Named native credential & legacy `jpiquot` cleanup (Stage P7), off-node immutable backups & isolated restore (Stage P8), Story 4.14 staging, and G1 remain held pending their separate signed decisions.

## 1. Pre-Apply Inspection of CA-Verified Registration Manifest

Management-plane Cluster stub **`c-ncwst`** (`hexalith-node1`, generic imported) was created on `rancher-mgmt` with **`continuous-delivery=false`** (Fleet GitOps app reconciliation disabled; zero `GitRepo` or `HelmOp` objects). Its registration manifest was downloaded over Private Root CA (`ca.crt` SHA-256 `cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3`) and stored privately outside Git at `~/.config/hexalith/s428-stage-p6-import-manifest.yaml` (mode `0600`):

- **Manifest byte length:** `5686` bytes
- **Manifest SHA-256:** `fcc40d9627e0a2d4730f879f38b4aa53aa2bcf5b44aa3f99de12ab03a25fb5af`
- **Target downstream cluster:** existing kubeadm `node1` (`v1.36.7`, `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, 28 Bound PVCs) — **generic import only, no cluster rebuild or unattended upgrade**
- **Agent image:** `rancher/rancher-agent:v2.16.0` — matches Stage P3 AC10 pinned digest `sha256:7c3a96a0cd3805cfc17940e00145c9cc15910463690f44764c58353e6a987a4f` (index `sha256:c40cf8d08b89b01f716c20ab412c64da45550d846f357ebd68686463a4e24e64`, Trivy `0.77.0`: **0 CRITICAL, 0 HIGH**).
- **Agent TLS & Server config:** `CATTLE_SERVER=https://rancher.mgmt.hexalith.com`, `CATTLE_CA_CHECKSUM=cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3`, `STRICT_VERIFY=true`, `CATTLE_CLUSTER=true`, `CATTLE_K8S_MANAGED=true`.

### Exact 9-Object Manifest Inventory (Reviewed Before Apply)

| # | API / Kind | Scope / Name | Reviewed Privileges & Scope |
|---|---|---|---|
| 1 | `rbac.authorization.k8s.io/v1` `ClusterRole` | `proxy-clusterrole-kubeapiserver` | `nodes/{metrics,proxy,stats,log,spec}` (`get,list,watch,create`) |
| 2 | `rbac.authorization.k8s.io/v1` `ClusterRoleBinding` | `proxy-role-binding-kubernetes-master` | Binds `User/kube-apiserver` → `proxy-clusterrole-kubeapiserver` |
| 3 | `v1` `Namespace` | `cattle-system` | Dedicated Rancher system namespace |
| 4 | `v1` `ServiceAccount` | `cattle-system/cattle` | Agent identity |
| 5 | `rbac.authorization.k8s.io/v1` `ClusterRoleBinding` | `cattle-admin-binding` | Binds `SA/cattle-system/cattle` → `ClusterRole/cattle-admin` |
| 6 | `v1` `Secret` | `cattle-system/cattle-credentials-6aa83a32e5` | Opaque (`namespace`, `token`, `url`) |
| 7 | `rbac.authorization.k8s.io/v1` `ClusterRole` | `cattle-admin` | `*/*/*` (standard Rancher cluster-agent management role) |
| 8 | `apps/v1` `Deployment` | `cattle-system/cattle-cluster-agent` | `rancher/rancher-agent:v2.16.0`, `SA=cattle`, no `hostNetwork`, no `hostPath`, no privileged securityContext |
| 9 | `v1` `Service` | `cattle-system/cattle-cluster-agent` | ClusterIP service inside `cattle-system` |

## 2. Exact Authorized Stage P6 Actions

1. Verify signed Stage P6 decision, active UTC window, exact manifest SHA-256 (`fcc40d96...`), and `node1` pre-import baseline (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `Ready=True`, 28 Bound PVCs, 23 namespaces, 18 k8s NetworkPolicies, 6 Calico NetworkPolicies).
2. Add static host mapping `10.250.28.2 rancher.mgmt.hexalith.com` to `node1` `kube-system/coredns` (`hosts { 10.250.28.2 rancher.mgmt.hexalith.com; fallthrough }`, preserving `rewrite name exact mail.tache.ai. ...` and all existing rules) so `cattle-cluster-agent` resolves `rancher.mgmt.hexalith.com` over `virbr-mgmt` without public DNS.
3. Apply `~/.config/hexalith/s428-stage-p6-import-manifest.yaml` to `node1` and wait for `cattle-system/cattle-cluster-agent` `Ready` and Rancher cluster `c-ncwst` (`hexalith-node1`) `state=active`.
4. Verify post-import invariants and write sanitized `result.json`:
   - `cattle-cluster-agent` realized image digest matches Stage P3 AC10 `rancher-agent:v2.16.0` (`7c3a96a0...` / index `c40cf8d0...`).
   - Exact inventory of any newly created Rancher system namespaces/pods/RBAC/CRDs/webhooks (confirming zero optional stacks, zero unattended upgrades, `continuous-delivery=false`, zero `GitRepo`/`HelmOp` objects).
   - Byte-for-byte preservation of all **28 Bound PVCs** (UIDs & PV bindings), all **23 pre-existing namespaces**, all **18 k8s + 6 Calico NetworkPolicies**, and existing workload health.
   - Representative Rancher API admin read operations against `c-ncwst` via sole Administrator Keycloak-backed session; verify zero deputy / unentitled cluster bindings.

## 3. Signing & Execution Commands

```bash
# 1. Administrator signs Stage P6 decision (4-hour UTC window)
./eng/cluster-management/sign_stage_p6_decision.sh

# 2. Execute bounded generic import & post-import verification
./eng/cluster-management/run_stage_p6_import.sh --apply
```
