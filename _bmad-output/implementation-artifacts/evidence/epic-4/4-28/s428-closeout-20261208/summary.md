# Story 4.28 Final Administrator Closeout Decision (`s428-closeout-20261208`)

- **Decision ID:** `s428-closeout-20261208`
- **Decided At (UTC):** `2026-12-08T14:17:55Z`
- **Approver / Principal:** Sole Administrator (`jpiquot@itaneo.com`, pinned SSH key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, zero deputies)
- **Signature Namespace:** `hexalith-rancher-story-4-28-closeout`
- **Decision SHA-256:** `12b55cac8023e07c0c10afb47a8b1312201ab532b2b97966c5f7eb8d27b0d140`
- **Signature SHA-256:** `4cad67097f74df227056663ca48cc8789cede5bef30cfa82f210a6204e76f103`
- **Procedure:** [RANCHER-STORY-4-28-CLOSEOUT.md](../../../../../eng/cluster-management/RANCHER-STORY-4-28-CLOSEOUT.md)

## Accepted Scope & Cryptographic Bindings

1. **Predecessors & Prior Signed Evidence:** Cryptographically binds both committed predecessors (`4-1/20261202t1310z-hop2` and `4-27/s427-accept-20261130t1623z`), all **18** prior signed Story 4.28 evidence folders, and all **8** pinned operational/recovery/upgrade/qualification runbooks.
2. **All Story 4.28 Acceptance Criteria (`AC1–AC13`):**
   - `AC1–2`: accepted (`s428-stage-p2-vm-20261206`, `s428-stage-p4-install-20261206`, `s428-stage-p6-import-20261206`, Dec 7 public/private denial & admin MFA captures, `s428-closeout-disposition-20261208`)
   - `AC3, AC5–6`: accepted (`s428-stage-p6-import-20261206`, `s428-preservation-closeout-20261208t104326z`)
   - `AC4, AC13`: accepted (`s428-stage-p5-auth-20261206`, `s428-rancher-admin-20261207t175214z`, `s428-auth-outage-closeout-20261208t113128z`)
   - `AC7–8`: accepted (`s428-stage-p8-backup-restore-20261206`, `s428-closeout-disposition-20261208`, `s428-running-restore-20261208t140254z`)
   - `AC9`: accepted by this signed Administrator decision (`s428-closeout-20261208`)
   - `AC10`: accepted for deployed tuple (`s428-stage-p3-artifacts-20261206`, `s428-stage-p4-install-20261206`, `s428-stage-p6-import-20261206`, `s428-closeout-disposition-20261208`, `s428-preservation-closeout-20261208t104326z`; any successor upgrade reopens AC10 via `rancher_successor_qualification.py`)
   - `AC11–12`: accepted (`s428-stage-p7a-native-cert-20261206`, `s428-stage-p7b-legacy-cleanup-20261206`)
3. **Deployed Profile, Ownership & Separate Timings:**
   - Single-node airgap KVM guest `rancher-mgmt` (`10.250.28.2`, `4 vCPU / 16 GiB RAM / 80.01 GiB preallocated qcow2`, Ubuntu Server `24.04.5 LTS`, K3s `v1.36.7+k3s1` SQLite, Rancher Community `v2.16.0` `replicas=1`, Backup Operator `111.0.0+up12.0.0`, Helm `v3.22.1`, Private Root CA `cb783fcf…`, generic import `c-ncwst` / `hexalith-node1` UID `b5860674-1d1e-4a3b-b413-e1bb3b9a4557`, `continuous-delivery=false`, `hide-local-auth-provider=true`).
   - Sole owner `jpiquot@itaneo.com` across capacity, access, currency, certificate renewal, monitoring, backup, and recovery (`0` deputies). Renewal/expiry dates: AC10 extra-image disposition `2027-03-08T00:00:00Z`; private TLS and named native admin certificates `2027-12-06`. Epic 8 owns integrated retention & RPO/RTO; Epic 9 owns recurring currency; native business-data and external-etcd backups remain independent.
   - Separate initial timings (not integrated Epic 8 RPO/RTO): Stage P8 initial backup `5s` Rancher app / `2s` native K3s (`1s` archive inspection only, not a running restore); AC7–8 isolated running restore `2.8s` native K3s / `83.05s` clean Rancher Backup Operator `Restore` CR + Rancher `v2.16.0` / `1.41s` off-site S3 authority-lineage reconciliation.

## Strict Gate Separation

| Gate | Status |
| --- | --- |
| `story428Acceptance` | **`true` (ACCEPTED)** |
| `liveOperations` | `false` (HELD) |
| `restoredManagerReconnection` | `false` (HELD — requires separate Administrator decision) |
| `staging414` | `false` (HELD — requires separate Story 4.14 approval) |
| `g1` | `false` (HELD — requires separate G1 decision) |
