# Story 4.28 Stage P8 — Encrypted Immutable Scaleway S3 Backups, Native K3s SQLite Backup, Fenced Isolated Restore & Signed Authority-Lineage Verification (AC7, AC8)

**Status: Prepared — awaiting Scaleway S3 bucket/credentials (`~/.config/hexalith/rancher-mgmt-s3.env`) and Administrator detached SSH signature (`hexalith-stage-p8-backup-restore`).**

Grounded in verified [Stage P4](RANCHER-STAGE-P4-INSTALL.md), [Stage P5](RANCHER-STAGE-P5-AUTH.md), [Stage P6](RANCHER-STAGE-P6-IMPORT.md), [Stage P7A](RANCHER-STAGE-P7A-NATIVE-CERT.md), and [Stage P7B](RANCHER-STAGE-P7B-LEGACY-CLEANUP.md). Covers **AC7** and **AC8** (feeding directly into **AC9** Story 4.28 closeout).

## 1. Architecture (100% Airgap Preserved on `rancher-mgmt`)

- **`rancher-mgmt` remains strictly airgapped** (zero Internet egress, zero NAT on `virbr-mgmt`, zero S3 credentials stored on `rancher-mgmt`).
- **Two distinct encrypted off-node backup streams** (independent encryption keys stored outside `rancher-mgmt` and outside Git under `~/.config/hexalith/s428-stage-p8-custody/`, mode `0600`):
  1. **Rancher management-app backup (`rancher-backup` operator `111.0.0+up12.0.0`):** `Backup` CR (`rancher-resource-set-full`) encrypted with AES-256-CBC (`EncryptionConfiguration` key held separately outside `rancher-mgmt`), written to local `local-path` PVC, shipped off-node via SigV4 HTTPS to Scaleway S3 `https://s3.fr-par.scw.cloud/hexalith-rancher-mgmt-backups` with **30-day S3 Object Lock (`COMPLIANCE`)**, and independently read back & verified.
  2. **Native K3s SQLite/config/CA/token backup:** consistent hot online SQLite `.backup()` of `/var/lib/rancher/k3s/server/db/state.db` + `/etc/rancher/k3s/config.yaml` + `/var/lib/rancher/k3s/server/token` + `/var/lib/rancher/k3s/server/tls/` + Private CA/TLS certs, AES-256-GCM encrypted with a separate key, shipped to `hexalith-rancher-mgmt-backups` with **30-day Object Lock**, independently read back, decrypted, and verified via `sqlite3 PRAGMA integrity_check` + `kine` row inspection.
- **Administrator-signed authority-lineage ledger (`authority_lineage.py`, 6 unit tests passing):**
  - Signed by Administrator (`jpiquot@itaneo.com`, pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, namespace `hexalith-rancher-authority-ledger`) in private custody (`~/.config/hexalith/s428-authority-ledger/`) and mirrored off-site to Scaleway S3 `hexalith-rancher-mgmt-backups/authority-ledger/` with **30-day Object Lock**:
    - `seq 1`: Genesis sole Administrator (`jpiquot@itaneo.com`, `u-bfz73pp7eg` + `CN=hexalith-admin-jpiquot-20261206`, `deputyAuthorized: false`).
    - `seq 2`: Pre-cut drill grant (`s428-p8-canary-grant`, recorded prior to backup cut).
    - `seq 3`: Post-cut revocation (`s428-p8-canary-grant`, recorded after backup cut).
- **Fenced isolated restore (`docker --network=none`, zero external reachability):**
  - Proves live `rancher-mgmt` (`10.250.28.2`), `node1` API (`192.168.1.30:6443`), Keycloak (`192.168.1.30:443`), and Internet (`1.1.1.1:443`) are all unreachable (`ENETUNREACH`).
  - Independently decrypts the S3-downloaded Rancher `.tar.gz.enc` archive using the separately held `EncryptionConfiguration` key, confirms `hide-local-auth-provider=true`, `keycloakoidc` `accessMode=restricted` (sole admin), `user-4x8g2` disabled, zero user local tokens revived, `continuous-delivery=false`, `c-ncwst` present, and zero downstream business PVCs or external etcd inside the backup.
  - Simulates primary source loss by reconciling the backup cut (`seq 2`) solely against the independently authenticated S3 off-site lineage head (`seq 3`), proving post-cut revocation denies `s428-p8-canary-grant`, zero deputy appears, and tampered/gapped/stale lineage fails closed.
  - Keeps the restored target strictly **FENCED** (zero reconnection to `node1`).
- **Native continuity:** Proves direct native `node1` administration via 1-year `CN=hexalith-admin-jpiquot-20261206` works independently of Rancher (`kube-system` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `node1` `Ready=True`, 28 Bound PVCs, `velero` BSL `Available`).

## 2. Administrator Prerequisites & Signing Commands

1. **Ensure dedicated Scaleway S3 bucket `hexalith-rancher-mgmt-backups` exists in `fr-par` with Object Lock enabled** and save dedicated scoped Scaleway IAM S3 credentials outside Git (`mode 0600`):
   ```bash
   umask 077 && cat > ~/.config/hexalith/rancher-mgmt-s3.env <<'EOF'
   S3_ENDPOINT=https://s3.fr-par.scw.cloud
   S3_REGION=fr-par
   S3_BUCKET=hexalith-rancher-mgmt-backups
   S3_ACCESS_KEY_ID=<SCOPED_ACCESS_KEY>
   S3_SECRET_ACCESS_KEY=<SCOPED_SECRET_KEY>
   EOF
   ```
2. **Sign Stage P8 decision + initial 3-event authority ledger (4-hour UTC window):**
   ```bash
   ./eng/cluster-management/sign_stage_p8_decision.sh
   ```
3. **Execute Stage P8 end-to-end backup, off-node readback, fenced isolated restore & authority-lineage verification:**
   ```bash
   ./eng/cluster-management/run_stage_p8_backup_restore.sh --apply
   ```
