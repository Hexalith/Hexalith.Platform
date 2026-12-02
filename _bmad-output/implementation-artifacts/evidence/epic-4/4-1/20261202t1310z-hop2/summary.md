---
attempt_id: '20261202t1310z-hop2'
closeout_packet_id: '20261202t1310z-hop2-closeout'
classification: 'sanitized summary of operational records'
hop_1_outcome: 'pass'
hop_2_outcome: 'pass'
---

# Story 4.1 add-on upgrades, Hop 2 execution, and post-upgrade verification — 2026-12-02

`node1` is Ready and schedulable on Kubernetes **v1.36.7**, traversed sequentially from `v1.34.9` via `v1.35.11`. The API server, controller manager, scheduler, kubeadm, kubelet, kubectl, and kube-proxy all report `v1.36.7`. CoreDNS reports `v1.14.2`, containerd `2.3.3`, external etcd `3.6.5`, Calico `v3.32.4` (Tigera Operator `v1.42.8`), Velero `v1.19.0` (AWS plugin `v1.15.0`, chart `velero-12.2.5`), and OpenEBS LocalPV `4.6.0`. All 30 workload PVCs remain Bound with identical UIDs, PVs, and host paths (`b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b`).

Administrator approval of the final Hop 2 closeout records (`minor-hop-1.35-to-1.36.json`, `post-upgrade-health.json`, `upgrade-result.json`) and this sanitized summary is attested solely by detached `.sig` files under namespace `hexalith-upgrade` against the pinned Administrator key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`), verified by [verify_prerequisites.py](../../../../../../eng/kubernetes-upgrade/verify_prerequisites.py).

## Pre-Hop-2 recovery and add-on execution

- **Fresh Story 4.0 recovery (`20261202t082339z`):** All eight `hexalith-recovery` signatures and exact `validation/validation.json` bindings verified against the pinned Administrator key; `backup-gate.json` (`bcd6a8b7de38b12976fdead9cd6ae101178882633767872f5b0e8cd4d54e32cd`) expires `2026-12-03T08:23:48Z` and `validation/validation.json` (`0a4557ad5679e5ad52734d4322c714a2c6b7139867d291bb85157f56b7531812`) passed. Under the signed `hop-gate-1.35-to-1.36.json` `story40ReuseDisposition`, the Administrator confirmed reuse of this same-day (~5.5h old, unexpired) Story 4.0 bundle because the Calico, Velero, and OpenEBS add-on upgrades did not mutate Keycloak, OpenBao, or Memories application data, and paired it with fresh post-add-on external etcd and `node1` encrypted recovery.
- **Pre-add-on etcd and node recovery (`20261202t091140z-etcd-node-recovery`):** Encrypted snapshot (`S3 COMPLIANCE` version `1796202759925650`) and node bundle (`1796202761585533`) passed immutable readback and isolated restore verification.
- **Calico `v3.31.3 → v3.32.4` / Tigera Operator `v1.40.3 → v1.42.8` (`20261202t0930z-addon-execution`):** Executed under Administrator-signed `calico-execution-release.json.sig`. All 32 CRDs preserved/Ready, all 9 running container image digests matched, all 6 `TigeraStatus` components Available/non-Degraded/non-Progressing, 3×60s stability samples passed, and `calico-postflight-verified.json` verified under Administrator signature.
- **Velero `v1.18.1 → v1.19.0` / AWS plugin `v1.15.0` (`20261202t0930z-addon-execution`):** Executed under Administrator-signed `velero-execution-release.json.sig` after accepted Calico postflight. All 13 CRDs preserved, BSL `Available`, BackupRepository `Ready`, and on-demand Kopia backup `forgejo-velero-1-19-postflight-20261202` completed with 0 errors and 0 warnings (23 items, 10,263,395,630 bytes).
- **OpenEBS LocalPV `4.4.0 → 4.6.0` (`20261202t1310z-openebs-4-6-0`):** Upgraded on `v1.35.11` with verified renders on both `v1.35.11` and `v1.36.7`. OpenEBS `4.6.0` did not use a separate standalone execution release; its manifest checksum ledger (`SHA256SUMS`) is bound via `addonPostflightEvidence.openebsV460SumsSha256` inside the Administrator-signed `hop-gate-1.35-to-1.36.json` alongside verified before-hop storage probes.

## Hop 2 gate and execution (`v1.35.11 → v1.36.7`)

- **Post-add-on recovery (`20261202t1310z-hop2/recovery`):** External etcd `3.6.5` snapshot (`rev=54391517`, `2,280` keys, `hashkv=3056168093`, S3 COMPLIANCE `1796219925435427`) passed fenced isolated restore with 3/3 matching non-secret canaries. Encrypted node recovery bundle (40/40 files, 6/6 PKI pairs, S3 COMPLIANCE `1796219927336282`) passed independent readback and isolated verification.
- **Signed gate and procedure:** Both `MAINTENANCE-V3.md.sig` and `hop-gate-1.35-to-1.36.json.sig` verified under `hexalith-upgrade` against the pinned Administrator key (`window: 2026-12-02T14:00:00Z–16:30:00Z`). The gate bound the exact Story 4.0 reuse disposition, add-on postflight digests, post-add-on etcd/node recovery, verified `v1.36.7` binary checksums, before-hop storage probes, and the `kubeadm-config` `dns.imageTag` update (`v1.13.1 → v1.14.2`). `MAINTENANCE-V3.md` was approved via detached Administrator signature covering its pinned bytes, matching the Hop 1 detached-approval pattern.
- **Quiesce, cordon, drain, and host upgrade:** Before-hop storage probes passed on `openebs-hostpath` and `openebs-hostpath-retain`. Terminal quiesce completed at `14:13:34Z`, cordon (`spec.unschedulable=true`) and drain exited `0` at `14:13:36Z` with only the 8 approved static-pod and DaemonSet pods remaining. Host upgrade installed verified `kubeadm`, `kubelet`, and `kubectl` `v1.36.7`, updated `kubeadm-config` `dns.imageTag` to `v1.14.2`, ran `kubeadm upgrade plan v1.36.7`, applied `kubeadm upgrade apply v1.36.7`, and restarted `kubelet`.
- **Cordoned verification and restoration:** While cordoned, Typha restored first to 1 Ready endpoint before Calico, CoreDNS (`v1.14.2`), kube-proxy (`v1.36.7`), aggregated APIs (`v1beta1.metrics.k8s.io`, `v3.projectcalico.org`), and cordoned scheduler-managed dynamic storage probes on both StorageClasses passed (`14:30:30Z`, PV absence verified; direct SSH verification of the two cordoned `/var/openebs/local/pvc-*` host directories was not re-run after closeout). `node1` was uncordoned, temporary tolerations were removed, and ordered restoration completed at `14:36:00Z`.

## Comprehensive post-upgrade verification (`20261202t1310z-hop2-closeout`)

All checks below ran non-destructively against live Kubernetes `v1.36.7` between `14:59:41Z` and `15:00:41Z`:

| Area | Verified outcome on `v1.36.7` |
| --- | --- |
| API & Pod Security Admission | Server `v1.36.7`; 139 `v1` CRDs (single served/storage version each); 5 admission webhook configurations (0 KubeSphere, all `v1`); both aggregated APIs `Available=True`; `openbao` (3/3 pods) and `ext-secrets-1-isolated` (8/8 pods, 5 `daprd` sidecars) passed `restricted` PSA server dry-run admission with privileged negative control denied; 0 `gitRepo` volumes; 0 `externalIPs`. |
| Keycloak & CNPG | `Cluster/keycloak-postgres` 2/2 ready (`Cluster in healthy state`) with 1 streaming standby at zero WAL lag; private OIDC discovery and admin API `200`; public `tache` OIDC discovery and JWKS `200`; public `/realms/master` and master discovery `404`. |
| OpenBao | `StatefulSet/hexalith-keys` (`2.6.2`) 3/3 initialized and unsealed voters sharing `raftCommittedIndex=6768`; ephemeral canary write, read, and permanent deletion passed with `0` retained values. |
| Memories | Redis (`keyCount=3`, digest `4c0ff800...`) and FalkorDB (`keyCount=0`, digest `fb8b0ed0...`) AOF/RDB healthy and durable digests identical to Hop 1 baseline; telemetry PostgreSQL same `systemIdentifier` (`7664502814637133851`) and `timeline=1` (`29` canary lines); 0 active workflows/inflight/lag (`keyListSha256=53d51b08...`); authenticated `memories` and `memories-mcp` `/ready` `200`, `/api/v1/tenants` `200` (0 tenants), absent-tenant search `403 TENANT_FORBIDDEN`. |
| Forgejo & runner | Forgejo `16.0.5+gitea-1.22.0` UI and `/api/v1/version` `200`; read-only `forgejo doctor check --run check-db-consistency` matched baseline (5 orphaned OAuth2AuthorizationCodes, 0 new warnings); `forgejo-runner` 1/1 Ready; 0 active cluster jobs. |
| Registries & workload census | `registry.hexalith.com` and `registry.tache.ai` both return `401` with `WWW-Authenticate`; 33 active Deployments, 5 preserved zero-replica Deployments, 9 StatefulSets, 5 DaemonSets, 3 restored CronJobs, Velero `forgejo-hourly` unpaused (BSL `Available`, BackupRepository `Ready`), 6/6 `TigeraStatus` Available, and 30/30 Bound PVCs matching pre-hop digest. |

## Evidence digests

All checksum ledgers verified cleanly with `sha256sum -c SHA256SUMS`, and all retained execution/gate signatures verified against the pinned Administrator fingerprint.

| Record (owner-only custody unless committed) | SHA-256 | Attestation |
| --- | --- | --- |
| `4-0/20261202t082339z/gate/backup-gate.json` | `bcd6a8b7de38b12976fdead9cd6ae101178882633767872f5b0e8cd4d54e32cd` | Verified (`hexalith-recovery`) |
| `4-0/20261202t082339z/validation/validation.json` | `0a4557ad5679e5ad52734d4322c714a2c6b7139867d291bb85157f56b7531812` | Verified (`hexalith-recovery`) |
| `20261202t0930z-addon-execution/calico-execution-release.json` | `355b8cd53b513668e5545dd74acdff25f70dc878ac8462473ea53a098038c049` | Verified (`hexalith-upgrade`) |
| `20261202t0930z-addon-execution/calico-execution-release.json.sig` | `695d92db9a8d6ce4e22ae9d621763c4baee51f105644f435b91f441882d814f6` | Detached signature |
| `20261202t0930z-addon-execution/calico-postflight-verified.json` | `8887df9eb1f9784bbb84b9526af0f35412f0498b438b351887c86ac626799a15` | Verified (`hexalith-upgrade`) |
| `20261202t0930z-addon-execution/calico-postflight-verified.json.sig` | `3fef23303d5e0cae03ff4aa18fec847da04cc33f9ef9a1387438847d7d108e3a` | Detached signature |
| `20261202t0930z-addon-execution/velero-execution-release.json` | `e14cc07210ddb007de8f95a1a9e2a0be7c1aa5e8d94adb4632b18a60b4cada18` | Verified (`hexalith-upgrade`) |
| `20261202t0930z-addon-execution/velero-execution-release.json.sig` | `fb718c4bb83f51387eb0a435612a7f7747513b06981913d6c34b3622c2de42dc` | Detached signature |
| `20261202t0930z-addon-execution/velero-postflight.json` | `d68429623ad95415417055742db4fb03f7a0ce87ec3ae2eef015d7c29a1d9a13` | Bound in signed Hop 2 gate |
| `20261202t1310z-openebs-4-6-0/SHA256SUMS` | `2d3cf2f2be3b4a421b82501cb88cd4b96cba30a97c8dcd0b53750b97a37f2833` | Bound in signed Hop 2 gate |
| `20261202t1310z-hop2/MAINTENANCE-V3.md` | `4bcfa059224dce6d94ac6d666e06c4282e322f8d75a0a27715b09458a3227f7b` | Verified (`hexalith-upgrade`) |
| `20261202t1310z-hop2/MAINTENANCE-V3.md.sig` | `d04a746eb07b2f3694717b9650530d8f5b082fc2a0831e439938b92c6f6a7afc` | Detached signature |
| `20261202t1310z-hop2/hop-gate-1.35-to-1.36.json` | `7246268f2d5f7d573d46afc980ef37c9b53e3d641a1c415edbd62b32915f1e2e` | Verified (`hexalith-upgrade`) |
| `20261202t1310z-hop2/hop-gate-1.35-to-1.36.json.sig` | `e60bd48d875b05096315cb76fdafaa606e990244f1f18141fae4ce3b041cf8bf` | Detached signature |
| `20261202t1310z-hop2/recovery/SHA256SUMS` | `3e56db5e0608f9fbb36590008ca7c5612ff2c00665cc3ef15a90ab3af1c48676` | Bound in signed Hop 2 gate |
| `20261202t1310z-hop2/pre-upgrade-health.json` | `6eb9eae7b4322e3c6da98af7cd226ba19acc67de2cef6ec5b9270a64ea79d63f` | Bound in signed Hop 2 gate |
| `20261202t1310z-hop2/dynamic-storage-before-hop.json` | `aac8fd0ef50883689e0725257aaf0f138f3706a8d037542980b38b0ec45b3ccf` | Bound in signed Hop 2 gate |
| `20261202t1310z-hop2/maintenance-transition.json` | `3f86f4ecc6cde3bd0efdc3bf627776dae8e1e4f5fbd7bc912ffba268936db0ba` | Bound in `minor-hop-1.35-to-1.36.json` |
| `20261202t1310z-hop2/dynamic-storage-after-hop-cordoned.json` | `a29ab39b32aa5816c211fe04da0bd00250171d540540f9037fcc66b5e1b80d33` | Bound in `dynamic-storage-proof.json` |
| `20261202t1310z-hop2/SHA256SUMS` | `fdc74a2bfb05fb5ac450e6591310ccb635b14e3535fde2b87da372bf17fb7cda` | Checksum ledger |
| `20261202t1310z-hop2-closeout/minor-hop-1.35-to-1.36.json` | `73580185dfc87b0791916aa872150056cc21d30ccdc3d75e095a016a3c54b7b3` | Verified by detached `.sig` |
| `20261202t1310z-hop2-closeout/post-upgrade-health.json` | `144f0f253632fe35dddfb55f2040d4b0fbc1cb10e946c6c414add94ca064d092` | Verified by detached `.sig` |
| `20261202t1310z-hop2-closeout/upgrade-result.json` | `2f504bceae3cdb0232a0fb24f891f28df5469be301d673c44915f1551ca03639` | Verified by detached `.sig` |
| `20261202t1310z-hop2-closeout/SHA256SUMS` | `2248c3b33b709904002485ef04b6594fee60ce1fc8813a8c551dd87d08bca6e7` | Checksum ledger |

Verify detached Administrator signatures on `minor-hop-1.35-to-1.36.json`, `post-upgrade-health.json`, `upgrade-result.json`, and this sanitized `summary.md` (`storyCompletionEligible: true`) using [verify_prerequisites.py](../../../../../../eng/kubernetes-upgrade/verify_prerequisites.py). See [maintenance handoff](../../../../../../eng/kubernetes-upgrade/README.md#hop-2-execution-and-closeout-verification).
