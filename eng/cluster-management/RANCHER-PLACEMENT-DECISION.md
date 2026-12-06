# Story 4.28 signed offline Administrator decision — placement, reservation, and private-network policy

**Status: Signed and verified (2026-12-06). Offline placement-policy hold lifted.** The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/SHA256SUMS)) verified offline under namespace `hexalith-placement-policy` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `decision.json` SHA-256: `7c0153559afb74ecc93e11bd5c7919ec91dc03e29d76de08e99980c1bd09ea6c`
- `decision.json.sig` SHA-256: `c62f1a4aba2bdd725f36a1a8096233c53181b121aa2b003a01fe1edad36a3f2c`

This document records the sanitized placement, host-reservation, private-network, DNS/CA, firewall, and backup/cost policy choices for Story 4.28, grounded in the signed [Path B Calico baseline decision](RANCHER-CALICO-BASELINE-DECISION.md), the [placement assessment](RANCHER-PLACEMENT-ASSESSMENT.md), and the [Rancher design](RANCHER.md). It is **offline-only** and authorizes **zero** kubelet edits, libvirt activation, VM creation, firewall edits, or live host reads. Signing this policy lifts only the offline placement-design selection hold (`story-4.28-offline-placement-policy-selection`); Stage P1 (kubelet update), Stage P2 (private operational bindings in encrypted custody + VM allocation), Stage P3 (artifact/SBOM requalification), Rancher install/import, credential/legacy cleanup, isolated restore, Story 4.28 completion, staging 4.14, and G1 each remain separately gated.

## 1. Selected same-host resource and kubelet guardrail envelope (`node1`)

From the 2026-12-05 read-only [placement assessment](RANCHER-PLACEMENT-ASSESSMENT.md): `node1` (`192.168.1.30`) has 32 logical CPUs (16 physical cores), 125.7 GiB RAM, 780.2 GiB free on the shared root NVMe (separate from the OpenEBS NVMe), 13.29 CPU / 20.69 GiB current pod requests across 68 nonterminal bound pods, and a rootless Forgejo runner cgroup cap of 2 CPU / 8 GiB RAM.

| Control | Current observed state | Selected Story 4.28 setting | Rationale |
| --- | --- | --- | --- |
| Dedicated management guest | None | Ubuntu Server 24.04 LTS amd64 · `4 vCPU`, `16 GiB RAM`, `80 GiB` preallocated disk on shared root NVMe (not OpenEBS) | Matches approved small-tier design; preallocated disk avoids thin-provisioning surprise exhaustion on shared root. Single-node / same-host failure limitation stays explicit. |
| `kubeReserved` | `200m` CPU / `250Mi` RAM | Keep `200m` CPU / `250Mi` RAM | Existing baseline sufficient for kubelet/containerd overhead. |
| `systemReserved` | `200m` CPU / `250Mi` RAM | Raise to `6700m` CPU (`200m` OS + `4500m` VM/QEMU + `2000m` runner cap) and `26250Mi` RAM (`250Mi` OS + `18Gi` VM/QEMU + `8Gi` runner cap) | Protects both the management VM and the rootless runner from Kubernetes pod over-scheduling. Leaves ~`25.1` CPU / ~`92.9` GiB Kubernetes allocatable vs `13.29` CPU / `20.69` GiB current pod requests. |
| `evictionHard` | `memory.available<5%`, `pid.available<10%` (**no disk/inode guards**) | Add explicit shared-root guards: `nodefs.available<15%`, `nodefs.inodesFree<5%`, `imagefs.available<15%`, `imagefs.inodesFree<5%` (alongside existing memory/PID thresholds) | Partial `evictionHard` overrides drop kubelet defaults; explicit thresholds prevent container images, logs, or runner cache from starving the VM disk on shared root. |
| `evictionSoft` | `memory.available<10%` (2m) | Keep `memory.available<10%` (2m) **and add** `nodefs.available<20%` (5m) | Gives early warning and graceful eviction before hard pod eviction triggers on the shared root filesystem. |

## 2. Selected Administrator placement, network, DNS/CA, firewall, and backup/cost policy

Private endpoints, exact CIDRs/IPs, credentials, TLS keys, and provider billing specifics stay outside Git in encrypted owner custody; only sanitized policy selections are recorded here.

| # | Area | Selected policy (recommended baseline) | Private operational bindings retained outside Git (required before Stage P2 allocation) |
| --- | --- | --- | --- |
| 1 | **Placement choice** | **Same-host dedicated guest on `node1` (`192.168.1.30`)** using existing bare-metal AMD-V/KVM/QEMU/libvirt (no reboot, no hardware purchase). Single-node K3s (SQLite) + 1 Rancher replica, no HA, and **shared host/power/storage failure domain with production workloads explicitly accepted**; independent native break-glass access and off-node backups remain mandatory. | None beyond existing encrypted host-access custody. |
| 2 | **Guest network & address** | **Isolated routed libvirt bridge (`virbr-mgmt`)** on a dedicated private IPv4 subnet with **no NAT, no public IP, and no Internet ingress route**. Keeps `node1`'s physical NIC completely untouched (zero disruption to kubeadm/Calico) while guaranteeing direct `node1` ↔ guest connectivity for downstream agents; admin workstation reachability uses a static route via `192.168.1.30` on the LAN router / VPN. *(A pre-existing Linux LAN bridge `br0` is not created live on the active NIC; `macvtap`-only is excluded because it blocks direct host ↔ guest traffic.)* | Exact private guest IPv4/CIDR and gateway on `virbr-mgmt`, plus LAN router / VPN static-route record. |
| 3 | **Private DNS & CA** | **Internal DNS** resolves `rancher.mgmt.hexalith.com` to the private guest IP (internal LAN resolver for admin workstations/VPN, plus verified resolution from downstream workload cluster CoreDNS). **Private CA-supplied TLS** (`cacerts` + Kubernetes TLS Secret, **no `cert-manager`** on the management guest): reuse existing internal private CA if present, otherwise a dedicated offline private root CA (root key encrypted outside Git), issuing a 1-year server certificate for `rancher.mgmt.hexalith.com`. **Administrator is sole owner** of DNS, CA, and annual renewal. | Internal DNS resolver identity, private CA root digest/path, and separate encrypted `age` custody path (+ off-site encrypted copy) for the supplied TLS cert/key. |
| 4 | **Firewall source allowlist** | **Default DENY** in both directions. **Ingress to guest:** TCP `443` (Rancher UI/API + downstream agent tunnel) from **admin LAN/VPN CIDR + `node1` / downstream workload agents** only; TCP `22` (SSH) and TCP `6443` (native K3s API) from **admin workstation/LAN/VPN CIDR** only. Internet, staging, and unauthorized sources explicitly denied. **Egress from guest:** internal DNS (`UDP/TCP 53`), approved NTP (`UDP 123`), private Keycloak OIDC/MFA (`TCP 443`), off-node immutable backup storage (`TCP 443`), and approved OS/K3s/Rancher artifact mirrors/registries for install/upgrade windows only. | Exact admin LAN/VPN source CIDR(s), downstream agent source CIDR, and private Keycloak OIDC endpoint address. |
| 5 | **Operating cost & backup target** | **Hardware/licence CAPEX:** €0 (existing spare capacity on `node1` + Community Rancher/K3s/Ubuntu). **Electricity OPEX basis:** `10–30 W` estimated incremental draw = `87.6–262.8 kWh/year` × Administrator's actual electricity tariff (`€/kWh`; illustrative ~€18–€53/year at €0.20/kWh — real tariff bound before allocation). **Off-node immutable backup:** reuse the existing immutable S3 Object Lock off-node backup provider already used for external `etcd` / OpenBao recovery, isolated into a **dedicated bucket/prefix with separate scoped credentials and an independent encryption key**, with **30-day immutable daily retention**. | Actual electricity tariff (`€/kWh`), off-node S3 Object Lock provider/bucket identity, dedicated credential/encryption-key custody, and monthly/annual storage quote recorded before Stage P2 allocation. |

## 3. Pragmatic execution sequence once this placement policy is signed

Keep each live mutation narrowly scoped and independently verifiable:

1. **Stage P1 — Kubelet reservation & disk-eviction update (COMPLETED 2026-12-06):** Signed (`s428-stage-p1-kubelet-20261206`, `hexalith-stage-p1-kubelet`) and executed via [RANCHER-STAGE-P1-KUBELET.md](RANCHER-STAGE-P1-KUBELET.md); verified [result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p1-kubelet-20261206/result.json) confirms `Node.status.allocatable` updated to `25100m` CPU (`-6500m`) and `100391007951` B RAM (`-26000Mi`), `Ready=True`, pressure-free, all 28 Bound PVCs preserved, and `ConfigMap/kube-system/kubelet-config` synced.
2. **Stage P2 — Guest allocation & private connectivity (VM booted & host/firewall verified 2026-12-06; pending LAN static route & internal DNS record):** Signed (`s428-stage-p2-vm-20261206`) and launched via [RANCHER-STAGE-P2-VM.md](RANCHER-STAGE-P2-VM.md); verified [result.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p2-vm-20261206/result.json) confirms `rancher-mgmt` running Ubuntu 24.04.5 LTS on `80.01 GiB` preallocated `qcow2`, `virbr-mgmt` active/autostart, `nftables` `inet hexalith_stage_p2_mgmt` loaded, unauthorized bridge-IP SSH blocked by guest UFW, allowlisted LAN SSH banner verified, and `node1` Ready with 28 Bound PVCs unchanged.
3. **Stage P3 — Artifact requalification gate (SIGNED & VERIFIED 2026-12-06):** Signed (`s428-stage-p3-artifacts-20261206`, `hexalith-stage-p3-artifacts`) via [RANCHER-STAGE-P3-ARTIFACTS.md](RANCHER-STAGE-P3-ARTIFACTS.md) and [artifact-ledger.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/artifact-ledger.json) for Rancher Community `v2.16.0`, K3s amd64 `v1.36.7+k3s1`, Backup Operator `111.0.0+up12.0.0`, and PGP-verified Helm `v3.22.1`, with Trivy `0.77.0` CycloneDX SBOMs and CVE scans across all 14 pinned `linux/amd64` image digests (0 CRIT/0 HIGH on `rancher-agent:v2.16.0` and `backup-restore-operator:v12.0.0`).

## 4. Signed sanitized offline decision payload (reference copy)

The verified signed record is retained in [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json) (`decidedAtUtc: 2026-12-06T11:10:35Z`), with detached signature [decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/decision.json.sig) and checksum ledger [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-placement-policy-20261206/SHA256SUMS). The reference payload template below is retained verbatim for audit continuity (signed via [sign_placement_decision.sh](sign_placement_decision.sh)).

```json
{
  "schemaVersion": 1,
  "story": "4.28",
  "decisionId": "s428-placement-policy-20261206",
  "mode": "offline-placement-policy-selection",
  "approver": "Administrator",
  "principal": "jpiquot@itaneo.com",
  "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
  "signatureNamespace": "hexalith-placement-policy",
  "decidedAtUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "clusterIdentity": {
    "kubeSystemUid": "b5860674-1d1e-4a3b-b413-e1bb3b9a4557",
    "hostName": "node1"
  },
  "prerequisitesSha256": {
    "calico_baseline_decision_json": "9f97d6eec50a46f7e04f71cc5258e28135ec764759996aac1ea0e0291021250a",
    "calico_baseline_decision_md": "51b6b5c8454aa2f47ad3aae7ca6df42bcb00315d023110322a9bda1994f74ad5",
    "placement_assessment_md": "6b8042feab4f271efb7e7824640edecf91c3a527c092abfd8775fbab35a14e06"
  },
  "selectedEnvelope": {
    "placement": {
      "target": "node1-same-host-kvm-guest",
      "os": "Ubuntu Server 24.04 LTS amd64",
      "vcpu": 4,
      "memoryGiB": 16,
      "diskGiB": 80,
      "diskAllocation": "preallocated-on-shared-root-nvme-not-openebs",
      "highAvailability": false,
      "sharedFailureDomainAccepted": true
    },
    "kubeletGuardrails": {
      "kubeReserved": {
        "cpu": "200m",
        "memory": "250Mi"
      },
      "systemReserved": {
        "cpu": "6700m",
        "memory": "26250Mi",
        "breakdown": "200m/250Mi OS + 4500m/18Gi VM/QEMU + 2000m/8Gi rootless Forgejo runner cap"
      },
      "evictionHard": {
        "memory.available": "<5%",
        "pid.available": "<10%",
        "nodefs.available": "<15%",
        "nodefs.inodesFree": "<5%",
        "imagefs.available": "<15%",
        "imagefs.inodesFree": "<5%"
      },
      "evictionSoft": {
        "memory.available": "<10% (2m)",
        "nodefs.available": "<20% (5m)"
      }
    },
    "network": {
      "libvirtMode": "isolated-routed-bridge",
      "bridgeName": "virbr-mgmt",
      "natEnabled": false,
      "publicIpOrRoute": false,
      "physicalNicUnmodified": true,
      "adminReachability": "static-route-via-node1-on-lan-router-or-vpn",
      "privateAddressBindingLocation": "encrypted-owner-custody-outside-git-before-stage-p2"
    },
    "dnsAndTls": {
      "privateFqdn": "rancher.mgmt.hexalith.com",
      "dnsScope": "internal-lan-resolver-and-workload-coredns",
      "tlsMode": "private-ca-supplied-secret-no-cert-manager",
      "caStrategy": "reuse-existing-internal-private-ca-or-dedicated-offline-root-ca",
      "serverCertLifetime": "1-year",
      "owner": "Administrator",
      "keyCustody": "separate-encrypted-age-custody-outside-git-with-offsite-copy"
    },
    "firewall": {
      "defaultPolicy": "deny",
      "ingress": {
        "tcp443": [
          "admin-lan-or-vpn-cidr",
          "node1-downstream-workload-agents"
        ],
        "tcp22": [
          "admin-workstation-lan-or-vpn-cidr"
        ],
        "tcp6443": [
          "admin-workstation-lan-or-vpn-cidr"
        ]
      },
      "egress": [
        "internal-dns-53",
        "approved-ntp-123",
        "private-keycloak-oidc-443",
        "off-node-immutable-backup-443",
        "approved-artifact-mirrors-for-install-upgrade-windows"
      ],
      "privateCidrBindingLocation": "encrypted-owner-custody-outside-git-before-stage-p2"
    },
    "costAndBackup": {
      "hardwareAndLicenceCapexEur": 0,
      "estimatedIncrementalPowerWatts": "10-30",
      "estimatedAnnualEnergyKwh": "87.6-262.8",
      "actualTariffBindingLocation": "encrypted-owner-custody-outside-git-before-stage-p2",
      "offNodeBackupTarget": "reuse-existing-immutable-s3-object-lock-provider-with-dedicated-bucket-credentials-and-independent-encryption-key",
      "immutableRetention": "30-days-daily",
      "actualProviderQuoteBindingLocation": "encrypted-owner-custody-outside-git-before-stage-p2"
    }
  },
  "liveOperationsAuthorized": false,
  "holdsReleased": [
    "story-4.28-offline-placement-policy-selection"
  ],
  "holdsRetained": [
    "story-4.28-stage-p1-kubelet-reservation-execution",
    "story-4.28-stage-p2-private-bindings-and-guest-allocation",
    "story-4.28-artifact-requalification-and-sbom-gate",
    "story-4.28-rancher-installation-and-import",
    "story-4.28-named-native-credential-and-legacy-cleanup",
    "story-4.28-isolated-management-restore",
    "story-4.28-completion",
    "story-4.14-staging-foundation",
    "g1"
  ]
}
```

### Detached signing and offline verification commands

```bash
# Sign with the pinned Administrator key (produces decision.json.sig)
ssh-keygen -Y sign -f <path-to-admin-signing-key> -n hexalith-placement-policy decision.json

# Verify offline against the independently retained allowed_signers file
ssh-keygen -Y verify -f <path-to-allowed-signers> -I jpiquot@itaneo.com -n hexalith-placement-policy -s decision.json.sig < decision.json
```
