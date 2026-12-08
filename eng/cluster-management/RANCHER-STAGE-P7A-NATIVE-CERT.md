# Story 4.28 Stage P7A — Named 1-Year Native Administrator Client Certificate & Revocation Qualification (AC11)

**Status: Prepared — awaiting Administrator detached SSH signature (`hexalith-stage-p7a-native-cert`).**

Grounded in verified [Stage P5](RANCHER-STAGE-P5-AUTH.md) and verified [Stage P6](RANCHER-STAGE-P6-IMPORT.md) (`result.json` `status: passed`). Covers **AC11** only. **Exact cleanup of the 4 retained legacy `jpiquot` objects (Stage P7B / AC12) remains strictly held** and requires a **separate** Administrator signature only after Stage P7A replacement native access and revocation qualification pass.

## 1. Exact Certificate & Binding Specification

- **Unique, never-reused Common Name (CN):** `hexalith-admin-jpiquot-20261206`
- **Organization (`O`) / Group attributes:** **None** (strictly `/CN=hexalith-admin-jpiquot-20261206`; excludes `system:masters`, `kubeadm:cluster-admins`, and all group grants).
- **Issuance path:** Native Kubernetes `certificates.k8s.io/v1` `CertificateSigningRequest` (`signerName: kubernetes.io/kube-apiserver-client`, `usages: ["client auth"]`, `expirationSeconds: 31536000` = **1 year / 365 days**), verified against `node1`'s native cluster CA.
- **Private custody (strictly outside Git):**
  - Key & cert directory: `~/.config/hexalith/node1-native-admin-20261206/` (`mode 0700`, key `0600`)
  - Independent native kubeconfig: `~/.config/hexalith/node1-native-admin-20261206.kubeconfig` (`mode 0600`, direct CA-verified API endpoint, zero Rancher proxy dependency)
- **Dedicated unowned `ClusterRoleBinding`:** `hexalith-native-admin-jpiquot-20261206` (`ownerReferences: null`, `roleRef: ClusterRole/cluster-admin`, `subjects: [{kind: User, name: hexalith-admin-jpiquot-20261206}]`) — sole administrative grant for this identity.

## 2. Exact Qualification Sequence (Zero Legacy Cleanup)

1. Verify signed Stage P7A decision, active UTC window, and `node1` baseline (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `Ready=True`, 28 Bound PVCs).
2. Generate ECDSA P-256 private key and CSR with subject `/CN=hexalith-admin-jpiquot-20261206` (no `O` field), submit & approve 1-year `CertificateSigningRequest` (`31536000s`), verify X.509 subject/no-`O`/1-year validity/CA chain, assemble independent native kubeconfig, and remove the transient CSR object.
3. **Zero-group-grant proof (pre-binding):** Confirm `auth can-i '*' '*'` returns **`no`** and `get ns kube-system` is **Forbidden** before the dedicated CRB exists.
4. **Grant & administration proof:** Create unowned `ClusterRoleBinding/hexalith-native-admin-jpiquot-20261206`; verify `auth can-i '*' '*'` returns **`yes`** and direct native administration succeeds.
5. **Revocation proof (AC11):** Delete `ClusterRoleBinding/hexalith-native-admin-jpiquot-20261206` while existing independent native access remains intact; immediately prove `auth can-i '*' '*'` returns **`no`** and `get ns kube-system` returns **Forbidden**.
6. **Final binding readback & administration proof:** Recreate `ClusterRoleBinding/hexalith-native-admin-jpiquot-20261206`, verify it is the sole ClusterRoleBinding referencing `hexalith-admin-jpiquot-20261206` with zero `ownerReferences`, verify direct native administration (`kube-system` UID, `node1` `Ready=True`, 28 Bound PVCs unchanged), and write sanitized `result.json` + `SHA256SUMS`.
7. **Zero legacy mutations:** All 4 retained `jpiquot` objects remain untouched pending the separate Stage P7B decision.

## 3. Signing & Execution Commands

```bash
# 1. Administrator signs Stage P7A decision (4-hour UTC window)
./eng/cluster-management/sign_stage_p7a_decision.sh

# 2. Execute named 1-year certificate issuance & revocation qualification
./eng/cluster-management/run_stage_p7a_native_cert.sh --apply
```
