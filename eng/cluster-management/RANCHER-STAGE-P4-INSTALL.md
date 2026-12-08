# Story 4.28 Stage P4 — Offline airgap K3s v1.36.7+k3s1 + Rancher v2.16.0 + Backup Operator install (Executed & Passed)

**Status: Executed and passed (2026-12-06). Stage P4 complete.** The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206/SHA256SUMS)) verified offline under namespace `hexalith-stage-p4-install` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `decision.json` SHA-256: `905f6454f4f37f7067c0183c22b1403247a2bb9fd7de8d241b8a2f3e2b21c300`
- `decision.json.sig` SHA-256: `cbe62f0d2242bd53c5dac158bb8ee72e5df14c0ab85cd4d5a165becee5ff06db`
- Verified execution outcome ([result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p4-install-20261206/result.json), SHA-256 `fd107b0c6f106dd8e86965dd3e65ed753606a9ad852cb142adb39355e14b6c7b`, `status: passed`):
  - **K3s `v1.36.7+k3s1`** running single-node SQLite airgap on `rancher-mgmt` (`Ready`, independent native kubeconfig saved outside Git in `~/.config/hexalith/rancher-mgmt-k3s.kubeconfig` mode `0600`).
  - **Rancher Community `v2.16.0`** (`cattle-system`, `replicas=1`, `ingress.tls.source=secret`, `privateCA=true`, bootstrap password in `~/.config/hexalith/rancher-bootstrap.secret` mode `0600` outside Git) answering **`https://rancher.mgmt.hexalith.com/ping` → `pong`** verified against Private Root CA (`ca.crt` SHA-256 `cb783fcf...`).
  - **Backup Operator `111.0.0+up12.0.0`** (`cattle-resources-system`, `imagePullPolicy=IfNotPresent`) deployed and `1/1 Running`.
  - All realized internal Rancher system-chart images (`rancher-webhook`, `fleet`, `fleet-agent`, `system-upgrade-controller`, `turtles`, `cluster-api-controller`) cross-verified against `rancher-images-digests-linux.txt`, scanned with Trivy `0.77.0`, and imported into K3s containerd offline.
  - **`node1` production workload cluster completely untouched:** `Ready=True`, `25100m` CPU / `100391007951` B RAM allocatable, **28 Bound PVCs** unchanged.

Grounded in signed [Calico baseline](RANCHER-CALICO-BASELINE-DECISION.md), signed [placement policy](RANCHER-PLACEMENT-DECISION.md), verified [Stage P1](RANCHER-STAGE-P1-KUBELET.md), verified [Stage P2](RANCHER-STAGE-P2-VM.md), and signed [Stage P3 AC10 gate](RANCHER-STAGE-P3-ARTIFACTS.md). Downstream cluster import, Keycloak MFA / no-local-sign-in qualification, named native credential, legacy `jpiquot` cleanup, isolated restore, staging 4.14, and G1 remain separately gated.

## 1. Pre-staged offline artifacts & private CA TLS (kept outside Git)

- **Verified offline airgap bundle:** `$HOME/.config/hexalith/s428-stage-p4-bundle/` (mode `0700`, `SHA256SUMS` bound in Stage P4 `decision.json`):
  - `k3s` (`v1.36.7+k3s1`, SHA-256 `4fb5ac92de0e3a374e84120d2b4b593aa70e2b48a15a5f75fe5b609bf056122f`)
  - `images/k3s-airgap-images-amd64.tar.zst` (SHA-256 `c7b8304be598b57acfe2a992b84e0e51c683ce17f0a609d694405d202689d4a0`)
  - `helm` (`v3.22.1`, PGP-verified against `208DD36ED5BB3745A16743A4C7C6FBB5B91C1155`)
  - `rancher-2.16.0.tgz` (`d4d2f0cb...`), `rancher-backup-crd-111.0.0+up12.0.0.tgz` (`7e322440...`), `rancher-backup-111.0.0+up12.0.0.tgz` (`fd0dec56...`)
  - All 6 pinned `linux/amd64` Rancher/Backup container image tarballs (`rancher-server`, `rancher-assets`, `rancher-agent`, `rancher-shell`, `backup-restore-operator`, `kuberlr-kubectl`) loaded directly into K3s containerd — **100 % offline, zero Internet egress required on `rancher-mgmt`**.
- **Private Root CA & 1-year server certificate (outside Git, mode `0700`):** `$HOME/.config/hexalith/rancher-mgmt-tls/`
  - `ca.crt` (`CN=Hexalith Private Management Root CA`): SHA-256 `cb783fcf0eb0ee75ada2e64995b5ef00f34c942b1c07f7b6977f87694ac92cb3`
  - `tls.crt` (`CN=rancher.mgmt.hexalith.com`, `SAN=DNS:rancher.mgmt.hexalith.com`, valid `2026-12-06` → `2027-12-06`): SHA-256 `6765804e4cbff5dd6832893fc1a2e95b137e1fd7c5399558d7acc3020269efd7`
  - Private keys (`ca.key`, `tls.key`) remain strictly outside Git (`0600`); install `ca.crt` in your browser/OS trust store for private HTTPS access.

## 2. Exact Stage P4 actions inside `rancher-mgmt` (`10.250.28.2`)

1. Verify Stage P4 signed decision, active UTC window, bundle `SHA256SUMS`, and private SSH reachability to `jpiquot@10.250.28.2`.
2. Copy the verified offline bundle & TLS certs (`ca.crt`, `tls.crt`, `tls.key`) to `rancher-mgmt` and verify remote `SHA256SUMS`.
3. Install **K3s `v1.36.7+k3s1`** in single-node SQLite airgap mode (`INSTALL_K3S_SKIP_DOWNLOAD=true`, `/var/lib/rancher/k3s/agent/images/` pre-populated with `k3s-airgap-images-amd64.tar.zst` + the 6 Rancher/Backup image tarballs, `--tls-san rancher.mgmt.hexalith.com --tls-san 10.250.28.2 --write-kubeconfig-mode 0640`).
4. Create `cattle-system` Secrets:
   - `tls-rancher-ingress` (`tls.crt` + `tls.key`)
   - `tls-ca` (`cacerts.pem` = `ca.crt`)
5. Install **Rancher Community `v2.16.0`** via Helm `v3.22.1` (`--namespace cattle-system`, `hostname=rancher.mgmt.hexalith.com`, `replicas=1`, `ingress.tls.source=secret`, `privateCA=true`, generated bootstrap password saved ONLY in `$HOME/.config/hexalith/rancher-bootstrap.secret` mode `0600` outside Git).
6. Install **Backup Operator `111.0.0+up12.0.0`** (`rancher-backup-crd` then `rancher-backup` in `cattle-resources-system`).
7. Verify rollout readiness (`rancher` Deployment + `rancher-backup` Deployment), verify private CA-validated HTTPS `https://rancher.mgmt.hexalith.com/ping` returns `pong`, save independent native K3s kubeconfig to `$HOME/.config/hexalith/rancher-mgmt-k3s.kubeconfig` (`0600`, outside Git), and write sanitized `result.json`.

## 3. Signing & execution commands (after LAN route + DNS are active)

```bash
# 1. Sign Stage P4 packet (4-hour UTC window)
./eng/cluster-management/sign_stage_p4_decision.sh

# 2. Execute bounded offline airgap install on rancher-mgmt
./eng/cluster-management/run_stage_p4_install.sh --apply
```
