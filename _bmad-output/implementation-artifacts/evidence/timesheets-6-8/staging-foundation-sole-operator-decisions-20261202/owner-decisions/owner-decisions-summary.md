# Sole-Operator Staging Foundation Decisions Summary (2026-12-02)

- **Decision record:** Sole contributor and operator replied `"apply recommended"` on 2026-12-02.
- **Cluster mutation performed:** `false` (strictly read-only during this session).
- **Timesheets Story 6.8 status:** `open` (`pending`).

## Approved Pragmatic Bundle

1. **Principals & Credentials (native empty-`O` X.509 client certs in `~/.config/hexalith-staging-foundation/`, `0700`/`0600` outside repo):**
   - `identities.administrator` & `storage.administrator`: `hexalith-admin-2026` (aligned with Story 4.28 AC 11 named 1-year native client cert, unique CN, no `O` group, unowned `ClusterRoleBinding`, replacing `jpiquot`).
   - `identities.sharedInfrastructure`: `hexalith-staging-shared`
   - `identities.environmentLayer`: `hexalith-staging-env`
   - `identities.applicationDeploy`: `hexalith-staging-app` *(remains unbound)*
   - `identities.observer`: `hexalith-staging-observer`
   - `storage.recoveryAuthority`: `scaleway:iam:app/hexalith-staging-recovery` (dedicated Scaleway IAM app in existing Story 4.0 project `hexalith-recovery`, scoped to `staging-storage/` prefix in `hexalith-recovery-points` with 30-day `COMPLIANCE` Object Lock; key + `age`/LUKS recovery material held off-cluster outside `~/.kube/`).
2. **Storage & Priority:**
   - `storage.productionStorageClassName`: `openebs-hostpath-retain`
   - `storage.productionBasePath`: `/var/openebs/local` (observed on cluster)
   - `storage.basePath`: `/var/lib/hexalith-staging-localpv` (approved target mount for dedicated `120 GiB` LUKS2 + XFS `prjquota` volume on `node1`; LV/partition if free space exists, else fixed preallocated `120 GiB` image + loop + LUKS2).
   - `priority.productionClassName`: `hexalith-production` (value `1000`).
3. **RBAC:** `providerResources: []`, `applicationPackageResources: [ConfigMap, Service, Deployment, HTTPRoute]`, `environmentConfigMaps: ["data-service-tls-contract"]` (see `rbac-inventory-approval.md`).
4. **Network & Probe:** Two independent TLS-only Redis StatefulSets (`timesheets-readmodels-redis`, `eventstore-catalog-redis`) in `hexalith-staging-data`, `additionalFlows: []` with all five single-node/deferred `flowReview` statements (see `network-flow-review-approval.md` and `staging-redis-tls-provider-contract.md`). Local non-root qualification of `docker.io/library/busybox:1.37.0-musl@sha256:f6a95d611e0a8780fabdb2aec43e31275b2720dfefa3e41b16835bfc42454478` passed `id`/RO-rootfs/`/tmp`, `date -u +%s`, past-deadline `exit 124`, and `httpd -f` + `nc -z -w 3`, **but failed `candidate_probe.py`'s exact PID 1 `exec timeout -s KILL` deadline enforcement** (BusyBox `timeout` as PID 1 sends `SIGKILL` to PID 1, which Linux ignores). Both `probe.image` and `probe.imageQualificationEvidence` therefore remain `null` pending either a 1-line fix to `candidate_probe.py` (`timeout -s KILL "$remaining" "$@"; exit $?`) or an image with GNU coreutils `timeout` (see `../probe-image-qualification-finding.json`).
5. **Capacity Targets & Gateway Ordering:**
   - Target staging reservations: `16` CPU / `32Gi` RAM / `64Gi` ephemeral / `110Gi` usable staging storage (`capacity.compositionEvidence` intentionally kept `null` until Story 4.3 removes `forgejo-runner` and the `120 GiB` XFS mount exists on `node1`).
   - Observed `node1` per-namespace allocation baseline (2026-12-02 read-only): 67/110 pods, `13900m` CPU req / `62700m` CPU lim (of `31600m` allocatable), `22494Mi` RAM req / `84836Mi` RAM lim (of `118.9Gi` allocatable). Removing `forgejo-runner` in Story 4.3 frees `610m` CPU req / `9100m` CPU lim and `1312Mi` RAM req / `17536Mi` RAM lim.
   - **Stage ordering:** Stage 1 is strictly RBAC-only (`00-access-cluster.yaml`); Gateway API Standard v1.6.1 (`24d931f2...`) is sequenced as a separate Stage 1B immediately before Traefik Gateway enablement.
6. **Execution Order:** Complete offline decisions and local probe qualification now, then close **Story 4.1 -> Story 4.3 -> Story 4.28** before running the remaining host/cluster qualification receipts once on the final post-upgrade stack.
