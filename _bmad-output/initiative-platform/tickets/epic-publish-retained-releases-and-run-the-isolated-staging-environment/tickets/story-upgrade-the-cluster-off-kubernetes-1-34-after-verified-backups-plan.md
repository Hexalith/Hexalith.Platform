---
ticket: 1
status: "done"
type: "feature"
v6_key: "4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu"
v6_source: "_bmad-output/implementation-artifacts/4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu.md"
baseline_revision: "7c2f0f89f29c79f5d7ab4b731155e2cb07fc690f"
v6_record_status: "done"
title: 'Upgrade the cluster off Kubernetes 1.34 after verified backups'
epic: 4
story: 1
created: '2026-09-28'
baseline_commit: '7c2f0f89f29c79f5d7ab4b731155e2cb07fc690f'
route: 'dispatch'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-4-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md'
depends_on:
  - '4-0-prove-off-node-backups-and-isolated-restores'
  - '4-27-retire-kubesphere-without-changing-workload-data'
---

# Story 4.1: Upgrade the cluster off Kubernetes 1.34 after verified backups

As Administrator,
I want the designated cluster on a supported Kubernetes minor before staging exists,
So that the single-node outage occurs before new workloads depend on it and before Kubernetes 1.34 reaches end of life on 2026-10-27.

## Scope and current state

This story owns upgrade preparation, the sequential kubeadm mutation and post-upgrade verification. Story 4.0 exclusively owns the off-node backup and isolated-restore proofs.

The resumed bmad-build invocation on 2026-10-23 is constrained by its implementation workflow to sequential, local-only work: no push or remote operations. Inspect retained evidence and complete useful local preparation within that boundary. Do not substitute local checks for fresh operational proofs, sign an open hop gate, advance operational checkboxes without their required evidence, or claim the actual upgrade complete.

At 2026-09-28T12:51:19Z, context `jpiquot@local` served Kubernetes v1.34.9 from control-plane/worker `node1` on Ubuntu 24.04.3 LTS with containerd 2.3.3. Kubeadm configuration names external etcd at `192.168.1.30:2379`. Keycloak, OpenBao, Memories and Forgejo all run on `node1`, so the upgrade is a planned full-workload outage.

Current supported branches are 1.35–1.37. Resolve each exact current patch and package/image digest immediately before the maintenance window; do not freeze a stale patch in this artifact. Traverse minor versions one at a time.

## Mutation gate

Preparation may start immediately, but no `kubeadm upgrade`, node drain, package mutation or reboot may occur until all conditions below pass:

1. Story `4-0-prove-off-node-backups-and-isolated-restores` is `done` in `../../../archive-v6/sprint-status.yaml`.
2. `backup-gate.json`, all three Keycloak, OpenBao and Memories restore proofs, and the passing final Story 4.0 `validation/validation.json` have valid Administrator-approved signatures. Proof/gate timestamps are unexpired and final validation is fresh under the signed recovery policy. Final validation is bound to the exact backup-gate and evidence-manifest SHA-256, recovery ID and policy SHA-256; readable immutable off-node objects have matching checksums. A missing, stale, unsigned, failed or differently bound final validation closes the gate even when sprint status says `done`.
3. The maintenance window and single-node outage are approved, incident command and rollback owners are present, and all workload owners acknowledge the outage.
4. A fresh external-etcd snapshot for `192.168.1.30:2379` passes integrity/status checks and an isolated restore rehearsal. The restored target must reach member health and match the signed source revision, key-count/hash and approved non-secret canaries; credentials and key material are not recorded in Git.
5. An encrypted, access-controlled, off-node recovery bundle covers node-local kubeadm configuration, static-pod manifests, PKI/certificate/key material, package/repository state and kubelet configuration with owner/mode-preserving checksums and a tested recovery procedure.
6. Kubeadm's live preflight/plan reports a valid sequential path and the exact target patch remains supported; deprecated-API/resource scans and the compatibility matrix for CNI, CoreDNS, kube-proxy, CSI/storage, CRDs, admission webhooks and installed operators/add-ons show no blocker for that hop.
7. A disposable PVC/pod probe on every required dynamic `StorageClass` has provisioned, written, read and cleaned up successfully immediately before the hop.

Any failed condition closes the gate. Preparation evidence is not mutation authorization.

## Ordered tasks

- [x] Capture the sanitized baseline inventory and identify the single-node outage boundary.
- [x] Create the access-controlled attempt directory `evidence/epic-4/4-1/<attempt-id>/` and record operator, approver, window, incident channel, source version, intended minor hops and evidence hashes.
- [x] Validate the Story 4.0 gate exactly as described above and retain a signed validation result bound to this attempt ID.
- [x] Prepare the upgrade without mutation:
  - [x] Record control-plane, kubelet, kubeadm, kubectl, container runtime, CNI, kube-proxy and API versions; capture node/PVC/workload health without Secret data.
  - [x] Resolve the Kubernetes release notes and kubeadm binary/image identities for the candidate 1.34 → 1.35 hop. Record the exact current patch, upstream source and digest/version; refresh at the actual hop.
  - [x] Run kubeadm planning/preflight appropriate to the current hop; record warnings and blockers. Never bypass a failed preflight.
  - [x] Confirm external etcd health, integrity-check a fresh snapshot, restore it into an isolated target, and record matching revision/key-count/hash/canary evidence plus signed cleanup of the target.
  - [x] Hash and transfer the node-local kubeadm/static-pod/PKI/kubelet/package recovery bundle to the approved encrypted off-node store, then independently read back and checksum it without exposing private material.
  - [x] Inventory live/desired API versions and run deprecated/removed-API scans. Record a complete per-hop compatibility result for Calico/CNI, CoreDNS, kube-proxy, OpenEBS/storage, CloudNativePG, Dapr, Traefik, cert-manager and every installed CRD operator/admission webhook. Partial version-presence checks do not clear this task.
  - [x] Run the disposable dynamic-storage provision/write/read/delete probe against each required `StorageClass` and prove provider volumes are cleaned up; refresh immediately before any actual hop.
  - [x] Record rollback/stop decisions under the accountable recovery procedure. Kubeadm downgrade is not a rollback; recovery means stopping, preserving diagnostics and following the approved control-plane/etcd/workload recovery procedures.
- [x] Record pre-outage health for concrete workloads: `Cluster/keycloak-postgres` and Keycloak pods in `keycloak`; `StatefulSet/hexalith-keys` in `openbao`; `StatefulSet/redis-stack`, `StatefulSet/falkordb`, Memories deployments and `StatefulSet/access-telemetry-postgresql` in `hexalith-memories`; Forgejo and `Deployment/forgejo-runner` in their namespaces.
- [x] Before every minor hop, sign a new per-hop mutation gate that revalidates Story 4.0 proof and final-validation signature/freshness/bindings, the fresh isolated-etcd-restore result, node recovery bundle, exact target patch, deprecated-API/add-on compatibility, dynamic-storage proof, workload health, owners and outage approval.
- [x] After the per-hop mutation gate is signed open, quiesce applications with their approved procedures and require every tracked workflow terminal; cordon `node1` and observe `spec.unschedulable=true`; drain it to terminal success with only explicitly approved static-pod/DaemonSet/local-data exceptions recorded. Do not begin kubeadm while quiesce, cordon or drain is pending, failed or ambiguous.
- [x] For that hop, upgrade the control plane first, then kubelet/kubectl packages as required; restart only the components called for by the selected Kubernetes instructions. Record every command version, exit result and resulting component version without credentials.
- [x] Require API readiness, `node1` Ready, CNI/add-on/operator health, deprecated-API scan clearance, external-etcd health, version-skew compliance and a fresh dynamic-storage provision/write/read/delete proof before uncordoning. If another minor hop is required, repeat planning and the full gate for the next current patch; never skip a minor.
- [x] Restore service and verify the pre-outage workload set:
  1. Keycloak deployment and `Cluster/keycloak-postgres` ready, login/OIDC smoke checks pass, and database health matches baseline.
  2. OpenBao raft peers healthy/unsealed through the custodian workflow and an approved read/write canary passes without exposing values.
  3. Memories Redis/FalkorDB persistence health, Memories API/MCP health and representative search checks pass; use Story 4.0 recovery only through the approved restore procedure if needed.
  4. Forgejo repository/UI health and runner status match the pre-outage expectation.
- [x] Record final server, node, kubeadm, kubelet, kubectl, runtime and workload versions plus the complete health/restore outcome in `upgrade-result.json`; sign the result and a sanitized summary.

## Evidence outputs

The attempt must produce signed or checksummed records for `gate-validation.json`, one `hop-gate-<from>-to-<to>.json` per hop, `preflight.json`, `external-etcd-recovery-point.json`, `external-etcd-isolated-restore.json`, `node-recovery-bundle.json`, `api-addon-compatibility.json`, `dynamic-storage-proof.json`, `maintenance-transition.json`, `pre-upgrade-health.json`, one `minor-hop-<from>-to-<to>.json` per hop, `post-upgrade-health.json` and `upgrade-result.json`. Full logs and node/PKI recovery material remain encrypted and access controlled. The committed summary contains no kubeconfig, certificates, private keys, tokens, Secret values, database rows or OpenBao data.

## Stop conditions

- Stop before mutation if any Story 4.0 proof or its final validation is absent, stale, unsigned, unreadable, checksum-invalid, differently bound or failed.
- Stop if the exact target patch is unsupported, version skew is invalid, a kubeadm preflight fails, isolated etcd restore/integrity evidence or the node recovery bundle is incomplete, any deprecated API/add-on is incompatible, the functional storage probe fails, external etcd is unhealthy, the outage lacks approval, or an accountable owner is unavailable.
- Stop unless quiesce, cordon and drain have each reached and recorded their defined terminal-success state.
- Stop after any hop if the API, node, CNI, DNS, storage, external etcd or a protected workload is unhealthy. Do not begin another minor hop.
- Do not improvise a kubeadm downgrade or replace a PVC. Preserve diagnostics and invoke the approved recovery path.
- Do not claim completion until actual supported versions and every workload outcome are recorded.

## Acceptance criteria

**Given** a request to mutate the cluster
**When** Story 4.0 is not done or any signed restore proof fails validation
**Then** no kubeadm mutation, drain or reboot occurs

**Given** the v1.34.9 single-node cluster and a signed-open mutation gate
**When** it is upgraded
**Then** each minor is traversed sequentially to a supported minor at the current patch
**And** each hop starts only after terminal quiesce/cordon/drain plus isolated-etcd-restore, node-recovery-bundle, add-on/API compatibility and dynamic-storage gates pass
**And** the actual component versions and evidence are recorded

**Given** Keycloak, OpenBao, Memories and Forgejo existed before the outage
**When** the node returns
**Then** each is verified healthy or restored through its approved recovery procedure
**And** each outcome is included in the signed upgrade result

## Preparation record — 2026-10-01

Local-only preparation is retained in attempt `20261001t060500z-preparation`; see the [sanitized attempt summary](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t060500z-preparation/summary.md) and [maintenance handoff](../../../../../eng/kubernetes-upgrade/README.md). The diagnostic recorder creates owner-only, checksummed preparation records outside Git and cannot open a mutation gate. During that phase, the recovery rehearsal was inventoried without modification; no cluster, SSH, provider, package, service or storage operation was performed, and no Administrator signature was created.

At that preparation stage, Story 4.0 was `in-progress`. Its rehearsal had no signed final backup gate or final validation, and its three proof signatures/freshness did not establish an open gate. The actual live source version, maintenance approval and accountable owners, fresh isolated-etcd restore, encrypted node recovery bundle, current target patch/package/image identities, API/add-on compatibility, functional storage probes and fresh workload health were outstanding. Upgrade quiesce, cordon, drain, all upgrade hops and post-upgrade checks were `not-run`.

The mutation gate also requires the passing, signed final Story 4.0 validation with exact backup-gate/manifest/policy/recovery-ID bindings, resolving deferred review finding B3 for this story. Preparation checks cannot replace that signed operational validation.

## Immediate maintenance request — 2026-10-01

The Administrator requested the window start `now`, observed at approximately `2026-10-01T06:15:14Z` (08:15 Europe/Paris). Started the prerequisite final Story 4.0 run `20261001t061620z`: copied and verified the staged tools, passed the live destination precheck, and prepared/uploaded the unsigned recovery policy. At this initial snapshot, the required policy signature was pending and no capture, isolated restore or upgrade had started. End time, incident/recovery owners and workload acknowledgements remained unrecorded.

A fresh read-only baseline using a separately downloaded, upstream-checksummed v1.34.12 client confirms the API/kubelet v1.34.9, `node1` Ready and schedulable, all 16 running protected pods Ready, five completed job pods and 17 protected PVCs Bound. Native health, smoke tests, kubeadm preflight, external-etcd restore, node recovery, compatibility and functional storage gates remain outstanding. See the [maintenance-request evidence](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t061620z-maintenance-request/summary.md). The mutation gate remains closed and the story remains `in-progress`.

## Fresh backup prerequisite result — 2026-10-01

The Administrator explicitly delegated signing after the initial maintenance-request snapshot. Final Story 4.0 run `20261001t061620z` now has signed passing policy, cleanup, manifest, Keycloak/OpenBao/Memories proofs, backup gate and final validation. The validator independently read all 553 manifest object versions: 648 automated checks and eight manual checks passed, with zero failed/skipped checks. All eight required signed records and signatures were uploaded and cryptographically verified on readback, and final validation binds the exact gate/manifest/policy digests and recovery ID. Story 4.0 is now `done`; see its [sanitized final evidence](../../../../implementation-artifacts/evidence/epic-4/4-0/20261001t061620z/summary.md). The backup gate expires at `2026-10-02T06:16:52Z` and must be revalidated immediately before a hop.

After the backup run, all 16 running protected pods are Ready, five job pods are Succeeded and all 17 protected PVCs are Bound. Memories intake resumed after successful restore/isolation/drain checks. The API and kubelet remain v1.34.9, and `node1` remains Ready and schedulable.

At that backup-only stage, the remaining required inputs were the node1 SSH target/login and trusted access, approved external-etcd/node recovery procedure and accountable recovery owner, window end/incident channel, named present incident commander and rollback owner, and workload-owner outage acknowledgements. External-etcd snapshot/isolated restore, encrypted node recovery, kubeadm planning, compatibility and storage probes had not yet run. The subsequent preparation results below supersede those missing-access and unperformed-preparation observations. No upgrade operation has run; Story 4.1 remains `in-progress`.

Operational attempt `20261001t075120z-backup-verified` now retains signed `gate-validation.json` bound to this attempt. It directly verifies local/uploaded signatures, immutable encrypted record readback, exact final-validation input hashes, recovery ID, policy/manifest/gate digests and proof/gate/validation freshness. All 12 backup-prerequisite checks passed; the record and signature were uploaded and verified on readback. See the [signed backup-prerequisite summary](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t075120z-backup-verified/summary.md). This completes the backup-validation task only: pending maintenance metadata and all other hop prerequisites keep mutation unauthorized.

## Verified recovery and storage preparation — 2026-10-01

Under the Administrator's delegated request, existing root SSH access to node1 was discovered and tested with its trusted host key without changing node authentication. Preparation remains bound to operational attempt `20261001t075120z-backup-verified`. Its new records have 12 Administrator signatures and 43 immutable evidence object versions, all cryptographically verified on independent validator readback. Two additional AGE-encrypted recovery archives passed independent immutable readback and decryption. See the [sanitized recovery/preflight evidence](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t095344z-recovery-preparation/summary.md) and its exact [hash/version ledger](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t095344z-recovery-preparation/evidence-hashes.json).

The isolated node file-recovery rehearsal passed content, numeric owner/group and mode checks for all 128 entries, eight certificate/key pairs and SSH access using the independently recovered key. It tests file/key recovery, not complete production node reconstruction. The external-etcd 3.6.5 snapshot passed integrity checking and restored onto a distinct healthy member with no network path to the source. Source and target matched revision `25283476`, 2,495 keys, MVCC hash `3992780285` and all three non-secret canaries. Both isolated targets and the temporary node capture/binary directories were removed. Source-node entries remained unchanged. Production recovery still requires its accountable procedure, fencing and a suitable revision bump/watch-cache invalidation decision.

Installed kubeadm v1.34.9 and the independently checksummed standalone v1.35.9 binary both passed the target plan. A first standalone execution under noexec `/run` failed with exit 126; its evidence is retained alongside the successful executable-location retry. Installed binaries/packages were not replaced and preflight errors were not skipped. Exact target binary sources/checksums and seven official image identities are retained. The NodeLocal DNS warning is explained by the existing topology, with successful actual service-name resolution.

Both `openebs-hostpath` and `openebs-hostpath-retain` passed scheduler-managed provision/write/independent-read/delete probes and direct provider-directory absence checks. The Retain probe verified retention before changing only its UID-bound disposable Released PV to Delete for normal cleanup. Both source StorageClasses and all 17 protected PVC identities/bindings remained unchanged. The namespace, claims, PVs and provider directories are absent; fresh probes remain mandatory immediately before and after an actual hop.

API presence/version checks passed for all 87 Helm references, all 20 admission configurations accepting v1, and all 137 CRDs' stored/storage version definitions. The signed compatibility record is nevertheless `incomplete`: full field/schema/non-Helm desired-resource and target-runtime clearance is not established. Exact KubeSphere 4.2.1 compatibility with 1.35 remains unproven, and other component/resource checks remain pending. Retrieved older-version support tables are not applied to the installed version.

Closeout at `2026-10-01T09:50:05Z` confirmed API/kubelet v1.34.9, node1 Ready and schedulable, all 16 running protected pods Ready, five completed job pods, all 17 protected PVCs Bound with unchanged identities/bindings, and healthy external etcd. Partial native health passed for CNPG, all three unsealed OpenBao voters, Forgejo health/version/UI and Keycloak OIDC discovery. Complete workload smoke coverage remains pending. Temporary plaintext recovery files, copied access keys and the temporary signing agent were removed; encrypted recovery material remains retained off-node.

The gate remains closed: full API/add-on compatibility, complete workload smoke expectations, accountable incident/recovery owners, window end/incident channel and all workload-owner acknowledgements are still unrecorded. No signed-open hop gate, upgrade quiesce, cordon, drain, installed package/binary mutation, reboot, kubeadm apply or post-upgrade result exists. Story 4.1 remains `in-progress` and every prerequisite must be revalidated for freshness before any actual hop.

## Approved metadata and compatibility continuation — 2026-10-01

The Administrator confirmed present incident/recovery/outage ownership for Keycloak, OpenBao, Memories, Forgejo and its runner, acknowledging the outage, and approved immediate start with this conversation as incident channel and end `2026-10-01T14:55:00+02:00` (`12:55:00Z`). Append-only attempt metadata now records operator, approver, source, candidate minor hop and evidence hashes. The [continuation evidence](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t114842z-maintenance-continuation/summary.md) preserves the exact quoted authorizations. This supersedes the earlier missing-owner/window observations for those five services; it does not approve the additional discovered workload outage scope or the concrete [maintenance/recovery proposal](../../../../../eng/kubernetes-upgrade/MAINTENANCE.md).

At `2026-10-01T11:44:19Z`, all eight local Story 4.0 signatures and exact final-validation input/recovery/gate/manifest/policy bindings passed again. Final validation was 14,707 seconds old against the conservative minimum signed proof-age bound of 86,400 seconds; the earlier proof/gate expiry remains `2026-10-02T06:16:52Z`. No separate final-validation TTL is defined by the policy. No new remote readback or signature was produced in this continuation. All 12 earlier signed preparation records remain byte-for-byte unchanged.

The extended structural scan checked 2,340 live documents, 378 last-applied documents and 283 non-sensitive Helm manifest documents. Its 28 findings also occur against source schemas, but target semantic handling, 19 Go regex constraints, sensitive/configuration documents, hooks, other served-version clients, complete external desired sources and full installed operator/admission runtime clearance remain incomplete. The exact KubeSphere 4.2.1 primary upgrade guide limits Kubernetes support to 1.23.x–1.34.x.

A fully isolated, disposable fixture actually served API/kubelet v1.35.9 and ran all five current KubeSphere component image contents. Fresh admin login, API/UI/listing, service DNS, synthetic native target admission/controller/workload tests and cleanup passed. Licensed KubeSphere writes returned `403` with an empty-license denial, so this narrower rehearsal does not establish full compatibility or override the documented support range. No production license, credential or data entered the fixture. Its container, network, volumes, custom node images and fresh credential files are absent; logs remain encrypted outside Git.

Fresh native checks passed Keycloak machine-client OIDC signature/issuer/expiry, CNPG streaming replication, Memories HTTP/persistence/telemetry-database checks and three matching unsealed OpenBao statuses. Memories still has the signed zero-tenant baseline and lacks an approved representative authenticated search expectation. Forgejo's native database consistency check reports **five orphaned objects despite exit 0**; an append-only correction records incomplete consistency without fixing data. Authenticated custodian/canary, complete login/search/repository/runner expectations and job census remain pending.

Production closeout at `2026-10-01T11:44:20Z` confirms API/kubelet v1.34.9, node1 Ready/schedulable, all 16 running protected pods Ready, five completed job pods and all 17 protected PVC identities/bindings unchanged and Bound. Full compatibility, complete workload smoke coverage and approval of the additional outage scope/accountable stop/recovery procedure remain unresolved; fresh per-hop evidence and a signed-open gate are still required. The tested bundle recovery scope is file/key restoration; full OS reconstruction/replacement capacity is a conditional disaster-recovery limitation, not an added Story 4.1 gate. No production outage or upgrade step occurred, and Story 4.1 remains `in-progress`.

## Maintenance end-time amendment — 2026-10-01

The Administrator corrected the maintenance end with “end time is tomorrow 2pm.” The effective end is **2026-10-02 14:00 Europe/Paris** (`2026-10-02T12:00:00Z`). The immediate start, this conversation as incident channel and acknowledged roles remain recorded; the prior end-time record is preserved and superseded by the [amendment metadata](../../../../implementation-artifacts/evidence/epic-4/4-1/20261001t114842z-maintenance-continuation/maintenance-metadata.json). The existing backup gate expires at **2026-10-02 08:16:52 Europe/Paris** (`06:16:52Z`), before the extended window ends. A hop at or after expiry requires fresh signed backup/restore validation, and all other technical gates remain required. No production mutation is authorized by this time amendment; the story remains `in-progress`.

## Approved course correction — 2026-10-01

Administrator approved the [complete Rancher proposal](../../../sprint-change-proposal-2026-10-01/sprint-change-proposal-2026-10-01.md) with “I approve.” The [migration spec](../../../spec-kubesphere-to-rancher/spec-kubesphere-to-rancher.md) supersedes retaining/licensing KubeSphere as the upgrade path: 4.26 qualifies retirement, 4.27 retires it, this story performs the supported native hop, then 4.28 qualifies private Rancher. Historical observations and signed preparation records above remain unchanged.

**Given** Story 4.27's signed retirement and workload-preservation result
**When** the upgrade mutation gate is evaluated
**Then** KubeSphere's runtime, owned blocking admission dependencies and public route are absent, and any retained/replaced dependency has a named qualified owner
**And** a fresh post-retirement external-etcd recovery point and matching node/configuration inventory are independently verified
**And** the complete remaining API/add-on/admission compatibility assessment, source workload consistency findings, authenticated smoke expectations and exact revised maintenance procedure are cleared for the selected supported target patch
**And** removing KubeSphere alone never opens the hop gate or extends evidence validity.

- [x] Require accepted 4.27 signed retirement/preservation and private native-access proof.
- [x] Obtain fresh post-retirement etcd and matching node/configuration recovery evidence; revalidate 4.0 proofs and independent remote readability.
- [x] Complete remaining API/operator/admission checks, Forgejo consistency disposition and authenticated workload expectations.
- [x] Revise the exact maintenance procedure from the remaining controller/admission/outage census; preserve its old digest and bind exact revised procedure/outage approval and signed hop gate.

Status stays `in-progress`; planning approval neither opens the gate nor extends the 2026-10-02T06:16:52Z backup expiry. The disclosed full-OS reconstruction limitation is not added as a new immediate prerequisite.

## Maintenance end-time amendment — 2026-10-02

The Administrator further amended the end with “set the end monday 2pm.” The **effective end for that amendment was Monday, 2026-10-05 14:00 Europe/Paris** (`2026-10-05T12:00:00Z`), recorded in the [amendment](../../../../implementation-artifacts/evidence/epic-4/4-1/20261002t111602z-maintenance-window-end-amendment.json). Earlier end-time records remain historical. That amendment left the start, incident channel and acknowledged roles unchanged. The signed backup gate expired at `2026-10-02T06:16:52Z`; fresh signed backup/restore validation and all other technical prerequisites are required before any hop. This amendment does not authorize production mutation; the hop gate remains closed.

## Target decision — 2026-10-03

The Administrator selected Kubernetes **1.36.5**, reached by way of 1.35 (currently 1.35.9), as the target. It is the newest minor that the qualified Rancher 2.15.2 supports for imported clusters. Kubernetes 1.37 follows once Rancher supports it. The hashed `MAINTENANCE.md` proposal is not modified; a successor procedure for the two hops is derived after retirement. Every existing gate stays in force: fresh Story 4.0 proofs, accepted Story 4.27 retirement and approval of the exact procedure.

## Maintenance window amendment — 2026-10-07

The Administrator instructed: “maintenance window starts now and finish at the end of the month”. The **current window starts immediately**, recorded at `2026-10-07T16:44:45+02:00` (`2026-10-07T14:44:45Z`), and runs **through October 31, 2026 in Europe/Paris**. Its exclusive end is `2026-11-01T00:00:00+01:00` (`2026-10-31T23:00:00Z`); the UTC offset changes before month-end. The [new window amendment](../../../../implementation-artifacts/evidence/epic-4/4-1/20261007t144445z-maintenance-window-amendment.json) supersedes both the earlier start and end, while preserving historical authorization records and the existing incident channel and role acknowledgements.

This instruction updates the maintenance dates. Fresh signed backup/restore validation and every other technical prerequisite remain required before a hop; the backup gate expired at `2026-10-02T06:16:52Z` and the hop gate remains closed. The amendment is local unsigned evidence and does not approve the historical SHA-bound maintenance/recovery proposal.

## Current prerequisite checkpoint — 2026-10-22

The [unsigned checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-1/20261022t175352z-prerequisite-check/summary.md) authenticates all eight retained signatures and exact bindings for recovery `20261014t112353z`, whose signed-policy deadline was **2026-10-15T11:40:42Z**. It supplies historical integrity, not current freshness; Story 4.27 also remains `in-progress`. All 43 existing preparation/recovery tests passed. Official publication still selects v1.35.9 then v1.36.5; target runtime compatibility remains unvalidated. Both new preparation hop gates are closed/unsigned, no production operation occurred, and no operational checkbox or status changed. Resume requires fresh accepted 4.0 recovery/readback, accepted 4.27 retirement and every remaining per-hop prerequisite; the month-end window extends none of these proofs.

## Local preparation continuation — 2026-10-23

The [unsigned local preparation receipt](../../../../implementation-artifacts/evidence/epic-4/4-1/20261023t065418z-local-preparation/summary.md) records attempt `20261023t065418z-local-preparation`. The existing recorder now emits concrete collection requirements for the minimum API/add-on matrix, complete live/desired/schema/runtime coverage, protected resource/native/authenticated-smoke expectations, storage/provider cleanup and terminal quiesce/cordon/drain with accountable stop/recovery evidence. Each hop still needs its own fresh evidence and accepted exact target; all new result fields remain null or `not-run`. Unknown additional controllers, admissions, workloads and StorageClasses require a fresh census.

All **44** local preparation/recovery tests passed. Local verification authenticated the same eight original Administrator signatures and exact final-validation bindings again and confirmed every original unchanged. Recovery `20261014t112353z` still expired at **2026-10-15T11:40:42Z**; all current freshness checks fail. Both hop gates are closed/unsigned. This sequential local-only continuation made no remote request, collected no fresh operational proof, performed no signing and changed no installed component or workload. Historical `MAINTENANCE.md` is unchanged.

Fresh accepted 4.0 recovery/readback, accepted 4.27 retirement/private native access, post-retirement etcd/node recovery, full compatibility and authenticated workload clearance, exact successor procedure/outage/stop/recovery approval, live preflight/target identities and before/after storage proofs remain required. No operational checkbox advances; Story 4.1 remains `in-progress`, and actual sequential hops and signed workload/upgrade outcomes remain incomplete.

## Recovery/preflight preparation continuation — 2026-10-23

The [unsigned local receipt](../../../../implementation-artifacts/evidence/epic-4/4-1/20261023t085443z-recovery-preflight-preparation/summary.md) records private attempt `20261023t085443z-recovery-preflight-preparation`. The recorder now fills the previously empty preflight, external-etcd recovery-point/isolated-restore and node-recovery collection requirements. It names fresh per-hop component/target/skew checks, encrypted independent immutable readback, matching recovery/configuration bindings, isolated comparisons and signed cleanup. Hop records name all checks required before uncordoning; final workload outcomes now include Forgejo runner and leave additional discovered workload outcomes pending.

All **44** local preparation/recovery tests passed. All 16 private preparation records have valid checksums and owner-only permissions; both hop gates remain closed/unsigned, every operational result remains `not-run`, and uncordon authorization is false. Local backup metadata inventory establishes no cryptographic acceptance or fresh readback. The retained recovery's previously established expiry, `2026-10-15T11:40:42Z`, remains unchanged; signature authentication and operational validation were not repeated.

This sequential local-only continuation made no remote request, collected no live proof, performed no signing or cluster/package/workload operation, and preserved historical maintenance and signed evidence. All remaining prerequisites and actual upgrades stay incomplete. No operational checkbox or story/sprint status advances; Story 4.1 remains `in-progress`.

## Per-hop transition preparation continuation — 2026-10-31

The [unsigned local receipt](../../../../implementation-artifacts/evidence/epic-4/4-1/20261031t222850z-per-hop-transition-preparation/summary.md) records private attempt `20261031t222850z-per-hop-transition-preparation`. The recorder now reserves distinct quiesce/workflow, cordon and terminal drain entries for each hop, bound to that hop's gate, exact approved successor procedure and accountable recovery decision. Each hop outcome reserves its own transition-record/entry acceptance hashes. Storage proofs now separate before-hop and after-hop-before-uncordon evidence for each minor; a first-hop transition or probe cannot establish a later hop's readiness.

All **46** local preparation/recovery tests passed. All 16 private records have matching checksums and owner-only permissions. Both gates remain closed/unsigned, operational transitions remain `not-started`, storage results remain `not-run`, new acceptance hashes/timestamps remain null, hop command lists are empty and uncordon authorization is false. All eight retained signed recovery records and signatures remain byte-for-byte unchanged, as does historical `MAINTENANCE.md`.

This sequential local-only continuation made no remote request and performed no signing or cluster/package/workload operation. It establishes neither fresh operational proofs nor cryptographic acceptance/readback. The retained recovery's previously established expiry remains `2026-10-15T11:40:42Z`, and Story 4.27 remains `in-progress`. Every remaining prerequisite, actual sequential upgrade and signed workload/final outcome stays incomplete. No operational checkbox or story/sprint status advances; Story 4.1 remains `in-progress`.

## Maintenance window amendment — 2026-11-29

The Administrator instructed: “1 approve maintenance window from now to 12/31/2026;”. The **current window starts immediately**, recorded at `2026-11-29T17:02:15+01:00` (`2026-11-29T16:02:15Z`), and runs **through December 31, 2026 in Europe/Paris**. Its exclusive end is `2027-01-01T00:00:00+01:00` (`2026-12-31T23:00:00Z`). The [new window amendment](../../../../implementation-artifacts/evidence/epic-4/4-1/20261129t160215z-maintenance-window-amendment.json) supersedes both the earlier start and end from `20261007t144445z-maintenance-window-amendment.json`, while preserving all historical authorization records and existing role acknowledgements.

This instruction updates the maintenance dates only. Fresh signed Story 4.0 backup/restore validation, accepted Story 4.27 KubeSphere retirement, and every other technical and per-hop prerequisite remain required before any mutation; the latest retained Story 4.0 backup gate expired at `2026-10-15T11:40:42Z` and all hop gates remain closed. The amendment is local unsigned evidence and does not approve the historical SHA-bound maintenance/recovery proposal (`MAINTENANCE.md`) or authorize production mutation. Story 4.1 remains `in-progress`.

## Post-retirement preparation and compatibility checkpoint — 2026-11-30

The [unsigned post-retirement checkpoint](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t164500z-post-retirement-preparation/summary.md) and its structured [verification receipt](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t164500z-post-retirement-preparation/verification.json) record read-only cryptographic verification, live post-retirement census, upstream target refresh, and the successor procedure draft immediately following Story 4.27 completion (`6e2cc785`). No cluster mutation, drain, binary/package change, disposable storage probe, or Administrator signing occurred.

- **Story 4.27 acceptance & post-retirement recovery verified (`verify_prerequisites.py`):** All 8/8 `hexalith-retirement` SSH signatures verified against the pinned trust root (`s427-accept-20261130t1623z/result.json`, `retirement-acceptance.json`, `native-access.json`, `post-retirement-health.json`, `external-console-denial.json`, `external-etcd-recovery-point.json`, `external-etcd-isolated-restore.json`, `node-recovery-bundle.json`). Post-retirement external etcd (`rev=53566208`, `2,238` keys, S3 COMPLIANCE `1796055660731686`), fenced isolated restore (`sourceAndTargetVisibleStateEqual=true`, `nativeHashkvEqual=true`), 128-file node recovery bundle (`1796055686271932`, 9/9 PKI pairs), and independent private native access are valid with **earliest overall postflight expiry `2026-12-01T16:00:00Z`** (acceptance/health/console-denial; etcd/node recovery artifacts expire at `2026-12-01T16:21:00Z`).
- **Story 4.0 backup gate (`20261129t163256z`) EXPIRED:** All 8/8 `hexalith-recovery` SSH signatures and exact `validation/validation.json` input/gate/manifest/policy/recoveryId bindings verified, but both `backup-gate.json` (`expiresAt: 2026-11-30T16:33:07Z`) and `policy.maintenanceWindow.exclusiveEnd` (`2026-11-30T16:00:00Z`) have passed. A fresh signed Story 4.0 backup/isolated-restore/validation run with independent validator readback is required before Hop 1.
- **Read-only post-retirement census (`kubectl v1.34.12`, zero Secret queries):** `node1` Ready/schedulable on `v1.34.9`, Ubuntu 24.04.3 LTS (`7.0.0-34-generic`), `containerd://2.3.3`, `kubeadm.k8s.io/v1beta4`, `cgroupDriver: systemd`, `kube-proxy` `mode: ipvs`; 0 KubeSphere runtime pods, 0 KubeSphere webhooks, 5 remaining admission webhook configurations + 1 CRD conversion webhook (`subscriptions.dapr.io`, none blocking kubeadm), 2 non-local APIServices (`Available=True`), 137 `v1` CRDs (0 multi-stored/unserved), 7 Helm releases (GA `v1` K8s APIs), 0 `gitRepo` volumes, 0 Services with `.spec.externalIPs`, and 30 Bound PVCs. Discovered `ext-secrets-1-isolated` (5 Deployments, 3 StatefulSets, 3 Bound PVCs) on the same `node1` outage boundary alongside Zot registries, Stalwart, and the Traefik relay.
- **Fresh upstream targets (`2026-11-30T16:37:32Z`) and per-hop compatibility:** Current upstream patches are **`v1.35.11`** (Hop 1) and **`v1.36.7`** (Hop 2); Rancher 2.15 supports imported Kubernetes 1.34–1.36. **Hop 1 (`1.34.9 → 1.35.11`)** has zero infrastructure version blockers (with a non-blocking `kube-proxy` IPVS deprecation warning). **Hop 2 (`1.35.11 → 1.36.7`)** is **blocked** until post-Hop-1 upgrades of **Calico (`v3.31.3 → v3.32+/v3.33+`, as v3.31 supports 1.32–1.35 only)** and **Velero (`v1.18.1 → v1.19+`)**, plus OpenEBS LocalPV 1.36 verification.
- **Successor procedure draft:** Authored [MAINTENANCE-V2.md](../../../../../eng/kubernetes-upgrade/MAINTENANCE-V2.md) (`SHA-256: da7b0074131c6caea2759e0e4e974f5dbe1414b4b92ec0d773e3ee8e1460f1e7`, `procedure_approved: false`, `mutation_authorized: false`) covering the complete post-retirement outage scope while keeping historical `MAINTENANCE.md` byte-for-byte unchanged (`834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5`).

All **57** top-level upgrade preparation/prerequisite tests pass (plus 25 metadata tests and 49 native node-recovery tests; 131 total). Both hop gates remain closed/unsigned pending fresh Story 4.0 proofs, live Hop 1 `kubeadm upgrade plan` + host cgroup v2 check, pre-hop disposable storage probes, Forgejo 5-orphaned-objects disposition + authenticated smoke expectations, Administrator approval of `MAINTENANCE-V2.md` SHA-256 and extended outage scope, and Administrator-signed `hop-gate-1.34-to-1.35.json`. Story 4.1 remains `in-progress`.

## Signed Hop 1 closeout — 2026-11-30

Attempt `20261130t1740z-hop1` moved `node1` from Kubernetes `v1.34.9` to `v1.35.11`. The signed closeout at `19:12:17Z` records the node Ready and schedulable, all 30 workload PVC bindings preserved, and the approved post-upgrade checks passing. The Administrator signed the exact V2 procedure, full-outage approval in the hop gate, targeted Typha/CoreDNS recovery authorization, and the hop and workload outcomes. The run satisfied the first-hop storage, quiesce, cordon, drain and recovery checks. See the [sanitized closeout and evidence digests](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t1740z-hop1/summary.md).

The first-hop gate used Story 4.0 recovery run `20261130t174204z` with 112 passing checks and independent readback of 15 immutable objects. Story 4.27's accepted post-retirement recovery and the signed runbook verified against the pinned Administrator key. The first-hop gate's evidence deadline was `2026-12-01T16:00:00Z`. Its approval and results apply to the `1.34 → 1.35` hop.

Story 4.1 remains `in-progress` for the Administrator-selected `1.36.x` target. Hop 2 and the signed overall `upgrade-result.json` are outstanding. Before Hop 2, qualify Calico and Velero for 1.36, verify or upgrade OpenEBS LocalPV, collect fresh post-Hop-1 recovery, preflight, compatibility, storage and workload proofs, and obtain a new signed hop gate. Incorporate the reviewed first-hop DNS/CNI and Dapr startup dependencies into the exact procedure for Hop 2. See the [maintenance handoff](../../../../../eng/kubernetes-upgrade/README.md#hop-2-preparation).

## Local Hop 2 preparation

The [unsigned V3 procedure draft](../../../../../eng/kubernetes-upgrade/MAINTENANCE-V3.md) binds the accepted retirement and signed first-hop closeout to the proposed `1.35 → 1.36` procedure. It carries forward the cordoned Typha/CoreDNS recovery ordering, Dapr Sentry/Placement startup dependency, and isolated workload identity-provider dependency. Local verification authenticated both signed first-hop outcome records and the original Story 4.27 acceptance at its signed time. The Hop 2 readiness receipt still requires fresh recovery, compatibility, storage and workload evidence and Administrator approval. Hop 2 remains closed and story status stays `in-progress`.

## Hop 2 qualification checkpoint

The [2026-11-30 qualification packet](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/summary.md) matches the live `v1.35.11` node and cluster identity to signed evidence and selects `v1.36.7` with verified artifacts. Isolated tests passed on both exact patches for Calico `v3.32.4`, Velero `v1.19.0` with AWS plugin `v1.15.0`, and installed OpenEBS LocalPV `4.4.0`. The historical Velero backup disposition, effective manifests, the direct host preflight, and fresh proofs require follow-up. The add-on decisions and V3 hop approval are pending.

The [isolated qualification follow-up](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t2020z-hop2-rehearsal/summary.md) records the Velero CRD apply rehearsal and recovery on `v1.36.7` with Velero `v1.19.0` from a `v1.35.11` / Velero `v1.18.1` Kopia backup in the dedicated Scaleway bucket.

The [Calico topology rehearsal](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t2040z-calico-topology/summary.md) passed IPIP/BGP and IPVS checks on both exact patches. The `v1.35.11` rollout used the Typha hold and all 70 sampled Service requests succeeded. Its offline render records the CRD and default changes that the approved production manifests must cover.

The [production signing packet](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t2050z-production-signing-preparation/summary.md) and [approval drafts](../../../../implementation-artifacts/evidence/epic-4/4-1/20261130t2106z-addon-approval/summary.md) record the Velero candidate render, the retained Kopia history and the proposed December 2 add-on windows. The separate Calico and Velero decisions still need the exact manifests, rechecked baselines, tested recovery decisions and Administrator signatures. A passing Calico postflight is required before Velero starts.

A local recheck authenticated the retained Story 4.0 evidence and exact V2 approval at the first-hop gate time, then authenticated the signed first-hop closeout and historical Story 4.27 acceptance at the current time. All six checksum ledgers from first-hop closeout through the add-on approval drafts passed. The verifier now restricts SSH verification to the pinned Administrator key. Hop 2 remains closed pending add-on postflight, fresh recovery, live preflight, compatibility, storage and workload proofs, and signed V3 and Hop 2 approval.

The [Hop 2 recorder](../../../../../eng/kubernetes-upgrade/README.md#hop-2-preparation) now creates a private attempt for the remaining hop. It authenticates both historical Hop 1 records, binds their digests and the draft V3 procedure, and records `v1.36.7` as the qualification candidate. The new gate is closed and the exact execution patch remains pending.

The Administrator signed conditional approval for the [Calico production candidate](../../../../implementation-artifacts/evidence/epic-4/4-1/20261201t0515z-calico-production-approval/summary.md). The [matching-kernel replay](../../../../implementation-artifacts/evidence/epic-4/4-1/20261201t170922z-calico-production-kernel-replay/summary.md) passed for the exact digest-pinned, externally managed CRD layout and a bounded registry-pull recovery. Production clearance requires the Administrator's recovery decision against that evidence, verified `node1` host access, fresh recovery, scheduling clearance, current preflight and signed execution release. Velero follows a passing Calico postflight and its own signed approval.

## Hop 2 execution and post-upgrade verification — 2026-12-02

Under Administrator-signed execution releases for Calico (`v3.31.3 → v3.32.4`, Tigera Operator `v1.42.8`) and Velero (`v1.18.1 → v1.19.0`, AWS plugin `v1.15.0`, chart `velero-12.2.5`), OpenEBS LocalPV (`4.4.0 → 4.6.0`, bound via `openebsV460SumsSha256` inside the signed Hop 2 gate), and the signed-open Hop 2 gate (`hop-gate-1.35-to-1.36.json.sig`) and `MAINTENANCE-V3.md.sig`, the add-ons were upgraded on `v1.35.11`, followed by fresh post-add-on external etcd (`rev=54391517`, S3 COMPLIANCE `1796219925435427`) and node recovery (`1796219927336282`), and sequential Hop 2 execution (`v1.35.11 → v1.36.7`) in attempt `20261202t1310z-hop2`.

`node1` is Ready and schedulable on Kubernetes **v1.36.7** (`kubeadm`, `kubelet`, `kubectl`, `kube-proxy`, API server, controller manager, scheduler all `v1.36.7`; CoreDNS `v1.14.2`; containerd `2.3.3`; external etcd `3.6.5`), with all 30 workload PVCs Bound and unchanged (`b7cfe9b7f663fa10d03e51f09313feb1e3015f6bdcaa3079d64eb1f103fe260b`). Non-destructive post-upgrade verification (`20261202t1310z-hop2-closeout`) passed API/PSA postflight (139 `v1` CRDs, 5 admission webhooks, 2 aggregated APIs, `openbao` and `ext-secrets-1-isolated` `restricted` PSA server dry-run + negative control), Keycloak + zero-lag CNPG replication + OIDC/admin/master-denial, OpenBao 3-voter unsealed quorum (`raftCommittedIndex=6768`) + ephemeral canary (0 retained values), Memories Redis/FalkorDB persistence digests matching Hop 1 + authenticated API/MCP/zero-tenant search, Forgejo UI/API/baseline consistency + runner Ready, registry `401` gates, and full workload/CronJob/zero-replica census. See the [sanitized Hop 2 summary](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md).

`verify_prerequisites.py --hop2-closeout` now cryptographically verifies `minor-hop-1.35-to-1.36.json`, `post-upgrade-health.json`, `upgrade-result.json`, and the sanitized `summary.md` against the pinned Administrator key (`66` top-level / `140` total unit tests passing). All prerequisite, procedure, structural, lineage, version, PVC, and workload checks pass; only the four Administrator SSH signatures on `20261202t1310z-hop2-closeout/{minor-hop-1.35-to-1.36.json,post-upgrade-health.json,upgrade-result.json}` and the sanitized `summary.md` remain outstanding. Story 4.1 therefore remains `in-progress`.

## Signed Hop 2 closeout and completion — 2026-12-02

The Administrator signed all four final closeout artifacts under namespace `hexalith-upgrade` with the pinned key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`):

- `20261202t1310z-hop2-closeout/minor-hop-1.35-to-1.36.json.sig`: `e9ef050b4e35337479ebce206dd2e238c817216d61b5b4134d26702ba6d49ee7`
- `20261202t1310z-hop2-closeout/post-upgrade-health.json.sig`: `2f1ba11e4b5ed8740e6ad899ce01e32d94f5c3849e232051a593d578cd15539b`
- `20261202t1310z-hop2-closeout/upgrade-result.json.sig`: `717c8d5346fd9933c96af672dd1d58656ef7539e8db80b6364cab82c84f27992`
- [summary.md.sig](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md.sig): `9f595e0ddda106c7ec4f04782f0baf05d80e454439dbb8a9874f3e981b73b7ed` (covering [summary.md](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md), SHA-256 `e7f690fbb6cb2131c0f2639c3f943adb18f8b59c2fcb750e1f84843cb0d54229`; checksummed in [SHA256SUMS](../../../../implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/SHA256SUMS))

`verify_prerequisites.py --hop2-closeout ... --summary ...` returned `storyCompletionEligible: true`, `hop2CloseoutVerification.passed: true`, `summaryVerified: true`, `hop2ProcedureVerification.successorApproved: true`, `prerequisiteBlockingReasons: []`, and `blockingReasons: []`. Story 4.1 is `done`.

## Review Triage Log

| # | Reviewer | Location | Verdict | Route | Evidence |
| --- | --- | --- | --- | --- | --- |
| 1 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:580-592` | `high` | `patch` | Confirmed: `target_minor == "1.35"` sets `openebs_status = "blocked"` without appending to `blockers`, leaving `compatible == True` when `openebsLocalpv` is missing or `< 4.4.0`. |
| 2 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:147` | `high` | `patch` | Confirmed: `verify_story_40` reads `bundle_dir / "signatures/allowed_signers"` from the untrusted bundle itself rather than an external pinned trust root. |
| 3 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:204-258` | `high` | `patch` | Confirmed: `cleanup/restore-target-cleanup.json` has `verificationResult` which is never verified to equal `"pass"`. |
| 4 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:352-462` | `high` | `patch` | Confirmed: `retirement-acceptance.json` is parsed into `parsed_docs` but its `accepted`, `expiresAt`, `postflightInputs`, and `outcomeSha256` fields are never checked. |
| 5 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:352-360` | `high` | `patch` | Confirmed: `accept-result.json` contains `outcome.acceptanceSha256` and `outcome.postflightInputs` digests that `verify_story_427` never validates against postflight files. |
| 6 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:395,415` | `medium` | `patch` | Confirmed: truthy non-dict values for `actualEtcdRestoration`, `actualFileRestoration`, or nested `restoration` raise `AttributeError` instead of failing closed. |
| 7 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:402-407,422-425` | `high` | `patch` | Confirmed: missing `revision`, `keyCount`, `keyHash`, `configurationSha256`, or `etcd_pt_sha` compare `None == None` as `True`. |
| 8 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:207-223` | `high` | `patch` | Confirmed: empty `recoveryId` passes `isinstance(..., str)`, only 3 of 8 files check `recoveryId`, and missing file + omitted input hash compare `None == None`. |
| 9 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:235-244` | `high` | `patch` | Confirmed: omitting `maintenanceWindow` or `exclusiveEnd` hits the `else` branch setting `policyWindowUnexpired = True`, failing open. |
| 10 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:260-268` | `medium` | `patch` | Confirmed: `bool` passes `isinstance(max_age, int)` and `int(-0.5)` truncates negative sub-second `now - prepared_at` to `0`. |
| 11 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:503-507` | `high` | `patch` | Confirmed: `re.search(r"^procedure_approved:\s*true\s*$", text, re.MULTILINE)` scans the entire Markdown body rather than YAML frontmatter (and unsigned text cannot establish Administrator approval). |
| 12 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:648-657` | `medium` | `patch` | Confirmed: `kubeProxyMode` of `None`, empty, or removed `"userspace"` falls through to `status = "compatible"` with no blocker. |
| 13 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:563,576` | `low` | `patch` | Confirmed: ternary fallback sets `supportedRange` to `"1.36+"` when `calico_v` or `velero_v` is `None`; trivial direct fix. |
| 14 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:81-87` | `medium` | `patch` | Confirmed: unanchored `re.search` in `parse_semver` strips pre-release suffixes like `-rc.1` and surrounding text, letting pre-releases satisfy stable floors. |
| 15 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:536-543` | `medium` | `patch` | Confirmed: JSON boolean `False` compares equal to `0` (`False != 0` is `False`), allowing non-integer booleans to pass KubeSphere retirement checks. |
| 16 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:772-774` | `low` | `patch` | Confirmed: `if args.now` treats `--now ""` as falsy and silently falls back to live wall clock; trivial fix (`args.now is not None`). |
| 17 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:140,301,668` | `low` | `patch` | Confirmed: timezone-naive `now` raises unhandled `TypeError` when compared to aware timestamps; trivial guard. |
| 18 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:477-482` | `high` | `patch` | Confirmed: `earliestExpiry` omits `post-retirement-health.json`, `external-console-denial.json`, and `retirement-acceptance.json`, which expire at `2026-12-01T16:00:00Z` (21 minutes before `16:21:00Z`). |
| 19 | edge-case-hunter | `4-1-*.md:7` | `false` | `reject` | `status: 'in-review'` was set strictly per `step-04-review.md` workflow state tracking during review; Step 4 rejects findings whose fix edits the build spec, and final status is settled in Step 5. |
| 20 | blind-hunter | `4-1-*.md:7` | `false` | `reject` | Same workflow-state transition as #19; rejected during Step 4 and settled in Step 5. |
| 21 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:580-592` | `high` | `patch` | Confirmed (same root cause as #1): Hop 1 OpenEBS failure does not append to `blockers`. |
| 22 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:147,301` | `high` | `patch` | Confirmed (shared root cause with #2): in-bundle `allowed_signers` in `verify_story_40` and no pinned Administrator key fingerprint verification (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) in either `verify_story_40` or `verify_story_427`. |
| 23 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:352-462` | `high` | `patch` | Confirmed (shared root cause with #4/#5): `retirement-acceptance.json` unvalidated; `accept-result.json` `acceptanceSha256`, `postflightInputs`, `executionAttemptId`, `authenticatedPostflight`, `incidentDecisionRequired`, and `sourceClusterUid` across `native-access`/`post-retirement-health`/`external-console-denial` unchecked. |
| 24 | blind-hunter | `verify_prerequisites.py`, `verification.json`, `summary.md`, `README.md`, `MAINTENANCE-V2.md` | `high` | `patch` | Confirmed (shared root cause with #18): `16:21:00Z` omits earlier `16:00:00Z` expiry of three required Story 4.27 postflight proofs; fix code and derived evidence/docs. |
| 25 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:201-275` | `high` | `patch` | Confirmed (shared root cause with #3/#8/#9/#10): missing `cleanup` result, 8-file `recoveryId`, `validation.dryRun is False`, `gate.policySha256`/`evidenceManifestSha256`, fail-closed `maintenanceWindow`, `bool` `max_age`, and sub-second delta checks. |
| 26 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py` | `high` | `patch` | Confirmed (shared root cause with #6/#7): `None == None` passes, non-dict nested JSON crashes, plain `json.loads` allows duplicate keys (unlike `prepare.py`), and multi-read TOCTOU without `OSError` handling. |
| 27 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:490-522` | `high` | `patch` | Confirmed (shared root cause with #11): `verify_procedures` lacks symlink checks, body-matches `procedure_approved: true` without cryptographic signature, substring-matches historical digest, and ignores `bound_story_427_acceptance_sha256` / `bound_retirement_procedure_sha256`. |
| 28 | blind-hunter | `.../20261130t164500z-post-retirement-preparation/summary.md:43-44` | `medium` | `patch` | Confirmed: 5 `..` segments resolve to nonexistent `_bmad-output/eng/kubernetes-upgrade/MAINTENANCE*.md`; 6 `..` segments are required, plus regenerating `SHA256SUMS`. |
| 29 | blind-hunter | `eng/kubernetes-upgrade/MAINTENANCE-V2.md` | `high` | `patch` | Confirmed against `MAINTENANCE.md`: Phase 3 step 2 puts `tigera-operator` alongside direct `calico-system/*` tolerations (which the operator strips) and omits scaling up from `0`; Phase 4 step 3 restores `memories-mcp` before `keycloak` and before workflow/stream reconciliation; Phase 5 weakens Hop 2 Story 4.0 check to `(if needed/expired)`; `restricted` Pod Security `latest` and `daprd:1.18.1` checks are omitted from Phase 0/4. |
| 30 | blind-hunter | `verify_prerequisites.py`, `verification.json` | `medium` | `patch` | Confirmed (shared root cause with #12/#13/#14): committed `verification.json` leaks raw local path `/home/administrator/...`, CLI lacks `--components` and `--output` symlink/safety guard, and version/mode checks fail open. |
| 31 | blind-hunter | `eng/kubernetes-upgrade/test_verify_prerequisites.py` | `medium` | `patch` | Confirmed (shared root cause with #32-#36): negative and edge-case paths across all verifier functions and CLI are untested. |
| 32 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:109-111,246-275` | `medium` | `patch` | Pre-verified gap: restore-proof expiry/result, isolated policy-age expiry, future `validatedAt`, and symlink refusal have no unit tests. |
| 33 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:301-462` | `medium` | `patch` | Pre-verified gap: Story 4.27 tampered/missing signatures, expiry, unaccepted result, failed native-access/health/console-denial, and node-bundle failures have no unit tests. |
| 34 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:490-522` | `medium` | `patch` | Pre-verified gap: `verify_procedures` negative paths (drifted/missing `MAINTENANCE.md`, missing/unbound `MAINTENANCE-V2.md`) have no unit tests. |
| 35 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:525-665` | `high` | `patch` | Pre-verified gap: untested Hop 1 and non-Calico/Velero/OpenEBS component incompatibility paths already masked the live OpenEBS Hop 1 fail-open bug. |
| 36 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:90-99,668-791` | `medium` | `patch` | Pre-verified gap: `read_story_status` error modes, `evaluate_all` blocker aggregation, and `main()` CLI entrypoint are completely untested. |
| 37 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:580-592` | `high` | `patch` | Confirmed (same root cause as #1): OpenEBS Hop 1 omits `blockers.append`. |
| 38 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:201-259` | `high` | `patch` | Confirmed (same root cause as #3/#8): `cleanup` `verificationResult` and multi-file `recoveryId` unchecked. |
| 39 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:147` | `high` | `patch` | Confirmed (same root cause as #2): in-bundle `allowed_signers` in `verify_story_40`. |
| 40 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:352-462` | `high` | `patch` | Confirmed (same root cause as #4/#5/#7): `retirement-acceptance.json`, `outcome.acceptanceSha256`/`postflightInputs`, and `None == None` unchecked. |
| 41 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:395,415` | `medium` | `patch` | Confirmed (same root cause as #6): non-dict nested JSON raises `AttributeError`. |
| 42 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:506` | `high` | `patch` | Confirmed (same root cause as #11): body-wide unsigned `procedure_approved: true` check. |
| 43 | verification-gap (Other) | `4-1-*.md:7` | `false` | `reject` | Same workflow-state transition as #19; rejected during Step 4 and settled in Step 5. |
| 44 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1145-1219` | `high` | `patch` | Confirmed: `result_doc.get("finalClusterVersions")` is never validated against `hop2_doc["versions"]` before being accepted and emitted in `acceptedResult`. |
| 45 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1188-1208` | `high` | `patch` | Confirmed: `--summary` checks only a valid `hexalith-upgrade` signature, allowing cross-artifact substitution of `MAINTENANCE-V3.md` or `upgrade-result.json` as `--summary` without binding closeout JSON SHA-256 digests. |
| 46 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1172-1179` | `high` | `patch` | Confirmed: `workloadOutcomes` checks only the four `HOP_2_REQUIRED_WORKLOAD_OUTCOMES` keys, silently ignoring failed or malformed extra workload entries (`additionalScopeAndCensus`, `registries`, etc.). |
| 47 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1117-1119` | `medium` | `patch` | Confirmed: `coreDNS`, `containerd`, and `externalEtcd` only check `_is_nonempty_str`, accepting whitespace-only or non-semver placeholder strings. |
| 48 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1099-1116` | `medium` | `patch` | Confirmed: `parse_semver` allows URI schemes (`foo://1.36.7`) and whitespace padding on `targetVersion` and Kubernetes component versions. |
| 49 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1469-1480` | `medium` | `patch` | Confirmed: supplying `summary_path` or `summary_signature` while `hop2_closeout` is `None` silently skips verification and omits `hop2CloseoutVerification`. |
| 50 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1469-1546` | `high` | `patch` | Confirmed: `evaluate_all` emits `hop2CloseoutVerification.storyCompletionEligible` without gating on Story 4.0/4.27 sprint status, Hop 1 closeout, Story 4.27 historical acceptance, or Hop 2 procedure approval. |
| 51 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1074-1079` | `medium` | `patch` | Confirmed: closeout records never validate `schemaVersion == 1` or enforce `completedAt >= max(hop2_ts, health_ts)`. |
| 52 | edge-case-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:910-911` | `high` | `patch` | Confirmed: `MAINTENANCE-V3.md` (`4bcfa059...`) was signed via detached `MAINTENANCE-V3.md.sig` matching Hop 1's detached-approval pattern, but `verify_procedures(..., hop2=True)` requires frontmatter `procedure_approved: true`, causing the documented `README.md` closeout command to fail `hop2ProcedureVerification`. |
| 53 | edge-case-hunter | `4-1-*.md:7` | `false` | `reject` | carried `status: 'in-review'` was set strictly per `step-04-review.md` workflow state tracking during review; Step 4 rejects findings whose fix edits the build spec, and final status is settled in Step 5. |
| 54 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:1190,1416-1480,1615-1672` | `medium` | `patch` | Pre-verified gap: `evaluate_all` and CLI `main()` wiring for `--hop2-closeout`, `--summary`, and explicit `--summary-signature` have zero test coverage. |
| 55 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:1120-1133,1154-1171` | `medium` | `patch` | Pre-verified gap: `hop1LineageSha256`, `recordSha256`, `result_doc["hop1"]`, and `result_doc["hop2"]` failure branches in `verify_hop2_closeout` are untested despite test comment `# 5`. |
| 56 | verification-gap | `eng/kubernetes-upgrade/verify_prerequisites.py:1078-1079,1101-1108,1135-1153` | `medium` | `patch` | Pre-verified gap: `post-upgrade-health.json` checks, integer `pvcCount` mismatch, `nodeReady`/`nodeUnschedulable`, version mismatches, and `story`/`verificationResult` failure branches are untested. |
| 57 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:1145-1179,1212-1219` | `high` | `patch` | Confirmed (same root cause as #44): `finalClusterVersions` is unvalidated before acceptance. |
| 58 | verification-gap (Other) | `eng/kubernetes-upgrade/verify_prerequisites.py:1181-1208` | `high` | `patch` | Confirmed (same root cause as #45): `--summary` allows cross-artifact `hexalith-upgrade` signature substitution. |
| 59 | verification-gap (Other) | `4-1-*.md:7` | `false` | `reject` | carried Same workflow-state transition as #19/#20/#43/#53; rejected during Step 4 and settled in Step 5. |
| 60 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1181-1208` | `high` | `patch` | Confirmed (same root cause as #45): `--summary` allows cross-artifact `hexalith-upgrade` signature substitution. |
| 61 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1145-1180,1212-1219` | `high` | `patch` | Confirmed (same root cause as #44): `finalClusterVersions` is unvalidated before acceptance. |
| 62 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1172-1179` | `high` | `patch` | Confirmed (same root cause as #46): extra failing workload entries in `workloadOutcomes` are silently ignored. |
| 63 | blind-hunter | `verify_prerequisites.py:908-915`, `README.md:127-128,141-150`, `summary.md:27` | `high` | `patch` | Confirmed (same root cause as #52): detached `MAINTENANCE-V3.md` approval contradicts `verify_procedures(..., hop2=True)` and `README.md`. |
| 64 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1469-1480,1545-1547` | `high` | `patch` | Confirmed (shared root causes with #49/#50): `storyCompletionEligible` ignores prerequisite failures and `--summary` without `--hop2-closeout` is silently dropped. |
| 65 | blind-hunter | `eng/kubernetes-upgrade/verify_prerequisites.py:1029-1055,1098-1144` | `high` | `patch` | Confirmed (adds symlinked directory bypass and `pvcIdentityDigest` cross-check to #47/#48/#51): `verify_hop2_closeout` never rejects `directory.is_symlink() or not directory.is_dir()` and never validates `pvcIdentityDigest` across `post-upgrade-health.json` and `upgrade-result.json`. |
| 66 | blind-hunter | `.../20261202t1310z-hop2/summary.md:4,7,14,57-62` | `medium` | `patch` | Confirmed: baking `final_result_signed: false` and "**Pending Administrator signature**" into `summary.md` creates a signing deadlock where signing freezes "pending" text into the final signed artifact. |
| 67 | blind-hunter | `4-1-*.md:60,66`, `summary.md:29` | `false` | `reject` | Line 60 was checked in earlier Hop 1 prep; line 66's cordoned provision/write/read/delete probe passed and PV absence was verified, while host-dir non-re-check is already honestly disclosed in `summary.md` and `dynamic-storage-proof.json`; unchecking a build-spec task edits the spec (rejected per Step 4) and SSH host checks are outside local-only scope. |
| 68 | blind-hunter | `4-1-*.md:270`, `.../20261202t1310z-hop2/summary.md:18-27,48-61` | `medium` | `patch` | Confirmed for `summary.md` (spec-edit portion for `4-1-*.md:270` excluded per Step 4): `summary.md` omits the Story 4.0 reuse rationale/`backup-gate.json` digest, `20261202t1310z-hop2/SHA256SUMS`, intermediate Hop 2 record digests, and `.sig` digests, and should explicitly note OpenEBS authorization was bound in `hop-gate-1.35-to-1.36.json`. |
| 69 | blind-hunter | `eng/kubernetes-upgrade/test_verify_prerequisites.py:1273-1313` | `medium` | `patch` | Confirmed (shared root causes with #54/#55/#56): missing unit tests for `verify_hop2_closeout`, `evaluate_all`, CLI flags, and unimplemented Hop 1 lineage assertion promised by comment `# 5`. |

## v6 story contract

As Administrator,
I want the designated cluster on a supported Kubernetes minor before staging exists,
So that the in-place upgrade, which takes every workload down, happens while nothing depends on it and before 1.34 reaches end of life on 2026-10-27.

**Repo:** Administrator operations · **Covers:** AR-59 (infrastructure currency: Kubernetes), AR-63 · *Independent preparation, pull forward; upgrade mutation requires current 4.0 proof validation and completed 4.27 retirement*

**Acceptance Criteria:**

**Given** Story 4.0's signed restore proofs for Keycloak PostgreSQL, shared OpenBao and `hexalith-memories`
**When** the upgrade mutation is requested
**Then** Story 4.0 is `done` and all three proofs pass freshness, signature, recovery-point and off-node-storage validation
**And** a missing, stale, unsigned or failed proof keeps the upgrade blocked

**Given** the single-node topology and external etcd endpoint
**When** the maintenance window is prepared
**Then** kubeadm and workload preflights, the sequential minor-version path, the current target patch, the outage approval and rollback/stop conditions are recorded
**And** preparation does not count as authorization to mutate the cluster

**Given** the single-node cluster on v1.34.9
**When** it is upgraded in place
**Then** it runs a supported minor at its current patch, and the actual versions are recorded as evidence

**Given** the workloads that existed before the upgrade (Keycloak, OpenBao, Memories, Forgejo)
**When** the upgrade completes
**Then** each is verified healthy, or restored from its backup, and the outcome is recorded

**Given** Story 4.27's signed retirement and workload-preservation result
**When** the upgrade mutation gate is evaluated
**Then** KubeSphere's runtime, owned blocking admission dependencies and public route are absent, and any retained/replaced dependency has a named qualified owner
**And** a fresh post-retirement external-etcd recovery point and matching node/configuration inventory are independently verified
**And** the complete remaining API/add-on/admission compatibility assessment, source workload consistency findings, authenticated smoke expectations and exact revised maintenance procedure are cleared for the selected supported target patch
**And** removing KubeSphere alone never opens the hop gate or extends evidence validity.
