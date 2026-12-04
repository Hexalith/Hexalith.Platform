# Forgejo runner relocation preparation

[Story 4.3](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-relocate-the-privileged-forgejo-runner-plan.md) defines the migration. The preparation and verification commands work offline. The source observer makes read-only Kubernetes queries, and the in-job probe measures inventoried network paths. Provisioning, scheduling, revocation, erasure and resource deletion are operator actions. A passing offline checkpoint confirms signatures and evidence consistency.

The [2026-10-07 source observation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-3/20261007t153645z-source-observation/source-observation.json), [2026-12-01 read-only observation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-3/20261201t1309z-read-only-observation/source-observation.json), and post-upgrade [2026-12-02 read-only observation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-3/20261202t1631z-read-only-observation/source-observation.json) confirm `192.168.1.30` is `node1` (now on Kubernetes `v1.36.7`) and the application API endpoint. The privileged `dind` runner still runs there. Token automount is disabled in its current pod template; external placement, credential absence and network isolation remain unproved. Its 10 GiB action cache and 40 GiB Docker cache use local OpenEBS PVs with `Delete` reclaim policy. Deletion policy does not prove secure erasure. These unsigned sanitized observations contain neither a verified registered runner identity nor a Forgejo job census and cannot serve as an approved cutover baseline. SSH host access was not verified.

## Prepare a private attempt

Select a new dedicated evidence root outside every Git checkout and existing recovery custody. The helper rejects shared roots, symlinks, reused attempts and enclosing `.git` directories or gitfiles, and creates directories with mode 0700 and files with mode 0600 even under a permissive umask.

```bash
python3 eng/runner-relocation/prepare.py prepare \
  --evidence-root "$RUNNER_RELOCATION_EVIDENCE_ROOT" \
  --attempt-id "$RUNNER_RELOCATION_ATTEMPT_ID" --operator "$RUNNER_RELOCATION_OPERATOR"
run-with-temp python3 -B -m unittest discover -s eng/runner-relocation -p 'test_*.py' -v
git diff --check
```

## Read-only cluster observer and in-job isolation probe

Collect a strictly read-only, Secret-free Kubernetes source, storage, RBAC, and cluster-side route observation (never queries Kubernetes `Secret` objects and never mutates resources):

```bash
python3 -B eng/runner-relocation/collect_source.py \
  --output /path/to/sanitized-source-observation.json
```

`collect_source.py` separates bindings dedicated to the runner ServiceAccount or its namespace group from shared bindings. The shared list includes bindings with both runner and unrelated subjects and marks them `doNotDeleteSharedClusterRbac: true`. The operator confirms ownership before adding a binding to the signed removal inventory. The permission query impersonates the runner ServiceAccount and its Kubernetes groups in the runner namespace. Host-side DNS answers, load-balancer/VIP routes and proxy or tunnel paths require measurement from the isolated external host.

Inside a Forgejo CI job container on the replacement runner host, run the stdlib-only isolation and absent-credential probe against the complete route inventory (add `--same-host-rootless` under `placementMode: same-host-rootless` to also verify host container-runtime sockets are absent and unmounted):

```bash
python3 -B eng/runner-relocation/probe_isolation.py \
  --route-inventory /path/to/route-inventory.json \
  --attempt-id "$RUNNER_RELOCATION_ATTEMPT_ID" \
  --job-id "$FORGEJO_JOB_ID" \
  --host-id "$RUNNER_TARGET_HOST_ID" \
  --runner-instance-id "$RUNNER_INSTANCE_ID" \
  --output /path/to/probe-result.json
```

`probe_isolation.py` records each route's destination, SNI, port, address family and mechanism with its attempt and job identity. Direct HTTP(S) checks request `/version` and `/api/v1/namespaces` for the two API probe types. TCP endpoints use connection attempts, and HTTP(S) proxy endpoints use CONNECT to the inventoried destination. A connected TCP endpoint, any response from the cluster, or a successful CONNECT fails isolation. A proxy `403` is eligible only with matching deny audit evidence, as are an unreachable proxy, DNS failure or timeout. Other proxy statuses, including authentication and upstream errors, fail the probe.

Use `http-proxy` or `https-proxy` and a matching `proxyUrl` without credentials for HTTP(S) CONNECT paths. A SOCKS path or another unsupported tunnel mechanism stops local verification and requires a probe for that mechanism before cutover. Credential checks record mount and file counts and environment variable names. Inspect the remaining job-specific credential surfaces during qualification.

## Same-host workflow requirement evaluation

To evaluate checked-in workflow requirements across `Hexalith.Platform` and all direct `references/*` submodules before proposing any same-host placement change (read-only, offline):

```bash
python3 -B eng/runner-relocation/evaluate_same_host_jobs.py \
  --output /path/to/same-host-job-evaluation.json
```

`evaluate_same_host_jobs.py` scans `.forgejo/workflows/`, `.gitea/workflows/`, and `.github/workflows/` (plus referenced local `scripts/`, `tools/`, `Tools/`, `tests/tools/`, `tests/`, and `eng/` helpers, rejecting symlinks and path traversal), records repository `headCommit` and per-workflow `sha256` digests, and classifies each workflow as `no-container-engine-required`, `requires-rootless-engine-trial` (including job `container:`/`services:`, `docker://`, and `docker/*-action`), `non-linux-runner-required`, or `blocked-for-same-host` (explicit Docker/containerd/CRI-O sockets, QEMU/`binfmt`, `kind`, privileged/host-namespace flags, `sudo`/bare `apt-get install`/Playwright `--with-deps`, or dedicated `self-hosted` runner group). Passing or running this evaluation never relaxes G1 or authorizes same-host placement.

Under `placementMode: same-host-rootless`, place `same-host-job-evaluation.json` inside the private attempt directory (`$RUNNER_RELOCATION_EVIDENCE_ROOT/evidence/epic-4/4-3/$RUNNER_RELOCATION_ATTEMPT_ID/same-host-job-evaluation.json`) and set owner-only permissions (`chmod 0600`, because `evaluate_same_host_jobs.py --output` uses the ambient umask). Bind its exact byte SHA-256 in `administrator-decisions.json` (`sameHostException.workflowEvaluationSha256`), `target-host-attestation.json` (`sameHostRootlessControls.workflowAllowlist.workflowEvaluationSha256`), and `runner-relocation-result.json` (`evidenceSha256["same-host-job-evaluation.json"]`).

## Offline evidence bundle verification

Verify a signed private evidence bundle offline at each relocation gate (`target-placement`, `pre-cutover`, `post-cutover`, or `final`):

```bash
python3 -B eng/runner-relocation/prepare.py check-bundle \
  --bundle "$RUNNER_RELOCATION_EVIDENCE_ROOT/evidence/epic-4/4-3/$RUNNER_RELOCATION_ATTEMPT_ID" \
  --stage final \
  --allowed-signers "$RUNNER_RELOCATION_ALLOWED_SIGNERS" \
  --principal "$RUNNER_RELOCATION_ADMINISTRATOR"
```

`check-bundle` verifies SSH signatures, trust/verifier digest stability, sensitive-field/value absence, freshness, all five Administrator decisions, target placement and non-co-residency (requiring `no-staging-or-production-executor`, `no-recovery-executor`, and `no-module-code-sandbox` in both modes; `separate-host` default unconditionally refuses `node1`, `192.168.1.30`, and any cluster node identity; signed `same-host-rootless` mode verifies the exact byte SHA-256 of the approved 2026-12-01 Sprint Change Proposal, requires dedicated non-root OS user `uid > 0` and `gid > 0`, non-privileged `primaryGroup` and `supplementaryGroups`, dedicated rootless container engine, `privilegedContainersAllowed: false`, `noNewPrivilegesEnforced: true`, `hostRuntimeSocketsAccessible: false`, systemd/cgroup CPU/memory/PID/disk quotas, a hash-bound bundled `same-host-job-evaluation.json` cross-checked against every allowlisted workflow's path/digest/zero-blocker status, job-matrix `placementMode`, allowlisted `workflowPath`/`workflowSha256`, and `untrustedPullRequest: false` enforcement, loopback and node-IP API route probing, and `no-host-runtime-socket-access` including host-socket env-var inspection), VM underlying-host attestation, non-overlapping validation vs production labels, complete route category coverage and measured-absence accounting, strict probe refusal (failing HTTP `401`/`403` and unbound `dns-failure`/`timeout`), job-matrix coverage across validation/normal-trigger/post-removal runs, quiescence, old-runner revocation and denial proofs, secure storage erasure (refusing Kubernetes `Delete` reclaim policy as erasure proof), independent provider-side residual checks, exact deleted UIDs, namespace and old-image absence, and exact byte SHA-256 bindings in `runner-relocation-result.json`. Offline verification always reports `mutationAuthorized: false`, `operationalAcceptance: false`, and `complete: false`.

This creates `evidence/epic-4/4-3/<attempt-id>/` under the private root, records story/context/inventory/tool/test/runbook hashes and writes unsigned pending templates. Unknown identities, digests, window, policies and proofs remain null or empty; `accepted`, `mutationAuthorized`, `operationalAcceptance` and `complete` remain false. Preserve this preparation attempt. Create a separate operational attempt for fresh measured evidence and approvals. Never overwrite a failed or superseded record. Commit only a reviewed sanitized summary and digests, not private operational records or credentials.

Before provisioning, the Administrator supplies all five decision groups from the story: placement mode (`separate-host` default or `same-host-rootless` referencing the approved 2026-12-01 Sprint Change Proposal with dedicated non-root OS user, rootless engine, resource-quota policy, and scoped workflow allowlist), host/VM identity and owner with hardening/patching/encryption/backup/network policies; required egress and complete cluster denies; approved labels/capabilities and repository/job matrix; secret-store enrollment/rotation; and disposable-cache policy or an explicit scanned migration exception. Bind exact runner/runtime versions and artifact digests, named operators, source baseline and cutover window. No target or software version is selected by these templates.

## Collect the source and guard each transition

Collect the current cluster identity and node addresses, namespace and Deployment UID/resourceVersion, image digests, pod-template/configuration digests, effective runner configuration digest and Forgejo registered runner ID into `source-baseline.json`. Hash full effective configuration in protected memory through the approved collector. Record Secret resource identity/version and protected configuration digests without fetching or retaining Secret values in these records. Include exact ServiceAccount, ConfigMap, Secret and runner-owned RBAC identities, non-secret issuer identifiers for runner-specific registry/job credentials in `runnerSpecificCredentialIds`, and the bound PV name, UID and reclaim policy for each runner storage claim. Collect active jobs from Forgejo for the exact source registration. Preserve every required configuration in approved custody outside the namespace before removal.

Sign measured baseline, Administrator decisions and each current checkpoint with externally held approved keys using SSH namespace `hexalith-runner-relocation`. Keep the Administrator `allowed_signers` trust file outside Git under separate protected custody; the helper never generates or approves a production signing key. Set `sourceBaselineSha256` to the baseline's exact byte SHA-256, not a reserialized JSON digest. Approval must follow collection of that baseline and precede the current reread. Each record binds `story: "4.3"`, `attemptId`, `capturedAt` and `expiresAt`; decisions additionally bind `accepted: true`, `operatorIds`, `approvedPhases`, `cutoverWindow` and a `checkpointMaxAgeSeconds` of at most 60 seconds.

Immediately before each of `disable-scheduling`, `revoke-credentials`, `delete-resources` and `delete-namespace`, collect a fresh phase checkpoint. Include `collectionStartedAt`, `capturedAt`, `activeJobsObservedAt`, a readable exact-source `activeJobIds` census and `deploymentPresent`. Run:

```bash
python3 eng/runner-relocation/prepare.py check-source \
  --baseline "$RUNNER_RELOCATION_BASELINE" \
  --decisions "$RUNNER_RELOCATION_DECISIONS" \
  --checkpoint "$RUNNER_RELOCATION_CHECKPOINT" \
  --allowed-signers "$RUNNER_RELOCATION_ALLOWED_SIGNERS" \
  --principal "$RUNNER_RELOCATION_ADMINISTRATOR" \
  --phase "$RUNNER_RELOCATION_PHASE"
```

All three JSON files and their adjacent `.sig` files must be owner-only outside Git. The CLI actually verifies all signatures with `/usr/bin/ssh-keygen -Y verify`, then checks exact source UID/resourceVersion/config/template/registration equality, window/expiry, reread chronology and the current job census. It permits active jobs when disabling new scheduling, and rejects active jobs before revocation or deletion. Any change requires re-inventory and renewed approval; never refresh a resourceVersion silently.

After deleting the exact source Deployment, the final namespace checkpoint must reread its absence and current namespace identity. Carry the archived source identity in `source`, set `deploymentPresent: false`, and include `sourceDeletionReceipt` with that identical `source`, measured `deletedAt`, `absenceVerified: true` and `evidenceSha256` binding the exact protected deletion/absence receipt. Use the same timestamp and digest in the Deployment's `deletedResourceIdentities` entry in `source-removal.json`, with the digest in `receiptSha256`. A fresh namespace reread and independently reviewed receipt establish lineage. Stop if lineage is ambiguous or a replacement Deployment exists.

This CLI provides a source guard only. Independent review must additionally verify the target, complete job matrix, isolation, preserved configuration, revocation and storage prerequisites below. Re-read at actual request dispatch, use native UID/resourceVersion preconditions for each explicitly inventoried resource, and require a fresh guard for each revocation/deletion operation. Do not use a blanket namespace/resource deletion or a check as a lasting permission. Stop on drift, stale evidence, unreadable jobs or API precondition conflict.

## External placement and validation

1. Prove placement and non-co-residency: under `separate-host`, prove the host/VM is neither `node1` nor another designated cluster node (for a VM, attest its underlying host and co-resident workloads); under `same-host-rootless` on `node1`, prove dedicated non-root OS user (`uid > 0`, `gid > 0`, non-privileged primary and supplementary groups), dedicated rootless container engine (`privileged: false`, `no-new-privileges`, zero host container-runtime sockets), active systemd/cgroup CPU/memory/PID/disk quotas, and a hash-bound bundled `same-host-job-evaluation.json` cross-checked against the workflow allowlist. In both modes, prove the host runs no staging, production, or recovery executor or module-code sandbox. Verify approved encryption, patching, audit logs, isolation mode and named-operator access. Record attestation and effective firewall/proxy configuration digest in `target-host-attestation.json`.
2. Enumerate the configured control-plane endpoint, every DNS alias and A/AAAA answer, API/load-balancer/VIP/node IPv4 and IPv6 address, service/pod CIDRs, representative service/pod destinations, and management/bastion/tunnel plus HTTP(S)/SOCKS proxy paths. Record each route's family, alias/address, port, SNI variant and mechanism. Account for absent IPv6/proxy/tunnel paths with measured inventory evidence; an empty list does not prove absence. Deny all cluster paths, including through otherwise allowed proxies, while allowing only approved Forgejo/source/dependency/authenticated-registry egress. Record the complete inventory in `cluster-isolation-proof.json`.
3. Install only the approved pinned runner/runtime artifacts. Enroll with a new secret-store-issued registration credential through the approved private procedure. Provide no kubeconfig, ServiceAccount token, cluster certificate, cloud cluster credential or mounted Kubernetes Secret. Never copy the source registration credential or PVCs. Keep caches disposable unless the Administrator approved and scanned a specific exception.
4. Assign the external runner an exclusive non-production validation label. Keep source scheduling available on its existing labels for this validation; never give both runners the same production labels. Confirm Forgejo registration/host/runner instance identities unambiguously.
5. Run every approved repository/commit through checkout, dependency restore, build, unit tests, container build and authenticated registry push/pull by exact digest. Record `placementMode` on `external-runner-job-matrix.json` and on every job run (in both `separate-host` and `same-host-rootless` modes), along with job IDs, trigger, commit, host, runner instance, individual required outcomes and artifact digests. Under `same-host-rootless`, also record `workflowPath`, `workflowSha256`, and `untrustedPullRequest: false` on every run and cover every allowlisted workflow for each approved matrix repository in every phase (`validationLabelRuns`, `normalTriggerRuns`, `postRemovalRuns`).
6. Inside the actual job container, probe every inventoried alias, IPv4/IPv6 endpoint, direct-IP/SNI variant, proxy/tunnel route and representative service/pod address for discovery, namespace listing and Service access. Require network refusal and absent credentials. An API 401/403 proves the API was reached and fails network isolation. DNS failure or timeout alone needs contemporaneous firewall/proxy/audit events bound to the attempt, job, destination and probe. Inspect mounts and environment/files for Kubernetes/cloud credentials through a protected collector; record only check names/outcomes/digests, never values or credential contents. Repeat after removal.

## Cutover, revocation and storage removal

After the whole validation matrix and isolation checks pass, quiesce source scheduling under a fresh identity guard, wait for existing jobs to finish, and verify no new source jobs start. Cut over production labels without overlap. Run the entire matrix again through normal Forgejo triggers and confirm it executes exclusively on the external host before removing the source.

Under a new guard, rotate/revoke the exact old registration and every source-specific registry/job credential through their authoritative issuers and secret store. Independently test that the old runner identity can neither receive jobs nor authenticate. Rotation of an enrollment token alone may not revoke an already registered runner; bind the registered identity and its actual authentication credential. Retain sanitized issuer/audit/revocation receipts only. Stop if any credential cannot be revoked. Repair the isolated runner or provision another isolated host on failure; reopening the in-cluster runner is forbidden.

Inventory every runner PVC/PV UID, binding, reclaim policy, storage class, backing volume/directory identity, workspace, VolumeSnapshot/VolumeSnapshotContent, storage-provider snapshot and backup copy. Kubernetes snapshot discovery does not inventory provider snapshots. Establish ownership and preserve required configuration outside the namespace. The source's local `Delete` PV policy is not an erasure receipt. Before namespace removal, securely erase or cryptographically destroy cache/workspace data and all retained copies under the approved backend-specific procedure. Do not destroy a shared encryption key or erase a shared directory/device. Require independent verification and provider-side residual checks for retained/released PVs, volumes, directories, snapshots and provider objects; inability to verify closes removal.

After each fresh source guard and resource-specific precondition, delete the approved source Deployment, ServiceAccount, associated namespaced/cluster RBAC, runner-only PVCs, ConfigMaps and Secrets. Record each exact kind, name and UID and its unique `receiptSha256` erase/delete receipt (enforced by `verify_evidence.py` for every entry in `deletedResourceIdentities`). Finish erasing each PVC's backing volume and its snapshots before deleting the PVC. Revalidate the namespace UID/resourceVersion and source deletion lineage immediately before deleting it. Stop on replacements, extra or unowned resources, namespace-only required configuration or incomplete erasure.

Finally verify namespace/resource absence, no old runner image/digest in any pod, old-credential denial, passing normal jobs on the external host, and continued refusal of every inventoried direct/proxied IPv4/IPv6 path. In `sourceResourceAbsence`, list the exact removed identities checked by name and UID and bind the readback evidence. Record quiescence, guards, credential revocations, identities, storage/receipt/residual checks and post-removal jobs in `source-removal.json`. Sign `runner-relocation-result.json` after independent review accepts measured evidence for all acceptance criteria, bind the exact evidence byte hashes, and commit the sanitized summary.
