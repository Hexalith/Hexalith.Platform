---
title: 'Relocate the privileged Forgejo runner'
type: 'story'
epic: 4
story: 3
created: '2026-09-28'
status: 'in-progress'
baseline_commit: '04422aaa53a4c82098c4aaca298b464c4c888dbf'
route: 'dispatch'
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md'
depends_on: []
---

# Story 4.3: Relocate the privileged Forgejo runner

As Administrator,
I want the privileged in-cluster Forgejo runner replaced outside Kubernetes and removed from the cluster,
So that no privileged CI workload, host runtime socket, or cluster authority shares Kubernetes or an executor host with staging or production.

## Scope and current state

On 2026-09-28, namespace `forgejo-runner` enforced Pod Security `privileged`. `Deployment/forgejo-runner` ran one ready pod on `node1`; its `dind` container was privileged and used persistent Docker/action caches. The runner ServiceAccount could discover the Kubernetes API and mutate Calico network-policy resources. This is observed exposure, not a completed migration.

Under the approved [2026-12-01 same-host rootless Sprint Change Proposal](../planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md), the replacement target uses one of two explicit signed placement modes (`placementMode`), and in **both** modes is shared with no staging, production, or recovery deployment executor or module-code sandbox:

- **`separate-host` (default):** A separate machine or VM that is not `node1` and is not a Kubernetes node for the designated application cluster.
- **`same-host-rootless` (approved bounded exception on `192.168.1.30` / `node1`):** A dedicated unprivileged host OS user (`uid > 0`, no `sudo`/wheel/docker/containerd/kube group membership) running a pinned Forgejo runner and dedicated rootless container engine outside Kubernetes with zero privileged containers, `no-new-privileges`, zero host container-runtime sockets, zero Kubernetes credentials/access, strict systemd/cgroup CPU/memory/PID/disk quotas, host-side cluster egress denies, and an explicit trusted-repository Forgejo workflow allowlist excluding all statically blocked workflows and untrusted PRs.

### Approved placement amendment and static workflow baseline

Administrator requested hosting the replacement runner on `192.168.1.30` (`node1`) and approved the bounded `same-host-rootless` exception on 2026-12-01 ([Sprint Change Proposal](../planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md) · [AR-59](../planning-artifacts/epics.md#additional-requirements)). Cutover requires measured live rootless job and in-job isolation proofs for the allowlisted workflows before disabling or removing the in-cluster runner.

Hexalith.Folders is the first repository inspected for same-host qualification. Its checked-in GitHub Actions CI uses .NET 11 and delegates integration tests to the pinned Hexalith.Builds workflow, which runs full `dapr init` with a Docker engine. Its nightly Forgejo smoke test uses Docker to create a disposable network and start test containers. The inspected jobs do not declare privileged mode, a host runtime socket mount, or access to Kubernetes. The container image gate uses .NET SDK `PublishContainer` to write local archives. A same-host trial needs to exercise the Dapr integration and nightly smoke tests against a dedicated rootless engine. The checkout has no separate `.forgejo` workflow definitions, so live Forgejo workflow compatibility remains unverified. [Folders CI](../../references/Hexalith.Folders/.github/workflows/ci.yml) · [Nightly workflow](../../references/Hexalith.Folders/.github/workflows/nightly-drift.yml) · [Image gate](../../references/Hexalith.Folders/tests/tools/run-container-image-gates.ps1)

Static workflow evaluation across all 19 checked-in repositories (`Hexalith.Platform` and 18 direct `references/*` submodules) via `eng/runner-relocation/evaluate_same_host_jobs.py` recorded 0 `.forgejo/workflows/` files, 0 `.gitea/workflows/` files, and 121 `.github/workflows/` files ([2026-12-01 same-host job evaluation](evidence/epic-4/4-3/20261201t1726z-same-host-job-evaluation/same-host-job-evaluation.json)):

- **20 workflows blocked for an unprivileged, socket-free same-host runner on `node1`** (23 blocker hits across 20 unique workflows because `Hexalith.Memories/ci.yml`, `recover-partial-release.yml`, and `release.yml` each hit two blockers): 2 require host container-runtime sockets (`/var/run/docker.sock` in `Hexalith.Platform/broker-candidate-qualification.yml` and `Hexalith.EventStore/dapr-runtime-qualification.yml`), 7 require `docker/setup-qemu-action` / `binfmt` kernel registration (`Hexalith.Builds/domain-release.yml`, `Hexalith.EventStore/release.yml`, `Hexalith.Memories/release.yml` & `recover-partial-release.yml`, `Hexalith.Parties/release.yml`, `Hexalith.Tenants/release.yml` & `recover-partial-release.yml`), 2 require a disposable `kind` cluster (`Hexalith.EventStore/payload-protection-kubernetes-crypto.yml`, `Hexalith.Memories/ci.yml`), 11 invoke host `sudo`, bare `apt-get install`, or Playwright `--with-deps` (`Hexalith.Builds/domain-ci.yml`, `Hexalith.EventStore/advisory-tests.yml`, `Hexalith.FrontComposer/mutation-property-nightly.yml` & `quality.yml`, `Hexalith.Memories/ci.yml`, `release.yml`, & `recover-partial-release.yml`, `Hexalith.Parties/ci-lifecycle-qualification.yml`, `Hexalith.Tenants/ci.yml`, `runner-network-probe.yml`, & `source-reference.yml`), and 1 targets a dedicated `self-hosted` runner group (`Hexalith.EventStore/payload-protection-azure.yml`). Under the approved 2026-12-01 exception, these 20 blocked workflows remain explicitly excluded from the same-host Forgejo runner.
- **14 workflows require a dedicated rootless container-engine trial** (`Hexalith.Platform/tuple-ci.yml`, `Hexalith.Builds/domain-ci-v2.yml`, `Hexalith.ChatBot/ci.yml` & `release.yml`, `Hexalith.EventStore/integration.yml`, `payload-protection-lifecycle.yml`, & `phase-4-high-risk-nfr-story-done.yml`, `Hexalith.Folders/ci.yml` & `nightly-drift.yml`, `Hexalith.Memories/nightly.yml`, `Hexalith.Parties/ci.yml` & `current-owner-startup-diagnostics.yml`, `Hexalith.Projects/ci.yml` & `release.yml`).
- **85 workflows declare no container engine**, and **2 workflows require non-Linux runners** (`Hexalith.Builds/builds-ci.yml` and `Hexalith.McpCli/ci.yml`, both including `macos-latest` and `windows-latest`).
- Because zero `.forgejo/workflows/` or `.gitea/workflows/` definitions exist in the checkout, live Forgejo workflow compatibility and the live rootless trial for the enrolled allowlist (starting with `Hexalith.Folders`) remain unverified before cutover.

## Administrator decisions and external dependencies

Before cutover, the Administrator must provide and approve:

1. Placement mode (`separate-host` default, or `same-host-rootless` referencing the approved [2026-12-01 Sprint Change Proposal](../planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md)), target host/VM owner, hardened operating-system baseline, patching/encryption/backup policy, and network zone. Under `same-host-rootless`, also specify the dedicated non-root OS user, systemd/cgroup CPU/memory/PID/disk quota policy, and rootless container engine isolation policy.
2. Network egress needed for Forgejo, source/dependency endpoints and authenticated registries, with an explicit deny for the designated cluster API, loopback/node-IP API listeners, and workload/data networks (`10.233.0.0/18`, `10.233.64.0/18`, DNS aliases, proxies/tunnels).
3. Non-overlapping validation and production runner labels/capabilities and the approved trusted-repository Forgejo job allowlist that must pass before cutover (starting with `Hexalith.Folders` CI and nightly smoke plus any explicitly enrolled repos), explicitly excluding the 20 statically blocked GitHub workflows and untrusted external PRs under `same-host-rootless`.
4. Pinned Forgejo runner and container-runtime versions/SHA-256 digests and a secret-store enrollment/rotation procedure for the Forgejo runner registration credential and job credentials. No credential may be copied from a Kubernetes Secret into Git or evidence.
5. Cache migration policy. Caches are disposable by default; no PVC may be mounted or copied to the target host unless explicitly approved and scanned. Plus the backend-specific secure erasure and independent provider residual check procedure.

## Ordered tasks

- [x] Record the sanitized namespace, deployment, node, privileged-container and ServiceAccount baseline.
- [ ] Create `evidence/epic-4/4-3/<attempt-id>/` in the access-controlled evidence store and record source deployment UID/config digest, target host identity/attestation, operator and cutover window.
- [ ] Immediately before disabling scheduling, revoking credentials, deleting runner resources and deleting the namespace, re-read the source Deployment/namespace UID, resourceVersion, pod-template/config digest, registered runner identity and active-job set. Abort and re-inventory/re-approve if any identity or digest differs, so a replacement runner cannot be mistaken for the recorded source.
- [ ] Provision and harden the target runner host/service:
  1. For `separate-host`, prove it is neither `node1` nor a node in the designated cluster. For `same-host-rootless` on `192.168.1.30` (`node1`), prove the runner runs outside Kubernetes under a dedicated non-root OS user (`uid > 0`, no `sudo`/wheel/docker/containerd/kube group membership), uses a dedicated rootless container engine with `privileged: false` and `no-new-privileges`, has zero access to host container-runtime sockets (`/var/run/docker.sock`, `/run/containerd/containerd.sock`, `/run/crio/crio.sock`), and enforces strict systemd/cgroup CPU, memory, PID, and disk quotas. In **both** modes, prove the host runs no staging, production, or recovery executor or module-code sandbox.
  2. Enable host encryption, patching, audit logs and the approved container isolation mode. Restrict administrative access to the named operators.
  3. Enumerate every route to the designated cluster: configured control-plane endpoint; all DNS aliases and A/AAAA answers; IPv4/IPv6 API, loopback/node-IP API listeners (for `same-host-rootless`), load-balancer/VIP and node addresses; service/pod CIDRs; management/bastion/tunnel routes; and HTTP(S)/SOCKS proxy paths. Apply outbound denies for every direct and proxied path while allowing only required non-cluster services.
- [ ] Install the pinned Forgejo runner and rootless/isolated container runtime on the target host. Enroll it with a new secret-store-issued registration credential, the approved labels and allowlist, and no kubeconfig, ServiceAccount token, cluster certificate, cloud cluster credential or mounted Kubernetes Secret.
- [ ] Keep the in-cluster runner available but prevent duplicate scheduling while validating the new runner. Route a non-production validation label exclusively to the replacement runner.
- [ ] Execute the approved Forgejo allowlist job matrix on the replacement runner (including live rootless container-engine trials for `Hexalith.Folders` CI Dapr integration and nightly smoke plus any enrolled repos):
  1. Repository checkout, dependency restore, build, unit tests, container build and push/pull by digest pass for the selected repositories, and zero statically blocked workflow patterns or untrusted PR triggers are admitted under `same-host-rootless`.
  2. Job evidence identifies the target host, placement mode, and runner instance.
  3. From inside a job container, probe every enumerated DNS alias, IPv4/IPv6 endpoint, loopback/node-IP API path (under `same-host-rootless`), direct-IP/SNI variant, proxy/tunnel path and representative service/pod address; Kubernetes discovery, namespace listing and cluster Service access must be refused by network and by absence of credentials. A DNS or timeout-only result is supplemented by firewall/proxy/audit evidence tied to the attempt.
  4. Prove the job environment has no Kubernetes token/kubeconfig mounts, no variables or files containing cluster credentials, and (under `same-host-rootless`) no host container-runtime socket access (`/var/run/docker.sock`, `/run/containerd/containerd.sock`, `/run/crio/crio.sock`).
- [ ] Cut over production runner labels only after the entire validation matrix passes. Quiesce the in-cluster runner, wait for active jobs to finish, disable new jobs there and run the matrix again through normal Forgejo triggers.
- [ ] After the source-identity revalidation passes, rotate/revoke the in-cluster registration credential and any runner-specific registry/job credentials. Verify that exact old runner identity cannot accept a job or authenticate.
- [ ] Inventory every runner PVC/PV, `persistentVolumeReclaimPolicy`, VolumeSnapshot/provider snapshot and backing-volume identity. Before deleting the namespace, securely erase or cryptographically destroy Docker/action-cache and workspace data under the approved storage procedure; then delete `Deployment/forgejo-runner`, its ServiceAccount/RBAC, runner-only PVCs, ConfigMaps and Secrets and namespace `forgejo-runner`.
- [ ] Verify no namespace/resource named for the old runner remains, no pod runs its image/digest, the old credential is revoked, normal jobs still pass on the replacement runner, and all enumerated direct/proxied IPv4/IPv6 cluster probes still fail. Prove no retained PV, released volume, snapshot or provider object contains recoverable runner/cache/workspace data; record provider-side residual checks and erase/delete receipts.
- [ ] Sign `runner-relocation-result.json` and commit a sanitized summary.

## Evidence outputs

- `target-host-attestation.json`: placement mode, host identity, ownership, non-co-residency checks (plus non-root user, rootless engine, zero host-socket, cgroup quota, and blocked-workflow-exclusion checks under `same-host-rootless`), hardening baseline and network-policy/firewall configuration digest.
- `external-runner-job-matrix.json`: job IDs/commits, runner instance, allowlisted workflow outcomes and artifact digests.
- `cluster-isolation-proof.json`: the complete endpoint/alias/proxy/address-family inventory, attempted API/namespace/service accesses, refusal outcomes, absent-credential and absent-host-socket checks, and matching network/proxy/audit events.
- `source-removal.json`: repeated source UID/config validations, quiescence, credential revocation, deleted resource identities, namespace absence, PV/reclaim/snapshot inventory, secure-erasure and provider residual checks, and post-removal job results.

Evidence must not contain runner registration tokens, job secrets, registry credentials, kubeconfig content, ServiceAccount tokens or Secret values.

## Stop conditions

- Stop provisioning if the target shares a host with any staging, production, or recovery executor or a module-code sandbox.
- Under `separate-host`, stop provisioning if the target shares a host with `node1` or any node of the designated application cluster.
- Under `same-host-rootless`, stop provisioning or cutover if the approved [2026-12-01 Sprint Change Proposal](../planning-artifacts/sprint-change-proposal-2026-12-01-forgejo-runner-same-host-rootless.md) is not referenced in signed decisions, if the runner runs as `root` or holds privileged/host-socket/Docker-group/Kubernetes access, if systemd/cgroup CPU/memory/PID/disk quotas are missing or unverified, or if any statically blocked workflow pattern or untrusted PR trigger is admitted.
- Stop cutover if any required allowlisted job fails, the runner identity is ambiguous, or the target can reach the cluster API/workload networks.
- Do not run both runners on the same production labels concurrently.
- Do not remove the in-cluster runner until active jobs finish and the replacement runner passes the full matrix through normal triggers.
- Stop revocation/deletion on source UID/config/registration drift, if credentials cannot be rotated/revoked, if any required configuration exists only in the namespace, or if retained/released storage cannot be securely erased and independently checked for residual data.
- Stop cutover if any DNS alias, IPv4/IPv6 address, loopback/node-IP API listener, direct-IP/SNI route, proxy, tunnel, node, service or pod path can still reach the cluster.
- Reopening the old in-cluster runner is not an accepted rollback. Repair the isolated replacement runner or provision a separate isolated host.

## Acceptance criteria

**Given** the replacement runner target
**When** its placement, rootless/isolation posture, quotas, and network controls are verified
**Then** it runs either on a separate non-cluster host/VM or as a qualified unprivileged rootless host service on `node1` (with non-root OS user, rootless container engine, zero host runtime sockets, strict systemd/cgroup quotas, and an explicit trusted-repository allowlist excluding blocked workflows) and shares no host with any executor or sandbox
**And** it has neither credentials nor network access to the designated cluster API or namespaces

**Given** the approved Forgejo job allowlist
**When** normal jobs run after cutover
**Then** allowlisted jobs pass on the replacement runner (including live rootless trials for container-using jobs such as `Hexalith.Folders` CI and nightly smoke) and identify that runner in evidence
**And** in-job probes of every DNS alias, proxy/tunnel, loopback/node-IP API listener, and direct IPv4/IPv6 cluster path are refused with zero cluster credentials or host runtime sockets present

**Given** the replacement runner passes
**When** source removal completes
**Then** the old credentials are revoked and namespace `forgejo-runner` plus its runner resources are absent
**And** revalidated source identity, secure-erasure receipts and provider residual checks prove no replacement runner or recoverable retained runner data was removed or left behind
**And** no privileged CI workload remains on `node1`

## Implementation progress — 2026-10-07

The user-directed [fresh source observation](evidence/epic-4/4-3/20261007t153645z-source-observation/source-observation.json) confirms that `192.168.1.30` is the designated application node `node1`, with the privileged `dind` runner still running there. Its current pod template disables ServiceAccount token automount. This is unsigned read-only discovery, not external-host qualification, credential-absence proof or a cutover baseline. Both runner cache PVs are Bound local OpenEBS volumes with `Delete` reclaim policy; secure erasure and independent provider residual checks are unverified.

[Local preparation tooling and procedure](../../eng/runner-relocation/README.md) create owner-only pending evidence attempts outside Git and verify signed source checkpoints for identity/configuration drift, expiry, approval chronology, current active jobs and exact source-deletion lineage. The [local validation summary](evidence/epic-4/4-3/20261007t153936z-local-preparation/summary.md) records 15 passing focused tests, including actual SSH signature verification and failure cases. Local checks authorize no mutation and satisfy no operational acceptance criterion.

The separate destination host, Administrator policy/job/credential/storage decisions, registered source runner identity, active-job census and complete cluster-path inventory remain outstanding. No host was provisioned, runner enrolled, job matrix executed, labels cut over, credential revoked, storage erased or source resource removed. All operational tasks above remain open and this story remains `in-progress`.

## Implementation progress — 2026-12-01

Expanded the Story 4.3 engineering and verification toolkit under `eng/runner-relocation/`:

- **`eng/runner-relocation/verify_evidence.py`** and **`prepare.py check-bundle`**: Added fail-closed offline verification across all relocation stages (`target-placement`, `pre-cutover`, `post-cutover`, `final`) covering all four evidence outputs (`target-host-attestation.json`, `external-runner-job-matrix.json`, `cluster-isolation-proof.json`, `source-removal.json`) plus `runner-relocation-result.json`, SSH trust/verifier digest stability, and every Story 4.3 stop condition (including rejecting `node1`/`192.168.1.30` co-residency, label overlap, HTTP `401`/`403` isolation reachability, unbound `dns-failure`/`timeout` probes, K8s `Delete` reclaim policy substituted for secure erasure, missing provider residual checks, unrevoked source runner credentials, and reopening the in-cluster runner).
- **`eng/runner-relocation/collect_source.py`**: Added a strictly read-only, Secret-free cluster observer that refuses non-read-only verbs and `secret`/`secrets` queries, captures cluster/namespace/deployment/pod/storage/subnet/route metadata, and distinguishes runner-owned RBAC from shared group-inherited RBAC (`calico-tiered-policy-passthrough` bound to `system:authenticated`, flagged `doNotDeleteSharedClusterRbac: true`).
- **`eng/runner-relocation/probe_isolation.py`**: Added a stdlib-only in-job container probe runner that tests every concrete inventoried cluster route (`api-discovery`, `namespace-listing`, `service-access`, direct and HTTP proxy) and verifies absent ServiceAccount/kubeconfig/env/cloud credential surfaces without recording secret values.
- **`eng/runner-relocation/prepare.py`**: Hardened sensitive-value detection (Bearer tokens, JWTs, kubeconfig cert/key data) and added trust/verifier digest drift checks and completion-clock freshness checks on `check-source`.

Executed `collect_source.py` read-only against `jpiquot@local` and recorded the unsigned sanitized snapshot at [2026-12-01 read-only observation](evidence/epic-4/4-3/20261201t1309z-read-only-observation/source-observation.json). It confirms `Deployment/forgejo-runner` (`uid: 7721f550-9873-487f-a617-e827b5c9f0c9`, updated `resourceVersion: 53619130`, running pod `forgejo-runner-bc8b8dfc5-tml9f`) still runs privileged `dind` on `node1` (`192.168.1.30`), references ConfigMap `forgejo-runner-config` and Secret `forgejo-runner-credentials`, has cluster `serviceSubnet: 10.233.0.0/18` and `podSubnet: 10.233.64.0/18`, has no `snapshot.storage.k8s.io` APIs, and inherits Calico policy permissions via shared `ClusterRoleBinding/calico-tiered-policy-passthrough` (`system:authenticated`) rather than runner-only RBAC. All 39 unit tests in `eng/runner-relocation/` pass.

No live mutation was performed. Operational execution remains blocked on external dependencies and Administrator approvals (separate non-cluster host/VM, all five Administrator decision groups, Forgejo runner registration/job census, external enrollment and job matrix, in-job isolation proof, cutover, revocation, secure storage erasure with provider residual checks, source removal, and signed final result). All operational checkboxes remain open and Story 4.3 remains `in-progress`.

## Local verification follow-up

The source observer now restricts Kubernetes query shapes and flags role bindings with mixed subjects as shared. The signed verifier binds isolation probes to the exact attempt, job, endpoint, address family and mechanism. Proxy denials require matching audit evidence. The final gate checks completed source rereads, exact credential and volume inventories, deletion receipt lineage and post-removal readback by resource name and UID. [Runner relocation runbook](../../eng/runner-relocation/README.md)

All 50 focused tests in `eng/runner-relocation/` cover all four signed bundle stages, refusal cases for changed paths, shared RBAC, stale checkpoints, source drift, incomplete removal evidence (including mandatory unique `receiptSha256` digests on every deleted resource identity), and the 19-repository offline same-host workflow evaluator (`eng/runner-relocation/evaluate_same_host_jobs.py`). HTTP(S) CONNECT is the supported proxy probe. Any concrete SOCKS or unsupported tunnel path requires a mechanism-specific check before cutover.

Story 4.3 remains `in-progress`. The first operational dependency is an Administrator-approved host or VM outside the cluster (or an explicitly revised G1 acceptance rule plus measured rootless same-host job and isolation evidence) and the five signed decision groups. An operator must then collect a fresh source identity and Forgejo job census for the live attempt. All live acceptance criteria remain pending.

## Review Triage Log

| ID | Layer | Location | Verdict | Route | Evidence |
|---|---|---|---|---|---|
| BH-1 | blind-hunter | `eng/runner-relocation/probe_isolation.py:72-190` | high | patch | `probe_route` catches `OSError` (including `ssl.SSLError`) after TCP connect/`CONNECT 200` and `_classify_os_error` defaults unknown errors to `connection-refused` (`passed: True`). |
| BH-2 | blind-hunter | `eng/runner-relocation/probe_isolation.py:101-132` | high | patch | `_probe_via_http_proxy` omits IPv6 brackets, skips TLS on `https://` proxies, sends HTTP `CONNECT` to SOCKS URLs, treats any non-200 as `proxy-denied`, and `_open_tcp` ignores `addressFamily`. |
| BH-3 | blind-hunter | `eng/runner-relocation/probe_isolation.py:222-265` | high | patch | `check_absent_credentials` passes when `/proc/mounts` is missing/unreadable, checks `KUBECONFIG` case-sensitively, and omits `/etc/kubernetes/pki`, kubeconfig mounts, and workload-identity env vars. |
| BH-4 | blind-hunter | `eng/runner-relocation/verify_evidence.py:408-450` | high | patch | `validate_cluster_isolation_proof` compares `routeInventorySha256` to decisions without hashing `proof['routeInventory']` or checking baseline cluster node addresses appear in concrete routes. |
| BH-5 | blind-hunter | `eng/runner-relocation/verify_evidence.py:338-395` | high | patch | `_validate_probe_list` checks flat `probed_routes`/`probed_types` sets instead of per-route `(routeId, probeType)` pairs, skips probe target/port/SNI matching, and does not bind probe `jobId`s to matrix runs. |
| BH-6 | blind-hunter | `eng/runner-relocation/verify_evidence.py:224-236,661-664,769-771,825-839` | high | patch | Empty baseline `clusterNodes`/`imageDigests`/`storageClaims` silently weaken checks, and `accepted is True` is not verified on `source-baseline.json` or phase checkpoints. |
| BH-7 | blind-hunter | `eng/runner-relocation/verify_evidence.py:530-615,695-710,769-771,875-910` | high | patch | Missing cross-phase chronology: `oldImageAbsence.checkedAt` is ignored, `normalTriggerRuns` lacks upper bound before removal, `post-cutover` ignores non-empty `activeJobIds`, quiescence/revocation/residual/validation ordering is unchecked. |
| BH-8 | blind-hunter | `eng/runner-relocation/verify_evidence.py:792-801,825-845` | medium | patch | `reviewerPrincipal` is allowed to equal `operator` or `principal` (self-review), and `operator in decisions['operatorIds']` is unchecked on non-checkpoint evidence records. |
| BH-9 | blind-hunter | `eng/runner-relocation/verify_evidence.py:255-258,490-560,605-770` | high | patch | Co-residency lacks IP normalization (`::ffff:192.168.1.30`/CIDR bypass); source-removal omits ConfigMap/Secret/RBAC/snapshot/privileged-workload checks and duplicate `credentialId`s; job-matrix ignores `branchOrRef`, extra steps, hex SHA, and full production labels. |
| BH-10 | blind-hunter | `eng/runner-relocation/prepare.py:39,294` | medium | patch | `prepare()` silently omits missing `SOURCES` files via `is_file()` and global `ID` allows `/` (permitting `..` segments); `attempt.json` exclusion from `STAGE_FILES` is intentional per README. |
| BH-11 | blind-hunter | `eng/runner-relocation/collect_source.py:21-30,155-460` | high | patch | `_run_kubectl` allows mutating/raw `config` subcommands and `secret/name` or `--raw` forms; non-zero `kubectl` exit codes silently produce empty results and exit 0. |
| BH-12 | blind-hunter | `eng/runner-relocation/collect_source.py:224-352` | medium | patch | `collect_observation` omits `initContainers` from deployment inspection, skips `status.*imageID`/`ephemeralContainers`, misses `User`/`Group` ClusterRoleBindings and non-Calico shared bindings, omits `-n` on `can-i`, and omits `deployment.configSha256`. |
| BH-13 | blind-hunter | `eng/runner-relocation/verify_evidence.py:842-847` | medium | patch | `json.JSONDecodeError` subclasses `ValueError`, causing `check_bundle` to emit raw parser text instead of a constant refusal code. |
| BH-14 | blind-hunter | `eng/runner-relocation/test_*.py` | medium | patch | Tests omit TLS probing, proxy `CONNECT 200` reachability, IPv6, unreadable `/proc/mounts`, CLI exit codes, `collect_source` error/RBAC paths, and key `verify_evidence` negative branches. |
| VG-1 | verification-gap | `eng/runner-relocation/prepare.py:477-504` | medium | patch | Pre-verified gap: zero tests invoke `prepare.py check-source` CLI trust-drift, completion-clock freshness, or digest output. |
| VG-2 | verification-gap | `eng/runner-relocation/probe_isolation.py:117-165,225-232,301-374` | high | patch | Pre-verified gap: TLS `direct-https`, proxy `CONNECT 200`, `/proc/mounts` scan, credential-present `run_probes`, and CLI exit codes are unverified. |
| VG-3 | verification-gap | `eng/runner-relocation/verify_evidence.py:213-313,823-838,915-925` | medium | patch | Pre-verified gap: non-hardcoded `clusterNodes`, installation pins, `credentialEnrollment`, cache-exception, staleness, and trust-drift checks lack tests. |
| VG-4 | verification-gap | `eng/runner-relocation/verify_evidence.py:462-797` | medium | patch | Pre-verified gap: `final`-stage missing erasure/residual volumes, deleted UIDs, `preconditionUidUsed`, absence checks, chronology, and result review gates lack tests. |
| VG-5 | verification-gap | `eng/runner-relocation/collect_source.py:300-336,503-526` | medium | patch | Pre-verified gap: `runnerOwnedRbac` classification and `collect_source.py --output` CLI lack tests. |
| VGO-1 | verification-gap | `eng/runner-relocation/probe_isolation.py:72-88,180-190` | high | patch | Same root cause as BH-1: `ssl.SSLError`/unrecognized `OSError` after connect misclassified as `connection-refused`. |
| VGO-2 | verification-gap | `eng/runner-relocation/verify_evidence.py:408-414` | high | patch | Same root cause as BH-4: `routeInventorySha256` not hashed against `proof['routeInventory']`. |
| VGO-3 | verification-gap | `eng/runner-relocation/collect_source.py:224-228` | medium | patch | Same root cause as BH-12: `deployment.imageDigests` skips `initContainers`. |
| VGO-4 | verification-gap | `eng/runner-relocation/verify_evidence.py:593` | medium | patch | `quiescence.get('activeJobsRemaining') == 0` accepts Python boolean `False`. |
| VGO-5 | verification-gap | `eng/runner-relocation/collect_source.py:26-29` | high | patch | Same root cause as BH-11: exact-token secret check bypassed by `secret/<name>`, `configmaps,secrets`, or `secrets.v1`. |
| EC-1 | edge-case-hunter | `eng/runner-relocation/prepare.py:294` | medium | patch | Same root cause as BH-10: `SOURCES` silently drops missing files when `is_file()` is false. |
| EC-2 | edge-case-hunter | `eng/runner-relocation/collect_source.py:21-30` | high | patch | Same root cause as BH-11: `config` write/raw and `secret/*`/`--raw` bypass read-only Secret-free guard. |
| EC-3 | edge-case-hunter | `eng/runner-relocation/collect_source.py:45-71` | medium | patch | `_extract_deployment_references` omits `pod_spec.imagePullSecrets` from `referencedSecretNames`. |
| EC-4 | edge-case-hunter | `eng/runner-relocation/collect_source.py:224-234` | medium | patch | Same root cause as BH-12: `initContainers` image digests and privileged flags omitted from deployment inspection. |
| EC-5 | edge-case-hunter | `eng/runner-relocation/collect_source.py:329-350` | medium | patch | Same root cause as BH-12: `ClusterRoleBinding` omits `User`/`Group` namespace bindings and non-Calico shared group bindings. |
| EC-6 | edge-case-hunter | `eng/runner-relocation/collect_source.py:352` | medium | patch | Same root cause as BH-12: `kubectl auth can-i --list` omits `-n <namespace>`. |
| EC-7 | edge-case-hunter | `eng/runner-relocation/collect_source.py:403-414` | medium | patch | API URL with DNS hostname is mislabeled `ipv4` and implicit HTTPS/HTTP port defaults to `6443` instead of `443`/`80`. |
| EC-8 | edge-case-hunter | `eng/runner-relocation/probe_isolation.py:72-88` | high | patch | Same root cause as BH-1: post-connect `ssl.SSLError` and unknown `OSError` falsely pass as `connection-refused`. |
| EC-9 | edge-case-hunter | `eng/runner-relocation/probe_isolation.py:105-118` | high | patch | Same root cause as BH-2: `proxyUrl` lacks https TLS wrap, IPv6 bracketing, host validation, and SOCKS refusal. |
| EC-10 | edge-case-hunter | `eng/runner-relocation/probe_isolation.py:210` | medium | patch | `probe_route()` hardcodes `credentialsAbsent: True` even when called directly without running credential checks. |
| EC-11 | edge-case-hunter | `eng/runner-relocation/probe_isolation.py:224-234` | high | patch | Same root cause as BH-3: missing or unreadable `/proc/mounts` fails open as `passed: True`. |
| EC-12 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:255-258` | high | patch | Same root cause as BH-9: unnormalized IP addresses (`::ffff:192.168.1.30`, CIDR, whitespace) bypass forbidden host check. |
| EC-13 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:408-414` | high | patch | Same root cause as BH-4: `routeInventory` contents not hashed against `routeInventorySha256`. |
| EC-14 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:422-445` | medium | patch | Contradictory `routeInventory` with both `measuredAbsence: True` and concrete routes in the same category is accepted. |
| EC-15 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:589-614` | high | patch | Same root cause as BH-7: quiescence and revocation timestamps not ordered relative to phase checkpoints. |
| EC-16 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:593` | medium | patch | Same root cause as VGO-4: `activeJobsRemaining == 0` accepts boolean `False`. |
| EC-17 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:661-664` | medium | patch | Malformed `baseline.source.storageClaims` entries are silently skipped instead of failing closed. |
| EC-18 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:769-771` | high | patch | Same root cause as BH-6/BH-7: `oldImageAbsence.checkedAt` is discarded and empty `baseline_digests` passes. |
| EC-19 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:792-801` | medium | patch | Same root cause as BH-8: `reviewerPrincipal` can equal `operator` or signer `principal`. |
| EC-20 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:829` | low | patch | `schemaVersion == 1` accepts Python boolean `True`; direct 1-line fix `type(...) is int`. |
| EC-21 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:875-879` | high | patch | Same root cause as BH-7: `post-cutover` accepts `disable-scheduling` checkpoint with non-empty `activeJobIds`. |
| EC-22 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:530-560` | high | patch | Same root cause as BH-7: `normalTriggerRuns` lacks upper bound before removal and can reuse `postRemovalRuns` `jobId`s. |
| EC-23 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:338-392` | high | patch | Same root cause as BH-5: `_validate_probe_list` does not require every `(routeId, probeType)` pair. |
| EC-24 | edge-case-hunter | `eng/runner-relocation/verify_evidence.py:709-741` | high | patch | Same root cause as BH-9: `deletedResourceIdentities` does not enforce runner-owned RBAC, ConfigMap, and Secret deletions. |
| VG2-1 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:30-32,150-177` | medium | patch | Pre-verified gap: `initialize-apt`, `dapr-init` actions, `domain-release.yml`, and `domain-ci`/`domain-ci-v2` with/without `integration-test-projects` lack unit tests. |
| VG2-2 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:54-94` | medium | patch | Pre-verified gap: local-script blocker propagation (`dockerSocket`, `daprInit`, `privilegedFlag`, `publishContainer`, `sudoCommand`, `kindCluster`) and traversal/symlink containment lack unit tests. |
| VG2-3 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:274-286,315` | medium | patch | Pre-verified gap: `summary.blockerWorkflowCounts` and non-trial `summaryStatus` aggregations lack assertions. |
| VG2-4 | verification-gap | `eng/runner-relocation/prepare.py:31,35` | low | patch | Pre-verified gap: `attempt.json['sourceHashes']` is not asserted to include `prepare.SOURCES` entries (`evaluate_same_host_jobs.py` and its test). |
| VGO2-1 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:143-226` | high | patch | Missing job-level `container:`/`services:` detection and Python `subprocess.run(["docker", ...])` detection misclassify `Hexalith.FrontComposer/mutation-property-nightly.yml` and `Hexalith.EventStore/phase-4-high-risk-nfr-story-done.yml` as `no-container-engine-required`. |
| VGO2-2 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:196` | high | patch | Gating `non-linux-runner-required` on absence of Linux runners misclassifies mixed-OS workflows (`Hexalith.Builds/builds-ci.yml` with `windows-latest` and `macos-latest`) as `no-container-engine-required`. |
| VGO2-3 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:31` | medium | patch | `INTEGRATION_TEST_PROJECTS_RE` matches empty YAML quotes (`''`/`""`), falsely flagging `Hexalith.Memories/ci.yml:175` as `usesDaprInit: true`. |
| VGO2-4 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:30` | medium | patch | `USES_DAPR_INIT_ACTION_RE` misses `./references/Hexalith.Builds/Github/dapr-init` in `Hexalith.EventStore/payload-protection-lifecycle.yml:45`. |
| VGO2-5 | verification-gap | `eng/runner-relocation/evaluate_same_host_jobs.py:47` | high | patch | `LOCAL_SCRIPT_CALL_RE` requires leading `./` and only scans `scripts/` and `tests/tools/`, missing `python3 -B scripts/story-2-8-proof-observer.py`, `bash scripts/...`, `tools/verify-production-deployment.ps1`, and `eng/`. |
| EC2-1 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:37` | high | patch | `PRIVILEGED_FLAG_RE` lacks `re.MULTILINE` (missing YAML `privileged: true` on line 2+) and misses `--privileged=true`. |
| EC2-2 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:47` | high | patch | Same root cause as VGO2-5: `LOCAL_SCRIPT_CALL_RE` skips scripts invoked without `./` or under `eng/`/`tools/`. |
| EC2-3 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:54-94` | high | patch | `_inspect_local_scripts` omits `QEMU_BINFMT_RE`/`KUBECTL_USAGE_RE` and Python `subprocess` list args (`['sudo', ...]`, `['docker', ...]`) or PowerShell `Invoke-Checked kind/docker`. |
| EC2-4 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:111-127` | medium | patch | `_extract_runs_on` misses same-indent YAML sequences, inline `{group:...}` mappings, and inline `#` comments. |
| EC2-5 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:97-140` | medium | patch | `_extract_runs_on` does not resolve `${{ matrix.<key> }}` runner labels against `strategy.matrix` lists. |
| EC2-6 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:196-197` | high | patch | Same root cause as VGO2-2: mixed-OS workflows are misclassified as `no-container-engine-required`. |
| EC2-7 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:173-177` | high | patch | Same root cause as VGO2-1: `container:`, `services:`, `uses: docker://`, and `docker/{build-push,setup-buildx,login}-action` are undetected. |
| EC2-8 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:27-32` | medium | patch | Same root cause as VGO2-4: local `./references/Hexalith.Builds` actions and `.yaml` reusable workflows are missed. |
| EC2-9 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:31,151-171` | high | patch | Same root cause as VGO2-3 (empty quotes) plus `domain-ci` callers passing non-empty `aspire-test-project` or `aspire-browser-project` miss `domain-ci.yml`'s `sudo apt-get` and `dapr-init`. |
| EC2-10 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:230-236` | medium | patch | `evaluate_workspace()` does not enforce `project_root.is_dir()` directly or guard against symlinked `references/`. |
| EC2-11 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:254-259` | medium | patch | Workflow directory/file symlinks can escape `repo_path.resolve()`. |
| EC2-12 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:278-286` | medium | patch | Repositories or uninitialized submodules with zero workflows report `no-container-engine-required` instead of `no-workflows-found`. |
| EC2-13 | edge-case-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:335-339` | low | patch | `--output ''` falls through to stdout and `--output` does not reject symlinked output paths. |
| EC2-14 | edge-case-hunter | `_bmad-output/implementation-artifacts/4-3-relocate-the-privileged-forgejo-runner.md:38` | high | patch | Same root cause as VGO2-2: progress summary repeats undercounted non-Linux workflow total omitting `Hexalith.Builds/builds-ci.yml`. |
| EC2-15 | edge-case-hunter | `_bmad-output/implementation-artifacts/4-3-relocate-the-privileged-forgejo-runner.md:36-38` | high | patch | Same root causes as VGO2-1/VGO2-5/EC2-3: progress summary repeats undercounted sudo/container totals omitting `ci-lifecycle-qualification.yml` and `mutation-property-nightly.yml`. |
| BH2-1 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:47,54-94` | high | patch | Same root causes as VGO2-5/EC2-3: omits no-`./` scripts, `tools/`/`Tools/`/`eng/`, Python `subprocess` list args, and `kind`/`sudo`/`docker` in referenced helpers (`story-2-8-proof-observer.py`, `verify-production-deployment.ps1`). |
| BH2-2 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:143-226` | high | patch | Same root cause as VGO2-1: missing job-level `container:`/`services:` detection (`mutation-property-nightly.yml`). |
| BH2-3 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:196-197` | high | patch | Same root causes as VGO2-2/EC2-5: mixed-OS `non-linux-runner-required` suppression and unresolved `matrix.os`. |
| BH2-4 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:38,163` | high | patch | Missing OS-package privilege detection for `playwright install --with-deps` / `playwright install-deps` / bare `apt-get install` (`Hexalith.EventStore/advisory-tests.yml:60`). |
| BH2-5 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:27-32,150-177` | high | patch | Same root causes as VGO2-3/VGO2-4/EC2-8/EC2-9: empty quotes, `aspire-test-project`/`aspire-browser-project`, `.yaml`, and `docker/*` actions. |
| BH2-6 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:50-51,97-140` | medium | patch | Same root cause as EC2-4: flow-mapping `runs-on`, same-indent sequences, and inline `#` comments. |
| BH2-7 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:34,37` | medium | patch | `PRIVILEGED_FLAG_RE` omits `--privileged=true` and host-isolation flags (`--cap-add`, `--pid=host`, `--network=host`, `--ipc=host`, `--device`, `--security-opt`); `DOCKER_SOCK_RE` omits `/run/docker.sock` and containerd/CRI-O sockets. |
| BH2-8 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:229-295` | medium | patch | Same root causes as EC2-10/EC2-11/EC2-12 plus missing `.gitea/workflows/` scan and skipped symlinked `references/*` recording. |
| BH2-9 | blind-hunter | `_bmad-output/implementation-artifacts/evidence/epic-4/4-3/20261201t1808z-same-host-job-evaluation/same-host-job-evaluation.json:2` | medium | patch | Directory timestamp `20261201t1808z` disagrees by 1 hour with UTC `capturedAt` (`17:08Z`), and report omits repository HEAD commit SHAs and workflow file SHA-256 digests. |
| BH2-10 | blind-hunter | `eng/runner-relocation/verify_evidence.py:955-989` | medium | patch | Distinct deleted resources in `deletedResourceIdentities` can reuse the same `receiptSha256`; negative tests omit missing-key, malformed-hex, and Namespace/PVC receipt checks. |
| BH2-11 | blind-hunter | `eng/runner-relocation/evaluate_same_host_jobs.py:335-343` | low | patch | Same root causes as VG2-1/VG2-2/EC2-13 plus `main()` discards constant refusal codes on stderr and stdout/`no_sensitive_fields` paths lack tests. |
| BH2-12 | blind-hunter | `_bmad-output/implementation-artifacts/4-3-relocate-the-privileged-forgejo-runner.md:36-38,137` | medium | patch | Progress summary does not note multi-blocker overlap, repeats stale counts/timestamp link, and prose status conflicts with frontmatter while in-review. |
