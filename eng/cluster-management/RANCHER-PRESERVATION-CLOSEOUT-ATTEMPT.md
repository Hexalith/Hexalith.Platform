# Story 4.28 Post-Import Preservation, Smoke, RBAC, CoreDNS & Runtime-Image Closeout Procedure

**Unsigned reference procedure. Grants no operational or acceptance authority.**

This procedure defines one bounded, read-only, Administrator-signed capture attempt (`hexalith-rancher-preservation-closeout`) from the allowlisted operator workstation to collect the remaining live evidence for **AC3, AC5–6** and the remaining **AC10** runtime-image / installed-OS items tracked in [closeout-readiness.md](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-readiness.md) and [rancher_closeout_audit.py](rancher_closeout_audit.py).

It makes zero persisted cluster mutations, creates no grants or tokens, restarts no workloads, and does not contact Rancher UI/API/proxy or release any operational or downstream gate.

## Proposed Administrator authorization

> I approve one read-only preservation, smoke, RBAC/admission, controller, CoreDNS, and containerd runtime-image/OS capture attempt in the attached exact scope for the named operator, workstation, direct native API origins, pinned SSH hosts, and UTC window. Server-side `dryRun=All` PSA checks and `SubjectAccessReview` queries must persist zero objects. Stop on identity, TLS/host-key, scope, status, budget, or custody failure. No mutation, Rancher proxy call, credential export, or follow-on attempt is authorized.

## Scoped evidence blocks

| Block | Surface & Method | Required verification & fail-closed checks |
| --- | --- | --- |
| **1. Post-import baseline application smoke** | Public HTTPS `GET` (system CA, no credentials, no redirects/retries) + direct native `node1` API `GET` | Compare against the signed [Hop 2 baseline](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md): Keycloak public `tache` OIDC discovery (`200`, exact issuer) and JWKS (`200`, non-empty `keys`), public `/realms/master` and master discovery (`404`), Forgejo `/api/v1/version` (`200`, matches `16.0.5+gitea-1.22.0`), `registry.hexalith.com/v2/` and `registry.tache.ai/v2/` (`401` with `WWW-Authenticate`); direct workload API status for `Cluster/keycloak-postgres` (`2/2`, healthy), `StatefulSet/hexalith-keys` (`3/3`), `ext-secrets-1-isolated` Pods with `daprd` sidecars, Velero `BackupStorageLocation` (`Available`) and `BackupRepository` (`Ready`), `TigeraStatus` (`6/6 Available`, zero `Degraded`), and zero unready workload Deployments/StatefulSets/DaemonSets. |
| **2. Effective RBAC, PSA & admission boundaries** | Direct native `node1` API `GET` + read-only `POST /apis/authorization.k8s.io/v1/subjectaccessreviews` + non-persisting `POST .../pods?dryRun=All` | Verify workload `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557` and `v1.36.7` first. Evaluate effective `SubjectAccessReview` permissions across application namespaces (`openbao`, `ext-secrets-1-isolated`, `hexalith-memories`, `forgejo`, `keycloak`) for `system:serviceaccount:cattle-system:cattle`, `system:serviceaccount:cattle-fleet-system:fleet-agent`, `system:serviceaccount:cattle-system:rancher-webhook`, sole Administrator `hexalith-admin-jpiquot-20261206` (positive control `allowed: true`), and `system:serviceaccount:default:default` (negative control `allowed: false`). Verify `restricted` Pod Security Admission on `openbao` and `ext-secrets-1-isolated` via `dryRun=All` (privileged Pod denied `403`, compliant restricted Pod admitted dry-run without persisting). Verify `ClusterRoleBinding` inventory contains zero human `cluster-admin` subjects outside the sole Administrator's native certificate (`hexalith-admin-jpiquot-20261206`) and sole Rancher admin ID (`u-bfz73pp7eg`), and project exact `ValidatingWebhookConfiguration` / `MutatingWebhookConfiguration` selectors and rules. |
| **3. Installed controllers, unattended upgrades & optional stacks** | Direct native `rancher-mgmt` K3s API `GET` (after verifying distinct management `kube-system` UID and `v1.36.7+k3s1`) + `node1` `Plan` check | Verify `management.cattle.io/v3/clusters/c-ncwst` reports generic `imported` driver (`rkeConfig`/`rke2Config`/`k3sConfig` absent, alerting/monitoring disabled, no unattended upgrade strategy); `Feature/continuous-delivery` is `false`; `0` `upgrade.cattle.io/v1` `Plan` objects on both clusters; `0` `GitRepo` and `0` `HelmOp` objects; `Bundle`/`BundleDeployment` limited strictly to internal Rancher agent/fleet-agent bundles targeting system namespaces only; `catalog.cattle.io/v1` `App` resources contain zero optional user/platform stacks outside reviewed base K3s/Rancher system charts (`rancher`, `rancher-webhook`, `fleet-crd`, `fleet`, `fleet-agent`, `fleet-agent-local`, `rancher-backup-crd`, `rancher-backup`, `rancher-turtles`, `rancher-turtles-crd`, `system-upgrade-controller`, `traefik`, `traefik-crd`). |
| **4. CoreDNS Corefile comparison** | Direct native `node1` API `GET /api/v1/namespaces/kube-system/configmaps/coredns` | Verify the authorized `rancher.mgmt.hexalith.com` (`10.250.28.2`) host entry appears once. Compare all remaining Corefile lines byte-for-byte against an optional Administrator-supplied pre-change baseline Corefile (`--baseline-corefile`). If no pre-change Corefile is supplied, record `unrelatedRulesStatus: "not-proven"` explicitly rather than assuming equivalence. |
| **5. Remaining AC10 containerd runtime images & installed guest OS** | Bounded read-only SSH (`StrictHostKeyChecking=yes`, `BatchMode=yes`, `IdentitiesOnly=yes`, pinned host keys) to `rancher-mgmt` (`10.250.28.2`) and `node1` (`192.168.1.30`) | Capture `k3s crictl images -o json` plus `/etc/os-release`, `uname -r`, and `/var/log/installer/media-info` (if present) on `rancher-mgmt`, and `crictl images -o json` on `node1`. Reconcile every management/Rancher/Fleet cached image (including removed Pods such as `rancher/shell` and preloaded airgap images not in current Pod status) against signed [P3 artifact-ledger.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/artifact-ledger.json), [management-image-archive-reconciliation.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/management-image-archive-reconciliation.json), and signed [s428-closeout-disposition-20261208](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-closeout-disposition-20261208/decision.json). Classify every image explicitly and fail closed on any unaccounted Rancher/management image or mismatched guest OS release. |

## Budgets, custody & stop conditions

- **Budgets:** Maximum **2 hours** UTC execution window, **12 seconds** per HTTP/API request, **20 seconds** per bounded SSH host command, **8 MiB** per API response, **2 MiB** per SSH command output, **0** retries, **0** redirects, **0** persisted writes.
- **Custody:** Request and evidence directories must be new, absolute, symlink-free, mode `0700`, and outside the Git checkout. Raw API responses, SSH command outputs, and private inputs are encrypted in memory with `age` (`0600`) and independently read back before continuing. Only sanitized digests, classifications, and outcomes (`acceptanceGranted: false`) are retained in Git.
- **One-shot claim:** `execute` atomically creates `evidence/` before its first network or SSH connection. A stopped, failed, or expired attempt cannot be replayed under the same signature.
- **No gate release:** Passing this capture updates evidence for **AC3, AC5–6** and the runtime-image/OS portion of **AC10** only. It does not release **AC4, AC13**, **AC7–8** running isolated restore, **AC9** final closeout, restored-manager reconnection, Story 4.14 staging, or G1.

## Prepare, sign, and execute commands

`prepare` and `check` run 100% offline with zero network or SSH connections:

```bash
python3 -B eng/cluster-management/rancher_preservation_closeout_capture.py prepare \
  --request-dir "$HOME/hexalith-management-evidence/s428-preservation-closeout-20261208-request" \
  --workload-kubeconfig "$HOME/.config/hexalith/node1-native-admin-20261206.kubeconfig" \
  --management-kubeconfig "$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig" \
  --prior-management-identity "$HOME/hexalith-management-evidence/s428-management-identity-20261206t230524z-request" \
  --custody "$CUSTODY_JSON" \
  --age "$AGE_BIN" \
  --node1-ssh "jpiquot@192.168.1.30" \
  --mgmt-ssh "jpiquot@10.250.28.2" \
  --known-hosts "$HOME/.ssh/known_hosts"
```

Optionally add `--baseline-corefile /path/to/pre-change-corefile.txt` to enable byte-for-byte comparison of unrelated CoreDNS rules (otherwise the capture records `unrelatedRulesStatus: "not-proven"`).

Review `scope.json` and `approval.json`, verify offline with `check`, then sign `approval.json` with the pinned Administrator SSH key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) under namespace `hexalith-rancher-preservation-closeout`:

```bash
ssh-keygen -Y sign -f "$ADMIN_SIGNING_KEY" \
  -n hexalith-rancher-preservation-closeout \
  "$REQUEST_DIR/approval.json"
chmod 600 "$REQUEST_DIR/approval.json.sig"
```

After signing, run `execute` with the same path flags within the approved UTC window.
