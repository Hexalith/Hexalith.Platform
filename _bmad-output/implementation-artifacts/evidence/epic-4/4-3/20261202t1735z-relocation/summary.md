---
attempt_id: '20261202t1735z-relocation'
classification: 'sanitized summary of operational records'
placement_mode: 'same-host-rootless'
stage_final_verification: 'pass'
story: '4.3'
---

# Story 4.3 Forgejo runner relocation and in-cluster removal — 2026-12-02

The privileged in-cluster Forgejo runner (`kube-global`, `Deployment/forgejo-runner`, `namespace/forgejo-runner`) has been replaced outside Kubernetes on `node1` (`192.168.1.30`, Ubuntu 24.04.3 LTS, Kubernetes `v1.36.7`) under the approved [2026-12-01 same-host rootless Sprint Change Proposal](../../../../planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md) (`7038d4e9e85edc292d3dff4145cc8c342a3e14854fcec0bc85907e0003d095f3`), verified across all four signed relocation gates (`target-placement`, `pre-cutover`, `post-cutover`, `final`), and completely removed from Kubernetes.

All 11 signed operational records in private owner-only custody (`20261202t1735z-relocation`) verified cleanly under SSH namespace `hexalith-runner-relocation` against the pinned Administrator key (`jpiquot@itaneo.com`, `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) using `eng/runner-relocation/prepare.py check-bundle --stage final` (`verificationResult: pass`, `failures: []`).

## Replacement runner posture (`same-host-rootless`)

- **Dedicated unprivileged OS user:** `forgejo-runner-ci` (`uid=1002`, `gid=1002`, primary group `forgejo-runner-ci`, supplementary groups `[]`, `/usr/sbin/nologin`, zero privileged/runtime group membership).
- **Pinned runtime & runner:**
  - `podman-4.9.3-ds1-1ubuntu0.2` (`.deb` SHA-256 `e5c1c37e387ed14c352a744a75fbb79fb2f82573ca7bf36886e3b7333fc9ef1a`, running rootless on `/run/user/1002/podman/podman.sock`; rootful system `podman.socket`/`podman.service` stopped and masked; `/run/podman/podman.sock` absent).
  - `forgejo-runner v12.13.3` (binary SHA-256 `7f3cce915b922e6567272bf706d35c3b9cec6b69ed4d27340ace5cf52abdeefe`, systemd `forgejo-runner-ci.service` in `Slice=user-1002.slice`, `NoNewPrivileges=true`, `container.privileged: false`, `container.docker_host: "-"`, `--security-opt=no-new-privileges:true`, enrolled with a fresh Forgejo credential as runner UUID `86eafd7f-ae22-49a1-8765-9b1aca13b8d4`).
- **Systemd/cgroup resource quotas:** `user-1002.slice` (`limits.conf` SHA-256 `5d6d208ceb4bab6f71b12ff3cf51d389c75278b9501ef1236cdaea1a40da22f1`) enforcing `CPUQuota=200%`, `MemoryMax=8192M`, `TasksMax=1024`, and `40 GiB` disposable cache/storage budget.
- **Host egress firewall:** Dedicated `nftables` table `inet hexalith_forgejo_runner_isolation` (`hexalith-forgejo-runner-isolation.nft` SHA-256 `55866b89ca354353e837e76184416ee41361501cde57af0ff233d2c8e963914c`, `meta skuid 1002 jump runner_deny`) rejecting and logging all UID-1002 egress to `10.233.0.0/18`, `10.233.64.0/18`, `169.254.25.10`, and cluster/data ports (`6443`, `10250`, `2379`, `2380`, `10257`, `10259`, `10248`, `10249`, `10256`, `179`, `5473`, `8200`, `8201`, `5432`, `6379`) on `127.0.0.0/8`, `::1`, and `192.168.1.30`, with zero impact on Kubernetes pod traffic.
- **Scoped workflow allowlist:** `hexalith/platform` `.forgejo/workflows/runner-validation.yml` (`93225a82d92ba8e477273a14ce4dcc94fbbdec208e1545031e2337f90c1a34f7`), statically evaluated with zero blockers (`same-host-job-evaluation.json` `d9937d87451d706360ac7c2a4edfd4311fd4063c1853e05b9dc3451010b3b6d8`), excluding all 20 blocked GitHub workflows and untrusted PRs.

## Measured live Forgejo job matrix & in-job isolation proofs

All three phases executed exclusively on `86eafd7f-ae22-49a1-8765-9b1aca13b8d4` (`v12.13.3`) on `node1`, passing `checkout`, `dependency-restore`, `build`, `unit-tests` (53/53), `container-build`, authenticated `digest-push-pull` on `repository.tache.ai`, **21/21** in-job cluster isolation probes (`connection-refused`, `requiresAuditEventSupplementationCount: 0`), and **5/5** absent-credential & no-host-runtime-socket checks:

| Phase | Job ID | Trigger & Labels | Commit | Verified OCI Digest |
| --- | --- | --- | --- | --- |
| Validation (`pre-cutover`) | `forgejo-run-1028-1` (Run 9) | `workflow_dispatch` · `forgejo-rootless-validate` | `e4270dfe` | `sha256:e04f03d343a11c5190bec07899289cea9e56ececbb6be0faa6264e0967cb9a32` |
| Normal (`post-cutover`) | `forgejo-run-1029-1` (Run 10) | `push` · `docker`, `ubuntu-latest`, `ubuntu-22.04` | `f25084f1` | `sha256:d3b0882176012eeeea5b313469511370dcd1f7169cac3ab54838a98625507691` |
| Post-removal (`final`) | `forgejo-run-1030-1` (Run 11) | `push` · `docker`, `ubuntu-latest`, `ubuntu-22.04` | `cff0e757` | `sha256:92c687727cb429112e047d2e42ae123cdfc4a3f25c399c8a1b63a0ef67bee2c9` |

## Quiescence, revocation, secure storage erasure, and source removal

- **Quiescence & revocation:** After signed `disable-scheduling-checkpoint.json` (`8e5d24bb...`), `kube-global` (`65323433-3662-3835-6562-626135646233`) was quiesced (`0` active jobs) before cutting over production labels with zero overlap. After signed `revoke-credentials-checkpoint.json` (`4756c8fc...`), `kube-global` was deleted/revoked in Forgejo; live runner logs confirmed `unauthenticated: unregistered runner` denial.
- **Secure erasure & residual checks:** After signed `delete-resources-checkpoint.json` (`dc5771f8...`) and exact-UID/RV deletion of `Deployment/forgejo-runner` (`7721f550-9873-487f-a617-e827b5c9f0c9`, `2026-12-02T20:34:00Z`), both OpenEBS LocalPV backing directories (`/var/openebs/local/pvc-cad494a2-800e-405b-977e-ee1eed463e09` and `/var/openebs/local/pvc-c2506af5-c314-4ede-9992-c6998c0fbb3f`) were securely erased (`shred`/directory clear + `fstrim`) and verified empty (`remaining=0`) prior to PVC deletion. Independent host checks at `2026-12-02T21:26:07Z` confirmed both backing directories absent on disk (`RESIDUAL_ABSENT`), zero runner PVs retained, and zero snapshots.
- **Exact-UID removal & absence verification:** `Deployment/forgejo-runner`, `PersistentVolumeClaim/forgejo-runner-actions-cache`, `PersistentVolumeClaim/forgejo-runner-docker-cache`, `ConfigMap/forgejo-runner-config`, `Secret/forgejo-runner-credentials`, `ServiceAccount/forgejo-runner`, and (after signed `delete-namespace-checkpoint.json` `411b02cd...`) `Namespace/forgejo-runner` (`fe61971b-ebec-4aaa-8550-bdd3b8737db2`, `2026-12-02T21:25:24Z`) were deleted with native Kubernetes API UID preconditions. Shared `ClusterRoleBinding/calico-tiered-policy-passthrough` was preserved. Post-removal cluster verification at `2026-12-02T21:26:51Z` across all 80 pods confirmed `namespace/forgejo-runner` absent, 0 pods running either old source image digest, and 0 privileged CI workloads remaining on `node1`.

## Private evidence bundle digests (`20261202t1735z-relocation`)

| Private record (`0600` owner-only custody) | SHA-256 |
| --- | --- |
| `source-baseline.json` | `04346007e9104cc77938e5af1022dbd750aea84617c49b42016cdba4e8a2c314` |
| `administrator-decisions.json` | `d468c111a899e2f352f73e7e8431b57a48e7b13bc0482817efb10c5e29ed2dd3` |
| `same-host-job-evaluation.json` | `d9937d87451d706360ac7c2a4edfd4311fd4063c1853e05b9dc3451010b3b6d8` |
| `target-host-attestation.json` | `5ffda7cb31e2f03e2b7370681204f64748b45962f64ffb62f57cd6177b73d392` |
| `external-runner-job-matrix.json` | `cd8f94a1c8f4a7ebf1c81874dd135e4872685dfdd56fdf17f464e2af6a7adb18` |
| `cluster-isolation-proof.json` | `f6f280373fd95ba411f768bd7564e143ed695e28ce62870d181364f707dfb220` |
| `disable-scheduling-checkpoint.json` | `8e5d24bba8d87497b5ab9e36551fdcc690de89ad5d21f7eba51d5ed6d7cd69a3` |
| `revoke-credentials-checkpoint.json` | `4756c8fca22681615ce7b522d3a3f735f8d3f88b839997015c14cc1d8b8f3794` |
| `delete-resources-checkpoint.json` | `dc5771f823b775ea9fea0010abfc65b83710b505883500f53f089eb99640ba83` |
| `delete-namespace-checkpoint.json` | `411b02cd388cd280fcec3512af611d31ca4e7a5af0cd9c9548647b62967b20dc` |
| `source-removal.json` | `c504c3be1f8f982db819617cc6721279157b40097f673e0551b33882166d13a8` |
| `runner-relocation-result.json` | `47dba700663b6ab673aee2e659b297a4b41fd5cd911f7b27da9f11950c5d1396` |
| `allowed_signers` (`jpiquot@itaneo.com`) | `e9b3378bb3e48e296a5cef87cb0111882af4a355653b6c971c9d80c8c47cf444` |
