# Story 4.28 Pinned Rancher Management Stack & Recovery Runbook (AC9)

**Owner:** Administrator (`jpiquot@itaneo.com`, sole owner for capacity, access, currency, certificate renewal, monitoring, backup, and recovery; **no deputy authorized**).
**Scope & Handoff:** Story 4.28 establishes initial deployment, access isolation, generic import, named native credential cutover, legacy cleanup, immutable encrypted backups, and fenced isolated restore (`s428-stage-p1` through `s428-stage-p8`, all `status: passed` on 2026-12-06). **Epic 8** owns integrated backup cadence, retention, fencing, revocation, and RPO/RTO evidence; **Epic 9** owns recurring stack currency checks. Native workload business-data and external-etcd backups (`velero` / `scaleway-kube-green` + Story 4.1 external-etcd contract) remain strictly independent of Rancher.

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

## 2. Measured Initial Backup & Recovery Timings (`s428-stage-p8-backup-restore-20261206`)

| Operation | Measured Duration | Artifact Size & S3 Object Lock |
|---|---|---|
| Rancher Backup Operator encrypted backup (`rancher-resource-set-full`, 710 objects, 24 `aescbc` Secrets) | `5s` | `1.48 MB` (`.tar.gz.enc.aesgcm`), `COMPLIANCE` 30-day Object Lock |
| Native K3s hot online SQLite `.backup()` + config/TLS/token archive | `2s` | `11.01 MB` (`.tar.gz.aesgcm`), `COMPLIANCE` 30-day Object Lock |
| Native K3s SQLite decrypt + extract + `PRAGMA integrity_check` (2,952 `kine` rows) | `< 1s` | Verified `ok` + `config.yaml`, `token`, `client-ca.crt` intact |
| Fenced isolated restore (`docker --network=none`) + outer/inner decryption + 710-object invariant verification + off-site authority-lineage reconciliation | `1s` | All 5 live targets denied (`ENETUNREACH`); post-cut revocation verified; target kept fenced |

## 3. Pinned Operational Procedures

1. **Install & Upgrade (Airgap Only):**
   - Never pull unverified tags directly inside `rancher-mgmt` (Internet egress is denied by both host `nftables` and guest UFW).
   - Re-run the Stage P3 AC10 artifact/SBOM/Trivy verification gate ([RANCHER-STAGE-P3-ARTIFACTS.md](RANCHER-STAGE-P3-ARTIFACTS.md)) for any K3s, Rancher, Backup Operator, or Helm version bump before staging into `~/.config/hexalith/s428-stage-p4-bundle/` and upgrading via [RANCHER-STAGE-P4-INSTALL.md](RANCHER-STAGE-P4-INSTALL.md).
2. **Off-Node Encrypted Immutable Backup Runbook:**
   - Execute [run_stage_p8_backup_restore.sh](run_stage_p8_backup_restore.sh) (or its Part 1 + Part 2 shipper steps) using dedicated scoped Scaleway S3 credentials (`~/.config/hexalith/rancher-mgmt-s3.env`, `0600`) and independently custodied encryption keys (`~/.config/hexalith/s428-stage-p8-custody/`, `0600` — never inside Git, never stored on `rancher-mgmt` except the `aescbc` Secret).
   - Always verify `s3_immutable_backup.py verify-readback` (`lockMode=COMPLIANCE`, `remainingRetentionDays >= 29`, exact SHA-256) after every upload.
3. **Quarantined Isolated Restore & Authority-Lineage Reconciliation Runbook:**
   - **Never restore into live `rancher-mgmt` or reconnect to `node1` without a separate Administrator reconnection decision.**
   - Restore K3s SQLite/config/TLS/token and/or Rancher `.tar.gz.enc` into a strictly fenced network (`--network=none` or isolated VLAN with proven `ENETUNREACH`/drop to live `rancher-mgmt`, `node1`, and Keycloak).
   - Reconcile the restored backup cut sequence against the independently authenticated off-site S3 Administrator-signed authority ledger using `authority_lineage.py` (pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, namespace `hexalith-rancher-authority-ledger`). Any gap, fork, untrusted key, stale head, or unauthorized deputy keeps the restored manager **fenced and denied**.
   - Confirm `hide-local-auth-provider=true`, `user-4x8g2` disabled, `0` user local tokens, `continuous-delivery=false`, and all post-cut revocations applied before seeking a separate reconnection approval.
   - While manager restoration is pending, administer `node1` directly via the independent 1-year native kubeconfig (`~/.kube/config`, `CN=hexalith-admin-jpiquot-20261206`).
4. **Certificate & Credential Renewal Ownership (Sole Administrator):**
   - `rancher.mgmt.hexalith.com` private TLS server cert (`~/.config/hexalith/rancher-mgmt-tls/tls.crt`): expires **`2027-12-06`**.
   - `node1` named native admin client cert (`CN=hexalith-admin-jpiquot-20261206`): expires **`2027-12-06`** (issue new unique never-reused CN, verify zero `O` field, test revocation, then retire prior CRB).
   - Scaleway S3 IAM credentials (`~/.config/hexalith/rancher-mgmt-s3.env`) & Keycloak `rancher-mgmt` client secret (`~/.config/hexalith/rancher-keycloak-oidc.secret`): rotate per Epic 8/9 cadence.
