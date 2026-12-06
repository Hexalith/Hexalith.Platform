# Story 4.28 Stage P3 — Rancher Community v2.16.0 / K3s v1.36.7+k3s1 artifact & SBOM gate (Signed)

**Status: Signed and verified (2026-12-06). AC10 artifact & SBOM gate lifted.** The Administrator's detached SSH signature on [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/decision.json) ([decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/decision.json.sig), [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/SHA256SUMS)) verified offline under namespace `hexalith-stage-p3-artifacts` for `jpiquot@itaneo.com` with pinned key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`:

- `artifact-ledger.json` SHA-256: `167a3ea1448eb015e0cf5ae1975e033434b19c3a96ad9fb4bcd5deec4f134ba4`
- `decision.json` SHA-256: `18f602122de9d891162b422c9b79a56ce6b0ad3bc3f129d0a4d74c9a5218f11c` (`decidedAtUtc: 2026-12-06T13:02:39Z`)
- `decision.json.sig` SHA-256: `735dd5707dee24b3e5e01b05a232c299a2e68ecc197ced35839b34c18e7dc767`

All 6 management/backup binaries & charts and all **14 rendered/bundled `linux/amd64` container images** have been independently verified, cross-checked against official publisher checksums/digests, and scanned with pinned **Trivy `0.77.0`** (`aquasec/trivy@sha256:6c905f47039ccead7e05e9c452b9a880e02d5a410d7eb6b70fa71fd9f7f54a36`, VulnerabilityDB v2 `UpdatedAt: 2026-12-06T07:04:57Z`) for both CycloneDX SBOMs and CVEs. Complete machine-readable evidence is committed in [artifact-ledger.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/artifact-ledger.json); full CycloneDX SBOM and Trivy JSON payloads are retained outside Git in owner custody. **This gate is offline-only and authorizes zero live K3s/Rancher installation or cluster import.**

## 1. Selected Community execution tuple (superseding dated 4.26 planning tuple)

| Component | Selected version | Release date | Exact SHA-256 / OCI digest | Provenance verification |
| --- | --- | --- | --- | --- |
| **Rancher Community** | `v2.16.0` (excludes `2.15.2` & Prime-only `2.15.4`; fixes `CVE-2026-104623`; supports K8s `v1.35`–`v1.37`) | `2026-11-30` | Chart `rancher-2.16.0.tgz`: `d4d2f0cb4e6bdf1a797dfa416a375830594fa31eea04283a764a9a9ce3c849b7` | Matches `releases.rancher.com/server-charts/stable/index.yaml`; all 6 images match `rancher-images-digests-linux.txt` (`91bbb8e1...`) |
| **K3s (amd64, SQLite)** | `v1.36.7+k3s1` (exact K8s version parity with `node1` `v1.36.7`) | `2026-12-02` | Binary `k3s`: `4fb5ac92de0e3a374e84120d2b4b593aa70e2b48a15a5f75fe5b609bf056122f` · Airgap `.tar.zst`: `c7b8304be598b57acfe2a992b84e0e51c683ce17f0a609d694405d202689d4a0` | Matches official GitHub `sha256sum-amd64.txt` |
| **Backup CRD chart** | `111.0.0+up12.0.0` | `release-v2.16` | OCI `sha256:9f5cd70066e159e6c664210688cbd650a729b4540f2685e4edfb865df4b4ab72` · `.tgz`: `7e322440f2a681a7ee99d9027001d01b0e6ca733f21303263e08f279eb8c8f61` | Pulled by immutable OCI digest from `registry.suse.com/rancher/catalog/rancher-backup-crd` |
| **Backup Operator chart** | `111.0.0+up12.0.0` (`v12.0.0`) | `release-v2.16` | OCI `sha256:f00c508d66548281c0d9336230898077f427f4d0eb383a099e4ab61bf51125f6` · `.tgz`: `fd0dec56c2e73c613db21b55ae7982ea8d3be1a6d60094dd519e461c4df326d4` | Pulled by immutable OCI digest from `registry.suse.com/rancher/catalog/rancher-backup` |
| **Management Helm** | `v3.22.1` | `2026-10-15` | `helm-v3.22.1-linux-amd64.tar.gz`: `896cf63684a42a723d61c980369d6e588330927deb13676ca0d85006dd6da0ea` | **Cryptographic PGP signature verified** against official Helm signing key `208DD36ED5BB3745A16743A4C7C6FBB5B91C1155` (`helm/helm/main/KEYS`) |

## 2. Digest-bound SBOM & vulnerability scan inventory (all 14 images, `linux/amd64`)

Rendered with Helm `v3.22.1` using Story 4.28 values (`hostname=rancher.mgmt.hexalith.com`, `replicas=1`, `ingress.tls.source=secret`, `privateCA=true`):

| # | Image | `linux/amd64` digest | SBOM components | CRIT | HIGH | MED | LOW | Scope / AC10 risk note |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1 | `rancher/rancher-server:v2.16.0` | `sha256:15347f51debf...` | 971 | **1** | 7 | 12 | 4 | Private VM only. 1 CRIT (`CVE-2026-54680` in `kube-logging/logging-operator`) and Harvester/KubeVirt HIGHs are unused optional stacks explicitly disabled by Story 4.28. |
| 2 | `rancher/rancher-assets:v2.16-20261126T1714Z` | `sha256:cf860889582d...` | 22 | 0 | 1 | 0 | 0 | Private VM only (`libpcre2` SLE update). |
| 3 | `rancher/rancher-agent:v2.16.0` | `sha256:7c3a96a0cd38...` | 568 | **0** | **0** | 1 | 0 | **Runs on `node1` workload cluster — 0 CRIT, 0 HIGH.** |
| 4 | `rancher/shell:v0.9.1` | `sha256:9c868fd68866...` | 936 | 0 | 3 | 1 | 0 | Private VM admin shell only (`libpcre2` + unfixed `blakesmith/ar`). |
| 5 | `rancher/backup-restore-operator:v12.0.0` | `sha256:d01cf5cef03c...` | 110 | **0** | **0** | **0** | **0** | Clean (0 CVEs). |
| 6 | `rancher/kuberlr-kubectl:v9.0.6` | `sha256:62395340445a...` | 414 | 0 | 2 | 0 | 0 | Private VM backup helper (`libpcre2`). |
| 7 | `rancher/klipper-helm:v0.14.0-build20261106` | `sha256:684e99101287...` | 385 | 0 | 2 | 3 | 0 | Private VM K3s bundle (`busybox` Alpine). |
| 8 | `rancher/klipper-lb:v0.4.18` | `sha256:29728ee626d5...` | 23 | 0 | 2 | 0 | 0 | Private VM K3s bundle (`busybox` Alpine). |
| 9 | `rancher/local-path-provisioner:v0.0.37` | `sha256:c3f2c60ee249...` | 55 | 0 | 17 | 15 | 1 | Private VM K3s bundle (Go 1.26.5 stdlib/x-net; no external exposure). |
| 10 | `rancher/mirrored-coredns-coredns:1.15.0` | `sha256:3429e3bbffb1...` | 204 | 0 | 12 | 9 | 0 | Private VM K3s DNS; 11/12 HIGHs are Go pseudo-version (`v0.0.0-20261021...`) false positives on CoreDNS 1.15.0. |
| 11 | `rancher/mirrored-library-busybox:1.38.0` | `sha256:f97baa533a26...` | 0 | **0** | **0** | **0** | **0** | Clean (0 CVEs). |
| 12 | `rancher/mirrored-library-traefik:3.7.19` | `sha256:44b61e76a251...` | 380 | 0 | 7 | 12 | 10 | Private VM ingress behind `virbr-mgmt` + UFW + `nftables` + Keycloak MFA. |
| 13 | `rancher/mirrored-metrics-server:v0.9.1` | `sha256:4dbfba731a02...` | 114 | 0 | 6 | 12 | 3 | Private VM K3s metrics (`grpc`/`x-net`). |
| 14 | `rancher/mirrored-pause:3.10.2` | `sha256:412c4a7219cb...` | 0 | **0** | **0** | **0** | **0** | Clean (0 CVEs). |

*(Full 64-char `indexDigest`, `amd64Digest`, SBOM SHA-256, scan SHA-256, and every CVE ID/fixed version are bound in [artifact-ledger.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/artifact-ledger.json).)*

## 3. Explicit AC10 Administrator provenance & residual-risk dispositions

Signing this gate records two explicit artifact-specific AC10 dispositions for the exact digests in `artifact-ledger.json`:

1. **Equivalent provenance for Community artifacts lacking upstream Cosign/PGP signatures:** Helm `v3.22.1` passed cryptographic PGP signature verification. Upstream Rancher Community (`docker.io/rancher/*`) and K3s Community GitHub binaries do not publish detached Cosign `.sig` or PGP signatures (Cosign signatures are Prime-only). Accept **equivalent HTTPS-publisher checksum + immutable registry/OCI digest cross-verification** for these exact 14 image digests, K3s `v1.36.7+k3s1`, and the 3 Helm charts.
2. **Residual vulnerability acceptance (private-VM-scoped, Epic 9 tracked):** Production-cluster `rancher-agent:v2.16.0` and `backup-restore-operator:v12.0.0` have **0 CRITICAL and 0 HIGH** CVEs. Accept residual risk for the exact pinned `rancher-server:v2.16.0` (`CVE-2026-54680` in unused `logging-operator` module) and private-VM K3s/helper HIGHs on the basis of: (a) latest published Community releases (`2026-11-30` / `2026-12-02`), (b) strict isolation inside `rancher-mgmt` behind `virbr-mgmt` + default-DENY `nftables`/UFW + zero Internet exposure + sole Administrator Keycloak MFA, and (c) mandatory recurring currency tracking in Epic 9. Any image digest or render drift reopens this gate.

## 4. Signed Stage P3 AC10 gate payload (reference copy)

Verified record retained in [decision.json](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/decision.json) (`decidedAtUtc: 2026-12-06T13:02:39Z`), [decision.json.sig](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/decision.json.sig), and [SHA256SUMS](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/s428-stage-p3-artifacts-20261206/SHA256SUMS) (signed via [sign_stage_p3_decision.sh](sign_stage_p3_decision.sh)).

```json
{
  "schemaVersion": 1,
  "story": "4.28",
  "decisionId": "s428-stage-p3-artifacts-20261206",
  "stage": "P3",
  "mode": "offline-ac10-artifact-and-sbom-qualification",
  "approver": "Administrator",
  "principal": "jpiquot@itaneo.com",
  "pinnedKeyFingerprint": "SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk",
  "signatureNamespace": "hexalith-stage-p3-artifacts",
  "decidedAtUtc": "<YYYY-MM-DDTHH:MM:SSZ>",
  "artifactLedgerSha256": "167a3ea1448eb015e0cf5ae1975e033434b19c3a96ad9fb4bcd5deec4f134ba4",
  "selectedTuple": {
    "rancherCommunity": "v2.16.0",
    "k3sAmd64": "v1.36.7+k3s1",
    "backupOperatorChart": "111.0.0+up12.0.0",
    "managementHelm": "v3.22.1",
    "renderedImageCount": 14,
    "productionAgentCritHighCount": 0
  },
  "ac10Dispositions": {
    "helmPgpSignatureVerified": true,
    "communityEquivalentProvenanceAccepted": true,
    "residualRiskAcceptedForExactPinnedDigests": true,
    "epic9CurrencyTrackingRequired": true,
    "reopenGateOnAnyDigestOrRenderDrift": true
  },
  "liveOperationsAuthorized": false,
  "holdsReleased": [
    "story-4.28-artifact-requalification-and-sbom-gate"
  ],
  "holdsRetained": [
    "story-4.28-rancher-installation-and-import",
    "story-4.28-named-native-credential-and-legacy-cleanup",
    "story-4.28-isolated-management-restore",
    "story-4.28-completion",
    "story-4.14-staging-foundation",
    "g1"
  ]
}
```
