# Story 4.28 Pinned Rancher Management Stack & Recovery Runbook (AC9)

**Owner:** Administrator (`jpiquot@itaneo.com`, sole owner for capacity, access, currency, certificate renewal, monitoring, backup, and recovery; **no deputy authorized**).
**Scope & handoff.** The 2026-12-06 stage records document deployment, generic import, native credential cutover, legacy cleanup, encrypted backup readback, and fenced archive verification. They do not prove a running isolated manager restore. See the [closeout evidence review](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-evidence-review.md) for what remains open. Epic 8 owns integrated backup cadence, retention, fencing, revocation and RPO/RTO evidence. Epic 9 owns recurring stack currency. Native business-data backups and the Story 4.1 external-etcd recovery contract remain independent of Rancher.

## 1. Deployed Profile, Versions & Measured Limits (2026-12-06)

| Component | Exact Deployed Identity | License / Edition | Measured Baseline & Explicit Limits |
|---|---|---|---|
| Host placement | Bare-metal `node1` (`192.168.1.30`), KVM/QEMU/libvirt guest `rancher-mgmt` (`10.250.28.2`) on isolated routed `virbr-mgmt` (`10.250.28.0/29`, zero NAT, zero Internet egress) | Ubuntu Server 24.04.5 LTS amd64 | Single-node, **no HA**, shared host/power/NVMe failure domain with `node1` (explicitly accepted in `s428-placement-policy-20261206`). `node1` kubelet reserved `6700m` CPU / `26250Mi` RAM; workload allocatable `25100m` / `100391007951` B. |
| Guest allocation & measured use | `4 vCPU`, `16 GiB RAM`, `80.01 GiB` preallocated `qcow2` on shared root NVMe | — | Measured steady-state: `505m` CPU (`12%`), `2573Mi` RAM (`16%`, `13187 MiB` free), `19 GiB / 77 GiB` disk (`27%`), `rancher` pod `79m` CPU / `495Mi` RAM. |
| Management K3s | `v1.36.7+k3s1` single-node SQLite (`state.db` ~77 MiB), airgap install | Apache-2.0 (SQLite public domain) | Independent native kubeconfig outside Git: `~/.config/hexalith/rancher-mgmt-k3s.kubeconfig` (`0600`). |
| Rancher server | Community `v2.16.0` (`replicas=1`, `rancher/rancher-server@sha256:15347f51...`, fixes `CVE-2026-104623`), `continuous-delivery=false`, `hide-local-auth-provider=true` | Apache-2.0 (Community) | Private HTTPS `https://rancher.mgmt.hexalith.com` with Private Root CA (`ca.crt` SHA-256 `cb783fcf...`, server cert valid `2026-12-06` → `2027-12-06`, renewal owner: Administrator, no `cert-manager`). |
| Identity & MFA | Keycloak OIDC (`https://auth.tache.ai/realms/tache`, client `rancher-mgmt`, `Browser with 2FA` flow override, `accessMode=restricted`, sole principal `keycloakoidc_user://5eec1154-ae14-4041-8c08-3c51df8e5550`, `groupSearchEnabled=false`) | Apache-2.0 | Local sign-in disabled (`hide-local-auth-provider=true`, `/v3-public/localProviders/local?action=login` → `404`), bootstrap local `admin` (`user-4x8g2`) disabled, `0` user local API keys, sole admin `u-bfz73pp7eg`, zero deputy. |
| Downstream import | Generic import `c-ncwst` (`hexalith-node1`, `kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, Kubernetes `v1.36.7`), `rancher/rancher-agent:v2.16.0` (`sha256:c40cf8d0...` / `amd64` `sha256:7c3a96a0...`) | Apache-2.0 | `STRICT_VERIFY=true` against Private Root CA; all 28 Bound PVCs, 23 pre-existing namespaces, 18 k8s + 6 Calico NetworkPolicies unchanged; zero optional stacks; `0` `GitRepo` / `0` `HelmOp`. |
| Native workload access | Named 1-year client cert `CN=hexalith-admin-jpiquot-20261206` (zero `O`/group fields, valid `2026-12-06` → `2027-12-06`, dedicated unowned `ClusterRoleBinding/hexalith-native-admin-jpiquot-20261206` UID `63181d14-1d46-45ad-bedf-4c5256b92e42`) | Native Kubernetes | Direct CA-verified native API (`~/.kube/config` & `~/.config/hexalith/node1-native-admin-20261206.kubeconfig`, `0600`), 100% independent of Rancher. All 4 legacy `jpiquot` objects removed (`NotFound`). Renewal owner: Administrator (before `2027-12-06`). |
| Backup Operator | `111.0.0+up12.0.0` (`rancher/backup-restore-operator@sha256:d01cf5ce...`, `imagePullPolicy=IfNotPresent`, `local-path` 5Gi PVC) | Apache-2.0 | Encrypted `.tar.gz.enc` (inner `aescbc` Secrets + outer AES-256-GCM envelope) + separate K3s SQLite/config/TLS/token AES-256-GCM archive shipped off-node to Scaleway S3 `hexalith-rancher-mgmt-backups` (`fr-par`, **30-day `COMPLIANCE` Object Lock**). |

## 2. Measured Initial Backup & Archive Verification Timings (`s428-stage-p8-backup-restore-20261206`)

| Operation | Measured Duration | Artifact Size & S3 Object Lock |
|---|---|---|
| Rancher Backup Operator encrypted backup (`rancher-resource-set-full`, 710 objects, 24 `aescbc` Secrets) | `5s` | `1.48 MB` (`.tar.gz.enc.aesgcm`), `COMPLIANCE` 30-day Object Lock |
| Native K3s hot online SQLite `.backup()` + config/TLS/token archive | `2s` | `11.01 MB` (`.tar.gz.aesgcm`), `COMPLIANCE` 30-day Object Lock |
| Native K3s SQLite decrypt + extract + `PRAGMA integrity_check` (2,952 `kine` rows) | `< 1s` | Verified `ok` + `config.yaml`, `token`, `client-ca.crt` intact |
| Isolated archive check (`docker --network=none`) and inner decryption and 710-object invariant verification | `1s` | All five probed endpoints denied (`ENETUNREACH`). The outer decryption and off-site authority-lineage check ran separately. This is not a manager restore duration. |

## 3. Operational Procedures and Approval Boundaries

The original approvals are spent. Preserve the authorized byte digests and original receipts. Do not execute a historical runner or signing command as a standing procedure. In particular, the current P8 runner does not match the SHA-256 in the signed P8 decision. The instructions below describe the approved design and what a successor procedure needs to verify.

The [synthetic native restore lab](rancher_native_restore_lab.py) exercises the pinned K3s SQLite recovery path before any private restore is attempted. Run it on Linux with unprivileged user namespaces and the retained K3s executable from the P3 artifact ledger:

```bash
run-with-temp python3 -B eng/cluster-management/rancher_native_restore_lab.py /path/to/retained/k3s
```

The lab checks the binary digest, starts a new control plane in a loopback-only namespace and generates its own data and credentials. It snapshots SQLite while the source is running, removes the source, then boots the copy. It verifies canary identity and TLS trust, observes the pre-cut grant, and verifies HTTP 403 after replaying the synthetic revocation. Neither production input nor Rancher is used. This is not a running Rancher restore, a test of effective Rancher authority, or a recovery timing for the deployed manager.

1. **Install & Upgrade (Airgap Only):**
   - Never pull unverified tags directly inside `rancher-mgmt` (Internet egress is denied by both host `nftables` and guest UFW).
   - Use [the P4 installation record](RANCHER-STAGE-P4-INSTALL.md) for the deployed baseline, not as a tested upgrade procedure. For the next upgrade, bind the exact current and candidate tuple, vendor-supported hosting/import path, offline artifacts, renders, realized system and agent images, and source-specific upgrade sequence. Re-run the [Stage P3 AC10 artifact gate](RANCHER-STAGE-P3-ARTIFACTS.md) for those exact inputs.
   - Before changing the manager, verify decryptable Rancher and native K3s recovery points, independent native access to both APIs and the approved stop and forward recovery procedure. Qualify the exact candidate upgrade on a fenced target before requesting a live window. After an approved change, check private TLS, administrator MFA and local sign-in denial, version and image identities, agent health, workload protections and independent native access. Stop on drift or failed proof. Do not attempt an automatic downgrade, restore or reconnect.
2. **Off-Node Encrypted Immutable Backup Runbook:**
   - Use the first two parts of the [historical P8 runner](run_stage_p8_backup_restore.sh) as the procedure reference. For a fresh approved attempt, bind its exact reviewed successors, dedicated scoped storage identity and separate encryption/key custody. Retain the immutable Rancher application archive and distinct K3s hot SQLite/config/PKI/token archive independently. Never store their private inputs in Git.
   - Verify object version, `COMPLIANCE` lock, 30-day policy, exact ciphertext SHA-256 on independent readback, and independent decryption for each archive. The management archives must not replace business-data or external-etcd recovery.
3. **Quarantined Isolated Restore & Authority-Lineage Reconciliation Runbook:**
   - **Never restore into live `rancher-mgmt` or reconnect to `node1` without a separate Administrator reconnection decision.**
   - Verify bidirectional fencing on an approved isolated target independently of the files under restore. Prove refusal between that target and the live manager, downstream APIs and agents before starting restored services. With the exact pinned stack and isolated access, boot from the recovered native K3s datastore/configuration and separately verify a Rancher application restore against an isolated API. Check the restored state, private TLS, disabled local provider and exact permitted authority there. The P8 inspection used only a Python container and cannot substitute for either running restore.
   - Reconcile the restored backup cut sequence against the independently authenticated off-site S3 Administrator-signed authority ledger using `authority_lineage.py` (pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, namespace `hexalith-rancher-authority-ledger`). Any gap, fork, untrusted key, stale head, or unauthorized deputy keeps the restored manager **fenced and denied**.
   - Confirm `hide-local-auth-provider=true`, bootstrap local admin disabled, zero user local tokens, `continuous-delivery=false` and post-cut revocations applied. Exercise stale manager, agent and revoked-credential refusal against the isolated target. Verify that native authorized maintenance works directly while Rancher is unreachable. Record the observed outcomes and timings. Keep the recovered system fenced after testing.
4. **Certificate & Credential Renewal Ownership (Sole Administrator):**
   - `rancher.mgmt.hexalith.com` private TLS server cert (`~/.config/hexalith/rancher-mgmt-tls/tls.crt`): expires **`2027-12-06`**.
   - `node1` named native admin client cert (`CN=hexalith-admin-jpiquot-20261206`): expires **`2027-12-06`** (issue new unique never-reused CN, verify zero `O` field, test revocation, then retire prior CRB).
   - Scaleway S3 IAM credentials (`~/.config/hexalith/rancher-mgmt-s3.env`) & Keycloak `rancher-mgmt` client secret (`~/.config/hexalith/rancher-keycloak-oidc.secret`): rotate per Epic 8/9 cadence.
