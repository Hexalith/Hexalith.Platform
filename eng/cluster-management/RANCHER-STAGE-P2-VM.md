# Story 4.28 Stage P2 — `node1` management VM allocation & private connectivity

**Final verification passed on 2026-12-06. Launch authorization remains unverified.** The committed decision opened after the launch. A recovered earlier decision covered the launch time but bound different `user-data` from the retained launch ISO. Final verification establishes the observed VM and connectivity state, not authority for the launch. See the [closeout review](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-evidence-review.md) for the exact discrepancy.

The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/SHA256SUMS)) verified offline under namespace `hexalith-stage-p2-vm` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `decision.json` SHA-256: `838b3f990838781a95b81635a6a663d903918297f6c1ed60072410dcb2bd1b3d`
- `decision.json.sig` SHA-256: `d8196087d7b345d65bbc8dbcdab69915f0041488d4ef14195e46e215cc523809`
- Authorized UTC window: `2026-12-06T12:32:54Z` → `2026-12-06T16:32:54Z`
- Launch receipt ([launch-result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/launch-result.json), `launchedAtUtc: 2026-12-06T12:03:18Z`) and final verification ([result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/result.json), SHA-256 `263370ddb406ef0136b252b437d249247206a5f177841f958a83225f8825eefb`, `verifiedAtUtc: 2026-12-06T13:54:19Z`, `status: passed`):
  - `node1`: `Ready=True`, zero pressure, `25100m` CPU / `100391007951` B RAM allocatable, **28 Bound PVCs** unchanged.
  - `rancher-mgmt`: `running` (`Ubuntu 24.04.5 LTS`), `80.01 GiB` preallocated `qcow2` on shared root NVMe, `virbr-mgmt` active/autostart, `nftables` `inet hexalith_stage_p2_mgmt` loaded.
  - Connectivity & denial proofs: direct private key-only SSH (`passed`), password SSH refused (`passed`), unauthorized bridge-IP SSH dropped by guest UFW (`true`), Internet egress denied (`passed`), and internal DNS `rancher.mgmt.hexalith.com` resolved to guest IP (`resolved-matches-guest`).

The decision binds the signed [Path B Calico baseline](RANCHER-CALICO-BASELINE-DECISION.md), signed [placement policy](RANCHER-PLACEMENT-DECISION.md), and [Stage P1 kubelet closeout](RANCHER-STAGE-P1-KUBELET.md) (`result.json` SHA-256 `3f89ad5d3f6dc457ecae087bd1ff444581b9a8805f5bb913f7d497e2990d4a81`). Its scope was limited to Stage P2 host virtualization activation, management VM allocation, and first-boot and denial checks via [run_stage_p2_vm.sh](run_stage_p2_vm.sh) within the signed UTC window. The procedure below is historical. It is not authority to repeat Stage P2 or execute any later stage.

## 1. Workflow (keeping private endpoints & quotes strictly outside Git)

1. **Create private bindings file outside Git (mode `0600`):**
   ```bash
   ./eng/cluster-management/init_stage_p2_bindings.sh
   ```
   Edit `$HOME/.config/hexalith/s428-stage-p2-bindings.json` to fill your real private values:
   - `guest.adminSshAuthorizedKeys`, `guest.ubuntuIsoPath`, `guest.ubuntuIsoSha256` (Ubuntu Server 24.04 LTS amd64 official ISO digest)
   - `network.subnetCidr` / `hostBridgeIp` / `guestIp` (default proposal: `10.250.28.0/29`, host `10.250.28.1`, guest `10.250.28.2`, verified non-overlapping with `192.168.1.0/24` and cluster pod/service CIDRs)
   - `dnsAndCa.internalDnsServers` & `tlsCustodyPath`
   - `firewall.adminAllowedCidrs`, `downstreamAgentSourceCidrs`, `keycloakEndpointCidrs`, `ntpCidrs`, `backupEndpointCidrs`
   - `costAndBackup.electricityTariffEurPerKwh`, `backupProvider`, `backupBucket`, `estimatedMonthlyBackupCostEur`

2. **Validate & render Stage P2 artifacts offline (outside Git, mode `0700`):**
   ```bash
   python3 eng/cluster-management/stage_p2_vm.py render \
     --bindings "$HOME/.config/hexalith/s428-stage-p2-bindings.json" \
     --out-dir "$HOME/.config/hexalith/s428-stage-p2-rendered"
   ```
   [stage_p2_vm.py](stage_p2_vm.py) (SHA-256 `2b811af9f56dafeab34a4eb5953c90d5db23cb9756807df6668dd896e9075f68`) enforces fail-closed invariants (strict RFC 1918 `virbr-mgmt`, zero NAT/public route, zero CIDR overlap, zero OpenEBS disk path, full `80 GiB` preallocation, SSH key-only login, zero `0.0.0.0/0` firewall wildcards, `>= 30`-day immutable backup retention, positive electricity tariff) and outputs:
   - `virbr-mgmt.xml` (isolated routed libvirt network, no NAT, no DHCP)
   - `user-data` & `meta-data` (Ubuntu 24.04 LTS `autoinstall` + guest UFW default-DENY rules)
   - `host-firewall-virbr-mgmt.nft` (isolated `nftables` table `inet hexalith_stage_p2_mgmt` scoped strictly to `virbr-mgmt`; zero Calico/kube-proxy edits)
   - `virt-install-cmd.sh` (ISO SHA-256 check + full preallocated `80 GiB` qcow2 disk + `virt-install`)
   - `sanitized-summary.json` (scrubbed of private IPs/CIDRs/buckets/custody paths; binds only SHA-256 digests, cost totals, and policy booleans)

3. **Sign the sanitized Stage P2 authorization packet:**
   ```bash
   ./eng/cluster-management/sign_stage_p2_decision.sh \
     "$HOME/.config/hexalith/s428-stage-p2-rendered/sanitized-summary.json"
   ```
   Produces `_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/{decision.json,decision.json.sig,SHA256SUMS}` under namespace `hexalith-stage-p2-vm`.

## 2. Stage P2 execution & verification gates (after signing)

1. **Pre-flight on `node1`:** verify Stage P1 kubelet allocatable (`25100m` CPU / `100391007951` B RAM), `Ready=True`, 28 Bound PVCs, `>= 180 GiB` free on shared root NVMe (leaves >100 GiB beyond the 80 GiB preallocated disk), KVM `/dev/kvm` accessible, and zero existing `virbr-mgmt` network or `rancher-mgmt` domain.
2. **Host setup (non-disruptive):** start `libvirtd.service`, define/start/autostart `virbr-mgmt` from `virbr-mgmt.xml`, load `host-firewall-virbr-mgmt.nft` (`nft -f`), verify `node1` physical NIC and Calico/Kubernetes workloads stay untouched.
3. **Guest allocation & first boot:** verify Ubuntu Server 24.04 LTS amd64 ISO SHA-256, build NoCloud `cidata-seed.iso` from `user-data`/`meta-data`, preallocate `80 GiB` disk on shared root NVMe, run `virt-install`, wait for autoinstall completion and first boot.
4. **Connectivity & denial verification:**
   - Authorized private SSH (key-only) from admin workstation over LAN/VPN static route via `192.168.1.30` succeeds; password SSH is refused.
   - Internal DNS resolves `rancher.mgmt.hexalith.com` to the private guest IP (from admin workstation and workload cluster CoreDNS).
   - Unauthorized/non-allowlisted source and Internet ingress/egress are denied (verified by `nft` drop counters and guest `ufw` status).
   - `node1` remains `Ready=True`, zero pressure, 28 Bound PVCs unchanged.
5. **Explicit exclusions from Stage P2:** no K3s installation, no Rancher installation, no downstream cluster registration/import, no legacy `jpiquot` cleanup (those require Stage P3 artifact/SBOM requalification and separate signed decisions).
