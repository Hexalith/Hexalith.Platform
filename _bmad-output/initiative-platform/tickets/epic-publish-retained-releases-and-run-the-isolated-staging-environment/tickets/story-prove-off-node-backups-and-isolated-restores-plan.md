---
ticket: 0
status: "done"
type: "feature"
v6_key: "4-0-prove-off-node-backups-and-isolated-restores"
v6_source: "_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md"
baseline_revision: "6ac920bd26a38b7b50818b62f6562199c6014005"
v6_record_status: "done"
title: 'Prove off-node backups and isolated restores'
epic: 4
story: 0
created: '2026-09-28'
route: 'dispatch'
baseline_commit: '6ac920bd26a38b7b50818b62f6562199c6014005'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-4-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/scaleway-backup-audit.md'
  - '{project-root}/_bmad-output/implementation-artifacts/evidence/epic-4/recovery-destination-setup.md'
depends_on: []
blocks:
  - '4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu'
  - '4-27-retire-kubesphere-without-changing-workload-data'
---

# Story 4.0: Prove off-node backups and isolated restores

As Administrator,
I want restorable off-node backups for Keycloak PostgreSQL, shared OpenBao and Memories,
So that the Kubernetes upgrade has independently proven recovery points.

## Scope and current state

This story owns the backup and restore proof split from readiness finding C-15. It does not authorize a Kubernetes upgrade or replacement of any live PVC.

Discovery on 2026-09-28 found:

- `Cluster/keycloak-postgres` in namespace `keycloak` has two ready instances and no cluster-wide `Backup` or `ScheduledBackup` resources.
- `StatefulSet/hexalith-keys` in namespace `openbao` has three ready replicas. `CronJob/openbao-raft-snapshot` writes to PVC `openbao-snapshots`, whose retained local volume is pinned to `node1`; job success is not an off-node restore proof.
- `StatefulSet/redis-stack` and `StatefulSet/falkordb` in namespace `hexalith-memories` use PVCs `data-redis-stack-0` and `data-falkordb-0`. The cluster does not serve the `snapshot.storage.k8s.io` API.

The sanitized observations are in [initial-cluster-inventory.md](../../../../implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md). The read-only follow-up of the existing provider is in [scaleway-backup-audit.md](../../../../implementation-artifacts/evidence/epic-4/scaleway-backup-audit.md). They are blockers, not completed acceptance.

## Dependencies and Administrator inputs

Before taking a backup, the Administrator records one approved evidence bundle location and, for each system, the accountable operator, recovery-point objective, retention, restore-test cadence, encrypted immutable off-node destination, restore target, cleanup owner and maximum proof age accepted by Story 4.1.

The Administrator approved these policy defaults on 2026-09-28: recovery-point objective `30m`, retention `30d`, restore-test cadence `monthly`, and maximum proof age `24h`. The Administrator also identified Scaleway as the existing backup provider. Exact Scaleway object identities, immutability, encryption, retention, failure-domain placement, credentials references and read-back checksums remain to be verified; the provider statement alone is not recovery evidence. Identity, custody, cleanup-owner and system-access inputs remain subject to the hard gates below and must not be inferred from these approvals.

On 2026-09-29 the Administrator chose the destination: a new dedicated Scaleway Object Storage bucket in `fr-par`, created with versioning and object lock enabled and a default `COMPLIANCE` retention of 30 days. It holds only Story 4.0 recovery points and evidence. `hexalith-velero-backups` stays unchanged and is not a Story 4.0 destination; a re-check that day still found no versioning, object lock, lifecycle or bucket policy on it. The new bucket needs a backup write credential that cannot delete objects or bypass retention and a separate read-only validator credential; the Velero credential must have no access to it. Velero was moved the same day from an organization-admin personal key to scoped application `hexalith-velero`, which cannot reach this bucket or IAM (see [recovery-destination-setup.md](../../../../implementation-artifacts/evidence/epic-4/recovery-destination-setup.md#velero-key-replacement)). The destination was set up and read back on 2026-09-29: bucket `hexalith-recovery-points` in dedicated Scaleway project `hexalith-recovery`, with writer application `hexalith-recovery-writer` for backups and validator application `hexalith-recovery-validator` for read-only validation. Identities, settings and probe results are in [recovery-destination-setup.md](../../../../implementation-artifacts/evidence/epic-4/recovery-destination-setup.md). Backups write only under the lifecycle-managed prefixes `keycloak/`, `openbao/` and `memories/`; sanitized evidence copies go under `../../../../implementation-artifacts/evidence/`.

The Administrator also decided on 2026-09-29:

- The bucket and credentials were set up on the Administrator's behalf with their organization-owner key. Application keys are in `~/.config/hexalith-recovery/writer.env` and `validator.env` on the Administrator's workstation and are referenced by path only; key values are never printed, logged or committed. The validator key stays in the Administrator's custody as the read-only credential used for validation.
- Keycloak uses the CloudNativePG barman-cloud plugin with the new bucket; the live instance image is not changed.
- Proof records are signed with SSH signatures (`ssh-keygen -Y sign -n hexalith-recovery`), replacing the earlier GPG choice because no GPG keys exist. The Administrator signs with `~/.ssh/id_ed25519_git_signing` (`jpiquot@itaneo.com`, `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, passphrase-protected). An `allowed_signers` file holding that public key is the verification trust root. Signing is always done by the Administrator entering their own passphrase; the implementer prepares the records and never signs on anyone's behalf.
- On 2026-10-01 the Administrator decided to sign every record alone, including cleanup and validation, so Story 4.0 has no second-person validator. This still meets `epics.md`, which requires signed proofs naming the accountable operator. As a safeguard, validation re-reads every object and storage property with the read-only validator credential, not the writer that made the backups. It does not rely on values the capture scripts recorded. `pduong@itaneo.com` keeps read-only bucket access (see [recovery-destination-setup.md](../../../../implementation-artifacts/evidence/epic-4/recovery-destination-setup.md#independent-validator-identity)) for an optional extra check; the gate does not require it.
- OpenBao has no separate custodians. It auto-unseals with `seal "static"` from Secret `openbao/openbao-seal`; its `shamir` 2-of-3 recovery shares are in Secret `openbao/openbao-operator-credentials` and are not escrowed. The module's OpenBao runbook names the Administrator as owner. On 2026-09-29 the Administrator approved a temporary copy of the static seal key into the isolated restore namespace only; it must be deleted with that namespace and proven absent in `restore-target-cleanup.json`. This approval is the custodian ceremony for Step 3 of the OpenBao proof.
- Evidence bundle location, set on 2026-09-29 under the Administrator's delegation: full operational records live in `~/hexalith-recovery-evidence/4-0/<recovery-id>/` on the Administrator's workstation (directory mode `0700`, outside Git), and every signed record plus its detached signature is uploaded by the writer to `s3://hexalith-recovery-points/evidence/4-0/<recovery-id>/`, where object lock keeps it immutable. Git holds only sanitized summaries and digests under `_bmad-output/implementation-artifacts/evidence/epic-4/`.
- Memories intake may be paused whenever the proof needs it. No deployment-owned quiescence/resume playbook exists yet, so the implementer writes it first and the Administrator approves it before use. On 2026-09-29 Redis held 3 keys (about 2 MB); `data-redis-stack-0` and `data-falkordb-0` are `openebs-hostpath-retain` volumes of 20Gi and 10Gi. Intake stays paused on any failed or uncertain capture.

After reviewing recovery run `20260929t124806z`, the Administrator decided on 2026-09-29:

- That run is a rehearsal. Its Keycloak and OpenBao proofs expire before the remaining steps can finish, so the Administrator does not sign them. When every open item is ready, a final fresh capture, restore and cleanup of all three systems runs shortly before the Story 4.1 upgrade, using the kept scripts. Only that run is signed, assembled into `backup-gate.json` and validated.
- The additions from that run are approved and kept: `ScheduledBackup/keycloak/keycloak-postgres-daily` at 02:00 UTC, and CloudNativePG `WATCH_NAMESPACE=keycloak,cnpg-system`.
- The [Memories quiescence/resume playbook](../../../../implementation-artifacts/evidence/epic-4/memories-quiescence-resume-playbook.md) is approved with these answers:
  - **D1:** Memories has zero tenants. The logical proof records that from the census (no `tenant-registry-index`), so there is no tenant export to run `verify-backup-recovery.py` against. The proof must say so explicitly rather than claim a verifier pass.
  - **D2:** not needed, because no tenant API export runs.
  - **D3:** the isolated restore covers only the paired physical copies. It restores `redis-stack` and `falkordb` under those names into a new namespace with default-deny networking and no egress exception, and needs no embedding-provider credential or `memories` app. It passes when the restored key, graph and `memories-events` stream counts and consumer-group state match the pre-copy census.
  - **D4:** the full Memories outage while both StatefulSets are at 0 for the copy is approved.
  - **D5:** the maximum quiescence-evidence age is 900 s.
  - **Resume:** the implementer may resume Memories as soon as the restore proof passes and the drain re-check is clean. Any failed or uncertain step keeps intake paused and goes back to the Administrator.
- Run the Memories rehearsal now, so the final run repeats a proven procedure.

The following infrastructure decisions are required:

1. Keycloak: operator-supported CloudNativePG object-store backup destination and credentials, supplied without committing or printing secret values. On 2026-09-29 the cluster ran CloudNativePG `1.30.0` with instance image `docker.io/library/postgres:15.15`, which has no `barman-cloud` binaries, so the in-tree `spec.backup.barmanObjectStore` method cannot run without an image change. The barman-cloud plugin needs no image change; cert-manager `v1.21.2`, which the plugin requires, is installed. Enabling the plugin on `Cluster/keycloak-postgres` triggers a rolling update of both instances ([plugin migration docs](https://cloudnative-pg.io/plugin-barman-cloud/docs/migration/)), so Keycloak briefly loses its database when the primary restarts. On 2026-09-29 the Administrator approved enabling it whenever the proof needs it.
2. OpenBao: off-node immutable destination plus an isolated restore target unsealed with the approved temporary copy of the static seal key (see above).
3. Memories: either a qualified CSI snapshot API/class and restore `StorageClass`, or the deployment-owned, read-only maintenance-pod copy procedure allowed by the module runbook. The current cluster cannot execute the runbook's CSI path.
4. Signing: SSH signatures with the trust root described above for the three proof records and their aggregate gate record.

## Ordered tasks

- [x] Record the sanitized initial inventory without Secret data.
- [x] Create an access-controlled evidence directory `evidence/epic-4/4-0/<recovery-id>/` outside Git for full operational records; commit only sanitized summaries and cryptographic digests.
- [x] Record the approved policy inputs above in `recovery-policy.json`, sign it, and bind all subsequent artifacts to its digest. For each source, record the source Kubernetes UID plus its system-native incarnation/index and the data cutoff; prove the cutoff satisfies the approved RPO at validation time.
- [x] Maintain a signed `evidence-manifest.json` that covers every backup, restore, verification, validator and cleanup object with its immutable object identity, byte length and SHA-256; encryption-at-rest/key-custody evidence; object-lock/immutability mode and expiry; retention expiry; provider account/region/failure-domain identity; source UID/incarnation/index; data cutoff and measured RPO. Independently read back and checksum every listed object before signing the final manifest.
- [x] Prove Keycloak PostgreSQL recovery:
  1. Capture the source `Cluster/keycloak-postgres` UID, PostgreSQL system identifier/timeline and WAL LSN, image digest, ready-instance count, schema/catalog digest, database/table/realm/client/user/role counts and approved non-secret canary digests without credential or row data.
  2. Create an operator-supported CloudNativePG physical backup to the approved off-node destination and wait for the operator's completed state. Record the backup resource UID, object-store identity, start/end timestamps, WAL boundary and manifest/checksum evidence.
  3. Restore into a new isolated namespace and a new CloudNativePG cluster; do not bind or replace `keycloak-postgres-1`, `keycloak-postgres-2` or any other live PVC. Prove a distinct ServiceAccount/RBAC boundary, default-deny network boundary with failed source/live-service probes, and new PV/PVC UIDs and provider volume handles with no attachment to source storage.
  4. Require the restored cluster ready; PostgreSQL system identity to be a valid recovery descendant at the recorded WAL cutoff; schema/catalog digest, inventory counts and canary digests to match; Keycloak migrations readable; and isolated login/OIDC plus representative realm/client/role checks to succeed.
  5. Write and sign `keycloak-restore-proof.json`; backup completion without steps 3–4 is a failure.
- [x] Prove OpenBao recovery:
  1. Capture the source StatefulSet UID, raft cluster identifier, peer/member set, term, commit/applied index, snapshot index, enabled non-secret mount/path inventory digest and approved canary metadata digest; then take a fresh raft snapshot through the approved OpenBao operator workflow without exposing tokens, recovery keys or data values.
  2. Hash the snapshot, transfer it to the approved encrypted immutable off-node destination, and verify the destination object identity and checksum. The `openbao-snapshots` PVC is not an acceptable destination.
  3. Restore into the isolated target using custodian-controlled unseal/recovery material; never restore over `StatefulSet/hexalith-keys` or its live PVCs. Prove the target identity cannot access source namespace resources, source services or source storage and that all restored volumes have distinct UIDs/handles.
  4. Verify the restored raft is healthy, its recovered applied index reaches the signed snapshot index, and the peer shape, sanitized mount/path inventory digest and approved canary metadata digest match the source evidence; never include secret values in evidence.
  5. Write and sign `openbao-restore-proof.json`; a successful `CronJob/openbao-raft-snapshot` run alone is a failure.
- [x] Prove Memories recovery by following [the module backup/restore contract](../../../../../references/Hexalith.Memories/docs/operations/backup-restore.md):
  1. Enumerate every tenant and the deployment-owned intake/in-flight workflow controls. Approve the quiescence/resume playbook and keep intake paused on any failed or uncertain capture.
  2. Produce validated logical exports and checksums for every tenant. Produce the paired Redis/FalkorDB physical recovery point only through qualified CSI snapshots or the runbook's approved quiesced read-only maintenance-copy path.
  3. Store logical and physical artifacts together in the approved immutable off-node destination and bind their object identities, source PVC UIDs and checksums in one recovery manifest.
  4. Restore into an isolated namespace with a distinct ServiceAccount/RBAC boundary, default-deny network policy and new PVC/PV UIDs/provider handles. Prove denied source namespace/API/live-service access and no source-volume attachment. For every tenant, require terminal restore counters to match the export and run `references/Hexalith.Memories/tools/verify-backup-recovery.py` against a consolidated tenant export.
  5. Explicitly resume source intake through the approved playbook, reconcile every queued/in-flight workflow captured at quiescence, and prove terminal processing with no missing or duplicate work before writing and signing `memories-restore-proof.json`.
  6. Preserve the verifier JSON, restore status bodies, checksums, resume/reconciliation result and smoke-test evidence.
- [x] After evidence capture, remove every isolated restore target through its approved cleanup procedure. The Administrator signs `restore-target-cleanup.json` after proving namespace/workload/RBAC/network resources absent and checking PVCs, PVs, VolumeSnapshots/contents and provider volumes/snapshots for no unapproved residual storage.
- [x] Assemble and sign `backup-gate.json` containing the final evidence-manifest digest, the three proof digests/signatures, recovery-point IDs, data cutoffs/RPO results, off-node object/storage-property validation, isolated-target validation, cleanup proof, verification timestamps, policy digest and expiry time.
- [x] Validate with the read-only validator credential rather than the writer, without relying on values the capture scripts recorded. Check the signatures, source-incarnation bindings, and every manifest entry and storage property against provider/API evidence plus read-back checksums. The Administrator signs `validation.json`, and Story 4.0 is marked `done` only if all three proofs pass.

### Final-run preparation (Administrator decision, 2026-10-01)

On 2026-10-01 the Administrator decided to prepare the final run now and to run it only when the Story 4.1 window is scheduled. This preparation takes no captures, causes no outage, mutates nothing in the cluster or bucket, and signs nothing. The rehearsal bundle `~/hexalith-recovery-evidence/4-0/20260929t124806z/` stays byte-for-byte unchanged.

- [x] Stage the final-run tool set in `~/hexalith-recovery-evidence/4-0/final-run-tools/` (mode `0700`, files `0600`, scripts `0700`, outside Git), copied from the rehearsal `tools/`. Leave out `RID`, so a tool run from the staging directory fails instead of writing into any bundle. `final-run-order.sh new` run from there must create the fresh bundle, copy every tool into it and seed `signatures/allowed_signers` with only the Administrator key above.
- [x] Apply the single-signer decision. In `policy.py`, the accountable operator, cleanup owner, cleanup signer and validator are all the Administrator. Mark the 2026-09-29 `pduong@itaneo.com` decision superseded by the 2026-10-01 decision and state that validator-credential custody stays with the Administrator. In `proofs.py`, set `validator` to the Administrator. In the final run, fail instead of falling back when `cleanup/restore-target-cleanup.json` is absent. In `sign.sh`, `final-run-order.sh` and every read-back identity string, remove the second-signer flow and `independent-validation.json`.
- [x] Add a `cleanup` output step that writes unsigned `cleanup/restore-target-cleanup.json` from the `cleanup_check.py` result. It records the absence checks for every namespace, workload, RBAC, network, PVC, PV, VolumeSnapshot and provider object, plus the deletion and absence of the temporary OpenBao seal-key copy.
- [x] Add `gate.py`. It writes `gate/backup-gate.json` with every field listed in the `backup-gate.json` task above. It refuses to write when any input record lacks a valid signature against `signatures/allowed_signers`, its `verificationResult` is not `pass`, or it is older than the policy's maximum proof age.
- [x] Add `validate.py`. It loads only `~/.config/hexalith-recovery/validator.env` and never the writer credential, and it writes unsigned `validation/validation.json`. It re-reads every manifest object and every uploaded signed record, recomputes SHA-256 and byte length, and checks the bucket and object versioning, `COMPLIANCE` lock and retain-until date against policy, plus encryption. It verifies every signature. It re-reads source UIDs and system incarnations read-only from the live API and compares them with the proofs. It also re-checks the RPO and proof age at validation time. Any failure or skipped check makes the result `fail`. If a check would need another credential or a mutating call, record it in the output as a manual final-run step; do not substitute a weaker check.
- [x] Wire `final-run-order.sh` steps `cleanup`, `records`, `gate` and `validate` into the signing order: Administrator signs cleanup → proofs and manifest → gate → `validation.json`, uploading each with `upload_signed.py`.
- [x] Commit a sanitized `../../../../implementation-artifacts/evidence/epic-4/4-0-final-run-tools.md` listing each staged file's SHA-256 and the changes made, and update the open items below.

## Evidence contract

Each sanitized proof summary must contain `schemaVersion`, `system`, `sourceIdentity`, `sourceUid`, `sourceIncarnation`, `sourceIndex`, `dataCutoff`, `measuredRpo`, `recoveryPointId`, `capturedAt`, `offNodeObjectIdentity`, `artifactSha256`, `storageProperties`, `isolatedTargetIdentity`, `isolationChecks`, `restoredAt`, `verificationChecks`, `verificationResult`, `cleanupProofSha256`, `operator`, `validator`, `policySha256`, `evidenceManifestSha256`, `expiresAt` and `signatureIdentity`. The signed full record and detached signature remain in the approved access-controlled evidence store; the committed summary contains no credentials, tokens, keys, database rows, tenant payloads or Secret values.

Story 4.1 must validate `backup-gate.json` and the three signed proofs directly. A checklist, job status, screenshot or unsigned prose summary is not a substitute.

## Hard gates and stop conditions

- Stop before capture if the destination is on `node1`, mutable by the source workload, unencrypted, or cannot be independently read back and checksummed.
- Stop if encryption, immutability/object lock, retention, failure-domain separation, data-cutoff/RPO compliance, source-incarnation binding or validation evidence is absent or contradicted.
- Stop Keycloak proof on backup/WAL failure, incomplete object-store evidence, non-isolated storage, restore failure or source/restore inventory mismatch.
- Stop OpenBao proof if a snapshot remains only on `openbao-snapshots`, the custodian ceremony is unavailable, the isolated raft is unhealthy, or verification would expose secret data.
- Stop Memories proof if quiescence evidence is missing/stale/non-zero, if only one physical store is captured, if snapshots from different attempts are paired, or if the repository verifier fails. Keep intake paused until incident command makes an explicit safe decision.
- Never delete or replace a live PVC. Never layer a restore over a dirty or uncertain target.
- Do not close the proof while an isolated target or provider storage object remains outside the approved retention set, or while Memories intake/resume reconciliation is incomplete.
- Any absent, failed, stale or unverifiable proof keeps this story open and Story 4.1's upgrade gate closed.

## Acceptance criteria

**Given** the three live data systems
**When** Story 4.0 completes
**Then** each has an encrypted immutable recovery point off `node1`
**And** each has a signed proof from a successful isolated restore into new storage

**Given** the Memories proof
**When** it is reviewed
**Then** it follows the module-owned backup/restore contract
**And** `verify-backup-recovery.py` has passed for every consolidated tenant export

**Given** `backup-gate.json`
**When** Story 4.1 validates it
**Then** the Administrator's signature on `validation.json`, made after a read-only re-check with the validator credential, covers the final evidence manifest, every object checksum/storage property, source-incarnation and data-cutoff/RPO binding, isolation tests, successful Memories resume/reconciliation and signed residual-storage cleanup
**And** any missing or failed validation blocks the upgrade

**Given** the staged final-run tools
**When** `grep -rn 'pduong\|independent-validation'` runs over them
**Then** the only matches are the record that the 2026-09-29 decision is superseded and the optional read-only access note
**And** `python3 -m py_compile` passes for every Python file and `bash -n` passes for every shell script

**Given** the unsigned rehearsal bundle
**When** `gate.py` and `validate.py` run against it in a dry-run mode that writes output only under the session scratch directory
**Then** `gate.py` refuses because the proofs are unsigned
**And** `validate.py` re-reads every manifest object with the validator credential, reports matching checksums and storage properties, and returns `fail` only for missing signatures, expired proof age or RPO staleness
**And** the SHA-256 of every file in the rehearsal bundle is identical before and after

## Implementation status (2026-09-29, rehearsal `20260929t124806z`)

The sanitized summary is [4-0-recovery-run-20260929t124806z.md](../../../../implementation-artifacts/evidence/epic-4/4-0-recovery-run-20260929t124806z.md). The full records are in `~/hexalith-recovery-evidence/4-0/20260929t124806z/`.

The rehearsal covered all three systems. Each got an off-node, COMPLIANCE-locked, AES256 recovery point in `fr-par`, read back by the validator key. Each was restored into a new isolated namespace on new volumes and verified, and every target was then removed; the cleanup check covers all four namespaces.

- **Keycloak and OpenBao:** all checks passed.
- **Memories:**
  - It followed the approved playbook. Intake was paused from 14:08:40 to 14:15:03, and both stores were stopped from 14:10:00 to 14:11:21.
  - Paired copies were taken and restored (D3). They match the pre-copy census on every durable field.
  - The drain re-check was clean, intake resumed, and `/ready` reports `Healthy`.
  - There are zero tenants, so no verifier pass is claimed (D1).
- **Finding:** the Kubernetes API Service VIP is reachable at TCP level from default-deny namespaces (kube-proxy IPVS), while every resource request is refused with 403. It is recorded for the final run.

Nothing from this run is signed, per the Administrator's decision. The kept procedure for the final run is `tools/final-run-order.sh` in the bundle.

## Final-run preparation status (2026-10-01)

The final-run tools are staged in `~/hexalith-recovery-evidence/4-0/final-run-tools/`, with no `RID` and with a `SHA256SUMS` that `new` enforces. They were revised after the review below. The sanitized file list, digests, changes, self-test and dry-run results are in [4-0-final-run-tools.md](../../../../implementation-artifacts/evidence/epic-4/4-0-final-run-tools.md).

- **Single-signer changes:** `policy.py`, `proofs.py`, `sign.sh`, `final-run-order.sh` and the read-back identity strings now name the Administrator as the only signer and as validator.
- **New tools:** `cleanup_record.py`, `gate.py`, `validate.py`, `s40verify.py` and `selftest.sh`.
- **Signing order:** `final-run-order.sh` enforces it: the policy before any capture, then cleanup, then the manifest and proofs, then the gate, then `validation.json`. Each record is uploaded through `sign.sh`.
- **Re-runs:** signed records cannot be overwritten by a re-run.
- **Pre-capture gate:** `precheck.py` stops the run when its gate fails, including a bucket-policy digest that differs from the pinned revision.
- **Self-test:** `selftest.sh` passes all 32 assertions. It runs the sign, upload, records, gate and validate chain against a local moto S3 server, with a throwaway key and a stubbed kubectl, including a tampered-upload failure.
- **Dry runs on the unsigned rehearsal bundle:**
  - `gate.py` refused.
  - `validate.py` re-read all 39 manifest objects with the validator key, and checksums and storage properties matched. It failed on:
    - missing signatures (14);
    - the superseded validator named in the rehearsal proofs (`identity`, 3);
    - proof age (3) and RPO staleness (3);
    - the rehearsal policy's pre-2026-09-30 bucket-policy digest (`storage`, 1).

    Checks blocked by the absent signed records were skipped under their own categories. The `identity` and `storage` failures come from review fixes G9 and G3. They go beyond the dry-run acceptance criterion, which was written before the review, and both are true of the rehearsal records.
  - All 76 rehearsal files kept their SHA-256.
- **Not done in preparation:** nothing was captured, mutated or signed.

**Open at preparation time (resolved by the final run below):**

- The final signed run shortly before the Story 4.1 upgrade. Start it no earlier than about 20 h before the planned kubeadm hop, with `./final-run-order.sh new` from the staging directory, and follow the order in [4-0-final-run-tools.md](../../../../implementation-artifacts/evidence/epic-4/4-0-final-run-tools.md#for-the-final-run). Before signing `validation.json`, perform the two manual steps it lists:
  - **M1:** the Memories `run_id`.
  - **M2:** every IAM policy of the writer, plus its bucket-policy statement.
- The signed `restore-target-cleanup.json`, `backup-gate.json` and `validation.json`.

## Final operational result — 2026-10-01

Fresh run `20261001t061620z` completed after the Administrator requested the maintenance start immediately. The Administrator subsequently instructed the implementer to perform signing and supplied the signing-key unlock input interactively; this explicit delegation supersedes the earlier personal-entry restriction for this run. The pinned Administrator key signed the policy before capture, then cleanup, manifest, all three proofs, gate and final validation. No unlock input was written to workspace files, environment variables or execution logs.

All three isolated restores passed under the approved scope, Memories intake resumed with healthy readiness and no missing or duplicate work, and all restore targets and temporary seal-key copies were removed. Read-only final validation passed 648 checks with zero failures/skips, including independent readback of all 553 manifest object versions. M1/M2 passed eight manual checks, with actual observations and delegated execution recorded in the signed validation. The eight required signed records and signatures were independently read back and cryptographically verified with exact gate/manifest/policy/recovery-ID bindings; all 80 local manifest files remained unchanged.

The [sanitized final-run summary](../../../../implementation-artifacts/evidence/epic-4/4-0/20261001t061620z/summary.md), [record hash ledger](../../../../implementation-artifacts/evidence/epic-4/4-0/20261001t061620z/evidence-hashes.json) and three proof projections retain the required identities, cutoffs, indexes, digests, checks, signature identity and expiry. Signed full records remain outside Git and in the encrypted immutable evidence store. A ninth signed observations supplement clarifies the retained OpenBao proof generator's rehearsal-era aborted-attempt note (no target was aborted in this fresh run) and the fresh Memories census input supplied without changing the checksum-verified tools. No tenant verifier pass is claimed for the approved zero-tenant D1/D3 scope. The previously disclosed API-VIP TCP reachability and inferred OpenEBS host-directory cleanup limitations remain explicit.

Story 4.0 is `done` on this evidence. The backup gate expires at `2026-10-02T06:16:52Z`; Story 4.1 must recheck freshness, source identity, signatures and bindings immediately before any hop. Its remaining node/etcd, maintenance ownership, preflight, compatibility and storage gates still prevent upgrade mutation.

## Fresh operational refresh — 2026-11-29 (`20261129t163256z`)

Ahead of Story 4.27 and Story 4.1 execution, the Administrator authorized a fresh Story 4.0 run on 2026-11-29 (maintenance window ending `2026-11-30T16:00:00Z`), including held-target cleanup of the stopped 2026-11-01 attempt (`recovery-4-0-kc`, `recovery-4-0-bao`, 4 PVs, temporary OpenBao seal-key copy, and CNPG `WATCH_NAMESPACE=keycloak,cnpg-system`). Local runtime binaries (`kubectl` v1.34.12, `age` v1.3.2, `uv` `boto3` venv) and checksummed `tools-complete-v4` (50 files) were staged outside Git under `~/hexalith-recovery-evidence/4-0/`.

Fresh run `20261129t163256z` completed with interactive Administrator SSH signing of all eight records (`jpiquot@itaneo.com`, `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`, namespace `hexalith-recovery`). All three systems — Keycloak PostgreSQL (RPO `13 s`, private port-forward OIDC check after Story 4.2), OpenBao (RPO `41 s`, no aborted target attempt), and Memories across all three durable stores (`redis-stack`, `falkordb`, and `access-telemetry-postgresql`, combined RPO `364 s`, telemetry PG RPO `40 s` with `age`-encrypted dump `memories/20261129t163256z/telemetry-postgresql.dump.age`) — passed isolated restore, verification, resume/reconciliation, and target cleanup. Read-only validator validation (`dryRun: false`) passed **112/112 checks with 0 failures and 0 skips** (`manifestObjectsReRead: 15 == manifestObjectsMatching: 15`), M1/M2 manual checks were confirmed by the Administrator, and the live signed bundle passed direct validation against `eng/cluster-management/retire.py` (`validate_backup` + `validate_memories_telemetry`) and `eng/kubernetes-upgrade/prepare.py` (`inspect_record`).

The [sanitized refresh summary](../../../../implementation-artifacts/evidence/epic-4/4-0/20261129t163256z/summary.md), [record hash ledger](../../../../implementation-artifacts/evidence/epic-4/4-0/20261129t163256z/evidence-hashes.json), [tool/runtime digest inventory](../../../../implementation-artifacts/evidence/epic-4/4-0-tools-complete-v4.md), and three proof projections (`keycloak`, `openbao`, `memories`) are committed with zero credentials, tokens, keys, or row payloads. Although `gate/backup-gate.json` expires at `2026-11-30T16:33:07Z` (basis: `policy.preparedAt`), the approved maintenance window ends at **`2026-11-30T16:00:00Z`**, which is the binding effective execution deadline; Story 4.27 and Story 4.1 must recheck freshness, source identities, signatures, and bindings immediately before execution.

## Review Triage Log

Review of the final-run preparation on 2026-10-01 used three layers: Blind Hunter (B), Edge Case Hunter (E) and Verification Gap (V, pre-verified). Groups (G) share one root cause.

| ID | Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- | --- |
| B1 | Frontmatter `in-review` disagrees with body/sprint-status `in-progress` | reject | — | `in-review` is the workflow's transient review state; the final status is set when the build closes, and the fix would edit this spec. |
| B2a | `gate.py` hard-codes `pass` without enforcing its computed RPO/off-node/isolation flags | high | patch G1 | `gate.py` computes `withinPolicy`, `allInManifest`, `allSse`, `allCompliance` and `allIsolationChecksTrue` but never refuses on them, and the proofs' `verificationResult` omits `measuredRpo.withinPolicy`; Story 4.1 validates the gate directly. |
| B2b | Gate `expiresAt` ignores the policy/manifest/cleanup ages it enforces | low | patch G2 | `gate.py` age-checks `preparedAt`/`generatedAt`/`checkedAt`, but `expiresAt` is only the earliest proof expiry. |
| B3 | Story 4.1 never consumes `validation.json` | medium | defer | Story 4.1's gate and the evidence contract check only `backup-gate.json` and the proofs; a failed validation blocks 4.1 only through the sprint status. The fix belongs to Story 4.1. |
| B4 | Dry-run result relies on blocked checks filed under `signature` | low | patch G9 | `validate.py` files skipped cleanup/gate/upload checks and the validator-identity check under category `signature`. |
| B5 | Bucket-policy digest recorded but never enforced; M2 covers one IAM policy | medium | patch G3 | `precheck.py` gate and `validate.py` never compare the observed digest with `2beba1ea…`; M2 names only policy `b64476cd…`. |
| B6 | API isolation relaxed with no automated replacement | medium | patch G5 | `iso_mem.py` drops `kube-api` from `allSourceProbesBlocked`; no tool checks anonymous API resource access, which Memories step 4 requires. |
| B7 | Memories tasks/stop conditions contradict D1/D3 | reject | — | The fix would edit this spec; D1/D3 are recorded as Administrator decisions in it. |
| B8 | Approved playbook still says DRAFT | low | patch G17b | Front matter says "not approved"; the file cannot change without breaking hash `61a7766e…`. |
| B9 | Superseded second-validator text left in evidence docs | low | patch G17a | `recovery-destination-setup.md:46` and the rehearsal summary's line 14 still require independent validation. The `epics.md` "independently proven" sub-claim is rejected: the spec records the Administrator's reading. |
| B10 | `sign.sh` partial failure dead-ends | medium | patch G6 | Upload runs after all signatures; a mid-batch failure leaves `.sig` files that a re-run refuses. |
| B11 | Manual-step results not captured in a signed record | low | reject | `validation.json` records each manual step's procedure and expected value, and the signature attests them; only an audit nicety is lost and the fix needs a new input path. |
| B12 | Upload chain never ran; doc's scratch-clone claim is inconsistent | medium | patch G10 | No `uploads.json` exists anywhere; `gate.py` step 5 refuses without uploads, yet the doc says the clone produced a complete gate without uploads. |
| B13 | Captures can run under an unsigned policy | medium | patch G21 | `final-run-order.sh` lets the policy be signed "with the proofs", while `policy.py` says nothing is approved until it verifies. |
| B14 | Manifest "covers validator objects" vs signing order | reject | — | Wording in this spec's pre-existing task; the fix edits the spec. |
| B15a | Residual-risk list incomplete | low | patch G18 | Single signer, co-located writer/validator keys and the validator account's `OrganizationManager` with MFA off are not listed. |
| B15b | CNPG uses the general writer key in the source namespace | medium | defer | Secret `keycloak/recovery-writer-s3` lets the source workload add versions under any prefix, including `../../../../implementation-artifacts/evidence/`; pre-existing rehearsal setup. |
| B16 | "Does not rely on capture-recorded values" over-claims | medium | patch G8 | RPO timestamps, isolation, restore checks and Memories resume are taken from the signed proofs. |
| B17 | "RPO at validation time" undefined | false | — | `validate.py` `rpo.*.measuredWithinPolicy` re-proves at validation time that each cutoff meets the 30 m RPO; staleness is an extra check. |
| B18 | `cleanup_check.py` can pass when it should fail | low | patch G14 | By-name namespace check treats any error as absent; recorded-UID checks are vacuous when files are missing; PV deletion can race. |
| B19 | Readiness renumbering note incomplete | low | defer | Planning-doc maintenance from an earlier commit, outside this story's goal. |
| B20a | Spec context list omits playbook and summaries | reject | — | The fix edits this spec. |
| B20b | Staged tools not checked against committed digests | medium | patch G11 | Same as V4. |
| B20c | Manifest/validate read every bucket version | medium | patch G13 | Same root cause as E6/E7. |
| B20d | No time budget or latest start | low | patch G20 | The run must finish inside the 24 h expiry before the hop; nothing states it. |
| E1 | `sign.sh` mid-batch failure | medium | patch G6 | See B10. |
| E2 | `write_json` overwrites signed records on re-run | medium | patch G7 | `s40lib.write_json` has no `.sig` guard; re-running `policy`/`records` invalidates signatures and deadlocks `sign.sh`. |
| E3 | Cleanup re-run rewrites `cleanup-check.json` after signing | medium | patch G7 | The signed record's `cleanupCheckSha256` then no longer matches, and nothing checks it. |
| E4 | `precheck.py` exits 0 on failed gate | medium | patch G4 | `preCaptureGate` is written but never enforced; `policy.py` does not read it. |
| E5 | Bucket-policy digest not enforced | medium | patch G3 | See B5. |
| E6 | `retainUntilPassed` fails after 2026-10-29 | medium | patch G13 | The manifest holds the canary, rehearsal and old WAL versions, whose locks end from 2026-10-29. |
| E7 | Lifecycle delete markers fail checks from 2026-10-30 | medium | patch G13 | 31-day expiry in a versioned bucket adds markers; `noDeleteMarkers`, `preCaptureGate` and `allObjectsInRetentionSet` all require zero. |
| E8 | Gate hard-coded `pass` | high | patch G1 | See B2a. |
| E9 | Gate `expiresAt` | low | patch G2 | See B2b. |
| E10 | `proofs.py` uses the minimum max-age across systems | low | patch G15 | `validate.py` expects each system's own value; a direct correction. |
| E11 | Cleanup races OpenEBS PV deletion | low | patch G14 | Namespace deletion completes before the provisioner removes released PVs. |
| E12 | Retain-policy target PV leaves data | low | reject | Target PVs use `openebs-hostpath` with reclaim `Delete` (recorded in the cleanup residuals); unlikely, and the guard adds complexity. |
| E13 | No API resource-denial check | medium | patch G5 | See B6. |
| E14 | Status inconsistency | reject | — | See B1. |
| E15 | `recovery-destination-setup.md` open gap superseded | low | patch G17a | See B9. |
| E16 | Validation over-claim | medium | patch G8 | See B16. |
| E17 | Cleanup provider-object absence is inferred | low | patch G16 | `providerObjects` passes on PV deletion and bucket prefixes; the basis is not stated in the check. |
| E18 | Category masking | low | patch G9 | See B4. |
| V1 | Upload chain never exercised | medium | patch G10 | Pre-verified; see B12. |
| V2 | Bucket-policy digest never compared | medium | patch G3 | Pre-verified; see B5. |
| V3 | API-access-denied evidence missing | medium | patch G5 | Pre-verified; see B6. |
| V4 | `new` not tied to verified digests | medium | patch G11 | Pre-verified; `new` compares copies only with the staging directory. |
| V5 | Gate says `pass` on RPO breach | high | patch G1 | See B2a. |
| V6 | `processIncarnation` has zero clock tolerance | medium | patch G12 | API-server `creationTimestamp` vs workstation `capturedAt`; the dry run passed with 0 s margin. |
| V7 | `preCaptureGate` not enforced | medium | patch G4 | See E4. |
| V8 | No retry after failed upload | medium | patch G6 | See B10. |
| V9 | Status inconsistency | reject | — | See B1. |

## v6 story contract

As Administrator,
I want restorable off-node backups for Keycloak PostgreSQL, shared OpenBao and `hexalith-memories`,
So that the disruptive cluster upgrade has independently proven recovery points instead of relying on node-local data or backup-job success.

**Repo:** Administrator operations · **Covers:** AR-59 (upgrade prerequisite), AR-63 · *Independent, pull forward; prerequisite for Story 4.1 upgrade execution*

**Acceptance Criteria:**

**Given** the existing Keycloak PostgreSQL cluster, shared OpenBao raft data and `hexalith-memories` Redis/FalkorDB data
**When** Story 4.0 completes
**Then** each system has an encrypted, immutable recovery point stored off the cluster node
**And** each recovery point has been restored into an isolated target and verified against its source inventory without replacing a live PVC

**Given** the three isolated restore rehearsals
**When** their evidence is assembled
**Then** the signed proofs name the recovery-point identifiers, off-node object identities and checksums, isolated targets, verification results, timestamps and accountable operator
**And** backup-job success without successful isolated restore verification is not accepted as proof

**Given** any missing, stale, unsigned or failed proof
**When** Story 4.1 reaches its mutation gate
**Then** the Kubernetes upgrade remains blocked

## Prior builds

### [spec-4-0-prove-off-node-backups-and-isolated-restores.md](../../../archive-v6/spec-4-0-prove-off-node-backups-and-isolated-restores.md)

- Original build status: done.
- Recorded baseline: 1453709fd54f6a7f8e050caa747649f2229f21bd.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Story 4.27 will execute within 20 hours, but Story 4.0's prior proofs (`20261001t061620z`, `20261014t112353z`) are expired, the stopped 2026-11-01 attempt (`20261101t131121z`) left `recovery-4-0-kc`, `recovery-4-0-bao`, and expanded CNPG `WATCH_NAMESPACE` active on `node1`, and the pinned `kubectl` v1.34.x, `age`, and `boto3` venv paths are missing on the host. Stories 4.27 and 4.1 require fresh, unexpired Story 4.0 evidence satisfying `eng/cluster-management/retire.py:443-558` (including Memories' third durable store `access-telemetry-postgresql`).

**Approach:** Stage the missing local runtime binaries/venv outside Git, clean up the held 2026-11-01 targets and CNPG watcher, assemble a pragmatic checksummed `tools-complete-v4` from `final-run-tools` + the `access-telemetry-postgresql` capture/restore/validation contract (without Nov-1 continuation scaffolding), run a fresh full Story 4.0 cycle with Administrator SSH signing, and commit only sanitized evidence.

## Decisions

- **Scope:** Full live Story 4.0 refresh now so Story 4.27 can consume the 24 h gate within 20 hours.
- **Held targets:** Clean up active `recovery-4-0-kc` and `recovery-4-0-bao` (4 PVs + temporary OpenBao static seal-key copy) and restore CNPG `WATCH_NAMESPACE=keycloak,cnpg-system` before capture.
- **Deferred item B15b:** Keep `keycloak/recovery-writer-s3` prefix scoping deferred; reuse existing verified `~/.config/hexalith-recovery/{writer,validator}.env` and pinned bucket-policy digest (`2beba1ea...`).
- **Tooling pragmatism:** Do not carry over dead Nov-1 single-run continuation bindings (`retained-keycloak-point`, `predecessor-stop-lineage`, `node-production-scope-v6`, 49-step `command-plan.json`); produce exactly what `retire.py:443-558` and `prepare.py` require.
- **Live operational authorization (approved 2026-11-29):** UTC maintenance window end `2026-11-30T16:00:00Z`; held-target cleanup (`recovery-4-0-kc`, `recovery-4-0-bao`, 4 PVs, temp OpenBao seal key, CNPG `WATCH_NAMESPACE=keycloak,cnpg-system`) approved; brief Memories intake pause and store quiescence outage approved; cluster-wide freeze on `dapr.io/app-id=eventstore` workflows confirmed; interactive Administrator SSH signing (agent pauses with exact command so passphrase stays local).

## Boundaries & Constraints

**Always:** Keep full bundles, secrets, private keys, and pinned binaries outside Git (`~/hexalith-recovery-evidence/4-0/`, mode `0700`); commit only sanitized summaries/digests under `_bmad-output/implementation-artifacts/evidence/epic-4/`. Reuse the single-signer SSH trust root (`jpiquot@itaneo.com`, namespace `hexalith-recovery`), `s3://hexalith-recovery-points` (`fr-par`, AES256, 30d `COMPLIANCE`), and `retire.py:443-558` schema checks (`redis-stack`, `falkordb`, `access-telemetry-postgresql`). Leave pre-existing dirty submodules (`references/Hexalith.CiCd`, `references/Hexalith.EventStore`) untouched.

**Never:** Mutate historical bundles (`20260929t124806z`, `20261001t061620z`, `20261014t112353z`, `20261101t131121z`) or hash-bound `memories-quiescence-resume-playbook.md`. Never delete/replace live source PVCs, sign on the Administrator's behalf, print or commit secrets from `~/.config/hexalith-recovery/*.env` or `~/.config/hexalith/agent-readback`, or claim a restore proof without isolated restore verification, cleanup, and validator-only readback.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|---|---|---|---|
| Missing runtime/SDK | Absent `kubectl` v1.34.x, `age`, or `boto3` venv | Stage checksum-verified `kubectl`, `age`, and `uv` `boto3` venv under `~/hexalith-recovery-evidence/4-0/runtime/` | Refuse ambient Python or `kubectl` v1.36.1 skew |
| Held restore targets | Active `recovery-4-0-{kc,bao}` (4 PVs), expanded `WATCH_NAMESPACE` | Delete namespaces, confirm 4 PVs + temp seal key absent, restore `WATCH_NAMESPACE=keycloak,cnpg-system` | Stop before capture if any residual remains |
| Active EventStore publisher | Any Pod with `dapr.io/app-id=eventstore` in any namespace | Memories drain/quiescence gate fails closed | Keep intake paused on uncertain capture; stop safely |
| Complete Memories stores | `redis-stack`, `falkordb`, `access-telemetry-postgresql` | Capture paired Redis/FalkorDB + `age`-encrypted PG dump (`memories/<rid>/telemetry-postgresql.dump.age`), isolated-restore all 3, verify 11 PG checks + 6 `memories/telemetry/*` receipts | Any failed check or RPO > 1800s fails gate/validation |
| Signing & freshness | 8 signed records + `validation.json` (`dryRun: false`) | Valid `hexalith-recovery` SSH sigs, 0 fail/skip, `manifestObjectsReRead == manifestObjectsMatching > 0`, expiry <= 24h | Refuse overwriting signed records or partial uploads |

</frozen-after-approval>

## Code Map

- `eng/cluster-management/retire.py:443-558` -- Authoritative Story 4.27 backup validator (`validate_backup`, `validate_memories_telemetry`); enforces all 8 signed `BACKUP_FILES`, `validation.json` (`dryRun: false`), 24 h freshness, and `access-telemetry-postgresql` fields. Do not weaken.
- `eng/kubernetes-upgrade/prepare.py:43,155-158` -- Story 4.1 backup-gate consumer.
- `_bmad-output/implementation-artifacts/evidence/epic-4/4-0-final-run-tools.md` & `memories-quiescence-resume-playbook.md` -- M1/M2 manual audit contract and hash-bound quiescence playbook (do not modify playbook).
- `~/hexalith-recovery-evidence/4-0/final-run-tools/` -- Proven Oct 1 v1 scripts (37/37 `SHA256SUMS` OK); base for `tools-complete-v4`.
- `~/hexalith-recovery-evidence/4-0/20261101t131121z/tools-complete-v3/` -- Reference `telemetry_*.py`, `proofs_complete.py`, `manifest_complete.py`, `validate_complete.py` for `access-telemetry-postgresql` schema compliance; do not mutate in place.
- `~/.config/hexalith-recovery/{admin,validator,writer}.env`, `~/.config/hexalith/agent-readback`, `~/.kube/hexalith-production`, `~/.ssh/id_ed25519_git_signing` -- Workstation credentials/trust roots (paths only).

## Tasks & Acceptance

**Execution:**
- [x] `~/hexalith-recovery-evidence/4-0/runtime/` -- Stage checksum-verified `kubectl` v1.34.12, `age` v1.3.2, and a `uv` Python venv with `boto3` -- Replaces absent host runtime paths.
- [x] `~/hexalith-recovery-evidence/4-0/tools-complete-v4/` -- Build pragmatic checksummed toolset from `final-run-tools/` + `access-telemetry-postgresql` capture/restore/validate contract, fixing `memories/census.json` and OpenBao `abortedAttempt` assumptions, and run offline self-test/schema tests -- Satisfies `retire.py:443-558` without Nov-1 bloat.
- [x] Cluster (`recovery-4-0-{kc,bao}`, `cnpg-system/cnpg-controller-manager`) -- Delete held restore namespaces, verify 4 PVs and temporary OpenBao seal key absent, and restore `WATCH_NAMESPACE=keycloak,cnpg-system` -- Clears stale 28-day residuals.
- [x] `~/hexalith-recovery-evidence/4-0/<new-rid>/` -- Run fresh Story 4.0 cycle: sign policy -> Keycloak, OpenBao, and Memories (Redis + FalkorDB + `access-telemetry-postgresql`) captures & isolated restores -> Memories resume -> cleanup + sign -> manifest & 3 proofs + sign -> gate + sign -> M1/M2 + validator-only `validate` (`dryRun: false`) + sign -- Produces fresh unexpired 4.27/4.1 gate.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/<new-rid>/` & `story-prove-off-node-backups-and-isolated-restores-plan.md` -- Commit sanitized summary, hash ledger, and proof projections (zero secrets) and update status notes -- Auditable repository evidence.

**Acceptance Criteria:**
- Given `runtime/` and `tools-complete-v4/`, when checksums and offline tests run, then all pass with zero live mutations.
- Given held-target cleanup, when checked, then `recovery-4-0-{kc,bao}` and their 4 PVs are absent and CNPG `WATCH_NAMESPACE` is `keycloak,cnpg-system`.
- Given the completed `<new-rid>` bundle, when validated against `eng/cluster-management/retire.py` (`validate_backup` + `validate_memories_telemetry`) and `prepare.py`, then all 8 signed records pass with 0 fail/skip, `dryRun: false`, matching off-node readbacks, and expiry within 24 h.

## Implementation Notes

- **Recovery ID:** `20261129t163256z` (`~/hexalith-recovery-evidence/4-0/20261129t163256z/`, mode `0700`; gate expires `2026-11-30T16:33:07Z`).
- **Staged runtime (`~/hexalith-recovery-evidence/4-0/runtime/`):** `kubectl` v1.34.12 (`90b7b905...`), `age` v1.3.2 (`eb7dd1b5...`), `age-keygen` v1.3.2 (`0a0009db...`), `uv` Python 3.12.13 venv with `boto3` 1.44.13.
- **Toolset (`~/hexalith-recovery-evidence/4-0/tools-complete-v4/`):** 50 checksummed files (`SHA256SUMS` OK, 10/10 offline unit tests passing, covering all 5 I/O & Edge-Case Matrix rows). Key pragmatic adjustments found during live execution and synced back to `tools-complete-v4/`:
  - `kc_oidc.py`: uses private `kubectl port-forward` to `keycloak/deploy/keycloak` (38080:8080) for live reference claims since Story 4.2 closed public `/realms/master` (HTTP 404).
  - `s40verify.classify_delete_markers` + `cleanup_check.py`: tolerates lifecycle-purged delete markers (`IsLatest=True`, `nv=None`) under `keycloak/`, `openbao/`, and `memories/` when `noncurrentDays` is enabled (still rejects any premature marker or any marker under `../../../../implementation-artifacts/evidence/`).
  - `sign.sh`: applies `chmod 0600 "$f.sig"` after `ssh-keygen -Y sign` so detached signatures satisfy `retire.py`'s `private_file` mode check (`& 0o077 == 0`).
  - `telemetry_postgres_adapter.py`: normalizes PostgreSQL default non-public schema ACL `NULL` (`acldefault('n', owner)`) to `[owner=UC/owner]` so restored `access_telemetry` matches source after `pg_dump` omits redundant default ACLs.
  - `telemetry_run.py`: retries transient Calico CNI pod-termination annotation race (`metadata-cni-status-annotation-invalid`) on volume probe and waits up to 5 s for `ValidatingAdmissionPolicyBinding` informer sync before asserting fence denial.
- **Verification:** `retire.validate_backup` + `retire.validate_memories_telemetry` and `prepare.inspect_record` all passed directly against the live signed `20261129t163256z` bundle (8/8 signed records, 16/16 verified S3 uploads, 112/112 validator checks, 0 fail/skip, `dryRun: false`).
- **Sanitized repository evidence:** `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/20261129t163256z/` (`summary.md`, `evidence-hashes.json`, `keycloak-proof-summary.json`, `openbao-proof-summary.json`, `memories-proof-summary.json`, `SHA256SUMS`).

## Spec Change Log

## Review Triage Log

| ID | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| BH-01 | false | reject | `git show --stat 862391e4` confirms our Step-1 `../../../archive-v6/epic-4-context.md` refresh was already committed in `862391e4`; the unstaged `../../../archive-v6/epic-4-context.md` diff belongs to concurrent Story 4.8/4.9 work alongside `spec-4-8-*`/`spec-4-9-*`, not Story 4.0's implementation. |
| BH-02 | medium | patch | Verified `20261129t163256z/tools/SHA256SUMS` fails on 3 mid-run patched scripts (`sign.sh`, `telemetry_postgres_adapter.py`, `telemetry_run.py`; actual executed hashes are in `manifest/evidence-manifest.json`), `tools-complete-v4/test_tools_v4.py` later expanded, and `restore-bao-ca.crt` has mode `0644`. Fix mode to `0600`, fix `bao_target.py`, and disclose divergence in `summary.md`. |
| BH-03 | low | patch | Verified only truncated 8-char SHA-256 prefixes appear for staged `runtime/` binaries, `tools-complete-v4`, and bucket policy. Commit sanitized `../../../../implementation-artifacts/evidence/epic-4/4-0-tools-complete-v4.md` with full 64-char digests. |
| BH-04 | medium | patch | Verified all 3 proof summaries share Memories' `age` `keyCustody` wording and `summary.md` omits the independent decryption risk of the second `age` recipient (`~/.config/hexalith/agent-readback`). Fix `tools-complete-v4/proofs.py` per-system wording and disclose both recipients and custody risk in `summary.md`. |
| BH-05 | medium | patch | Verified `validate.py` ran before `validation.json` was signed/uploaded (covering first 7 records) and no `finalSignedRecordReadBackSha256` receipt exists. Perform independent post-upload validator readback + `ssh-keygen -Y verify` for `validation.json`/`.sig`, record receipt digest in `evidence-hashes.json`, clarify `summary.md` (including M1/M2 attribution), and add `.sig` readback verification to `tools-complete-v4/upload_signed.py`. |
| BH-06 | low | patch | Verified `memories-proof-summary.json` matches the signed proof schema (`retire.py` compliant) while `summary.md` omits telemetry sub-proof expiry (`17:30:02Z`) and `dataCutoff` (`17:29:31Z`). Document telemetry timing/scope clearly in `summary.md`. |
| BH-07 | medium | patch | Verified maintenance window ends `2026-11-30T16:00:00Z`, 33 min before `gateExpiresAt` (`2026-11-30T16:33:07Z`), with no executor warning. Record `effectiveExecutionDeadline` (`2026-11-30T16:00:00Z`) in `summary.md`, `evidence-hashes.json`, and `4-0`, and clamp `expiresAt` in `tools-complete-v4/gate.py`. |
| BH-08 | low | patch | Verified `cleanup_check.py` has no `ValidatingAdmissionPolicy` check; admission-fence removal lives in `memories/telemetry/cleanup.json`. Fix attribution in `summary.md` and add VAP/VAPB check to `tools-complete-v4/cleanup_check.py`. |
| BH-09 | medium | patch | Verified `tools-complete-v4/s40verify.py:254-256` tolerates `(IsLatest=True, nv=None)` delete markers without an age check. Enforce `noncurrentDays` age check and add negative unit test. |
| BH-10 | low | reject | Fix edits this build's spec (rejected per step-04 rule), and `baseline_commit` (`1453709f`) must remain preserved per step-03 rule. |
| BH-11 | low | patch | Verified `story-prove-off-node-backups-and-isolated-restores-plan.md` `blocks:` omits `4-27-retire-kubesphere-without-changing-workload-data` and `tools-complete-v4/proofs.py` still cites `20260929t124806z`. Patch `4-0` frontmatter and `tools-complete-v4/proofs.py`. |
| EC-01 | medium | patch | Verified `s40verify.py:254-256` lacks age bound on versionless delete markers; grouped with BH-09. |
| EC-02 | low | patch | Verified `tools-complete-v4/sign.sh:35-37` skips `chmod 0600` (and symlink check) when `.sig` already exists. Refuse symlink and enforce `chmod 0600` before `continue`. |
| EC-03 | low | patch | Verified `tools-complete-v4/telemetry_postgres_adapter.py:1014-1016` interpolates schema owner unquoted into default ACL. Apply PostgreSQL identifier quoting when needed. |
| EC-04 | low | patch | Verified `tools-complete-v4/kc_oidc.py:87-94` indexes `vt["access_token"]` and iterates `realms` without checking HTTP 200 / payload type. Guard both with clear `RuntimeError`. |
| EC-05 | false | reject | Same concurrent external `../../../archive-v6/epic-4-context.md` edit as BH-01; not caused by Story 4.0's implementation. |
| EC-06 | high | patch | Verified `cd ~/hexalith-recovery-evidence/4-0/runtime && sha256sum -c SHA256SUMS` fails with 3 missing-file errors because `bin/` prefix was omitted. Fix `runtime/SHA256SUMS` to `bin/kubectl`, `bin/age`, `bin/age-keygen` and verify in `test_tools_v4.py`. |
| EC-07 | false | reject | Same concurrent external `../../../archive-v6/epic-4-context.md` edit as BH-01; not caused by Story 4.0's implementation. |

## Verification

**Commands:**
- `cd ~/hexalith-recovery-evidence/4-0/tools-complete-v4 && sha256sum -c SHA256SUMS` -- expected: all OK
- `~/hexalith-recovery-evidence/4-0/runtime/venv/bin/python -B -m unittest discover -s ~/hexalith-recovery-evidence/4-0/tools-complete-v4 -p 'test_*.py' -v` -- expected: 0 failures/skips
- `kubectl --kubeconfig ~/.kube/hexalith-production --context jpiquot@local get ns recovery-4-0-kc recovery-4-0-bao recovery-4-0-mem recovery-4-0-mem-telemetry` -- expected: all NotFound after cleanup
- Validate `<new-rid>` bundle with `eng/cluster-management/retire.py` `validate_backup` / `validate_memories_telemetry` -- expected: pass with 0 errors
- `git status --short` -- expected: sanitized evidence/spec docs only; submodule pointers unchanged

**Manual checks (if no CLI):**
- Inspect committed files under `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/<new-rid>/` to confirm zero credentials, tokens, keys, or row payloads.
- Confirm interactive Administrator SSH signing of all 8 records and M1/M2 manual observations.

### [spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md](../../../archive-v6/spec-4-0-4-3-start-urgent-kubernetes-upgrade-track.md)

- Original build status: done.
- Recorded baseline: 7cbc4c528acfa4b784b4f6fed56a732380221304.

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Epic 4’s date-bound cluster work is still in backlog while Kubernetes 1.34 reaches end of life on 2026-10-27. Story 4.1 also combines a hard pre-upgrade gate—off-node backups and isolated restore proofs for Keycloak PostgreSQL, OpenBao, and Memories—with the disruptive in-place upgrade, even though those proofs do not exist today.

**Approach:** Add Story 4.0 as the independently executable backup-and-restore prerequisite, retain the existing 4.1–4.3 identities, and activate Stories 4.0–4.3 immediately. Create implementation story files and sanitized discovery evidence so backup work, upgrade preparation, exposure closure, and runner relocation can proceed independently while the actual Kubernetes mutation remains blocked until Story 4.0 is done.

## Boundaries & Constraints

**Always:** Preserve the five pre-existing dirty submodules unchanged. Keep Story 4.1’s upgrade execution fail-closed on all three signed restore proofs. Preserve original Story 4.1–4.3 numbering by using numeric prerequisite Story 4.0. Treat live-cluster inspection as evidence, redact secret values, and distinguish observed state from completed acceptance. Mark Epic 4 and Stories 4.0–4.3 `in-progress` because work and discovery have begun.

**Never:** Do not run `kubeadm upgrade`, drain or reboot the node, delete or replace PVCs, expose credentials, claim a successful restore from backup-job success alone, close an administrative route without a usable Administrator path, disable registry anonymous reads before consumers have verified credentials, or remove the in-cluster runner before an external runner passes jobs without cluster access.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Story split | C-15 and existing Story 4.1 | Story 4.0 owns all three backup/restore proofs; 4.1 depends on 4.0 and owns only upgrade/preflight/post-check work | Any missing proof keeps the upgrade gate closed |
| Existing identities | Current Stories 4.1–4.3 and downstream cross-references | Their numbers and sprint keys remain stable | Do not renumber the remainder of Epic 4 |
| Live inventory | Cluster context `jpiquot@local` | Sanitized, timestamped evidence records observed versions, backup gaps, exposures, and runner placement | Omit Secret data and label incomplete observations explicitly |
| Sprint activation | Epic 4 and Stories 4.0–4.3 | All become `in-progress`; later stories remain unchanged | YAML must retain every existing key and parse successfully |

</frozen-after-approval>

## Code Map

- `_bmad-output/initiative-platform/archive-v6/epics.md` -- authoritative Epic 4 story definitions; add 4.0 and narrow 4.1 without renumbering later stories.
- `_bmad-output/initiative-platform/implementation-readiness/implementation-readiness.md:48` -- C-15 source finding; leave historical finding intact and record its disposition in the story artifacts.
- `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` -- add the 4.0 key and activate Epic 4 plus 4.0–4.3.
- `_bmad-output/initiative-platform/archive-v6/epic-4-context.md` -- compiled context; align the story list and dependency wording with the split.
- `_bmad-output/implementation-artifacts/4-0-*.md` through `4-3-*.md` -- new implementation stories with actionable tasks, hard gates, evidence requirements, and current observations.
- `_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md` -- sanitized baseline from read-only Kubernetes and external negative probes.
- `references/Hexalith.Memories/docs/operations/backup-restore.md` and `tools/verify-backup-recovery.py` -- reuse the module-owned Redis/FalkorDB backup and verification contracts; do not invent a competing recovery test.

## Tasks & Acceptance

**Execution:**
- [x] `_bmad-output/initiative-platform/archive-v6/epics.md` -- split backup proofs into Story 4.0 and make Story 4.1 consume its completion evidence.
- [x] `_bmad-output/initiative-platform/archive-v6/sprint-status.yaml` and `../../../archive-v6/epic-4-context.md` -- add and activate the urgent track consistently.
- [x] `_bmad-output/implementation-artifacts/4-0-*.md` through `4-3-*.md` -- create implementation-ready story artifacts grounded in the live inventory and upstream constraints.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/initial-cluster-inventory.md` -- record the sanitized 2026-09-28 baseline and explicit blockers.

**Acceptance Criteria:**
- Given C-15, when Epic 4 is read, then backup/restore proof is an independent Story 4.0 and Story 4.1 cannot execute the upgrade until 4.0 is done.
- Given the sprint tracker, when parsed, then Epic 4 and Stories 4.0–4.3 are `in-progress`, their keys exactly match their story artifacts, and all unrelated statuses are unchanged.
- Given the story files, when an operator begins work, then each names concrete resources, ordered gates, evidence outputs, stop conditions, and the dependencies that require external infrastructure or an Administrator decision.
- Given the discovery evidence, when reviewed, then it records Kubernetes v1.34.9, zero CloudNativePG backup resources, node-local OpenBao snapshots, absent CSI snapshot APIs, public admin surfaces, anonymous Zot reads, and the privileged in-cluster runner without exposing credentials.

## Implementation Notes

- Added Story 4.0 as the sole owner of the Keycloak PostgreSQL, OpenBao and Memories off-node backup and isolated-restore proofs. Story 4.1 now validates its signed aggregate gate before any cluster mutation.
- Activated Epic 4 and Stories 4.0–4.3 without changing later story identities or unrelated sprint states.
- Captured read-only observations at `2026-09-28T12:51:19Z` from context `jpiquot@local`. No Secret objects or data were queried and no live resource was changed.
- The story artifacts distinguish completed discovery from open operational acceptance and name Administrator/infrastructure decisions, ordered tasks, evidence outputs and fail-closed stop conditions.

## Spec Change Log

- 2026-09-28: Implemented the approved urgent-track split, activation, story artifacts and sanitized initial inventory.

## Review Triage Log

| ID | Verdict | Evidence and route |
| --- | --- | --- |
| BH-01 | medium | `epics.md:2` does erase the completed workflow markers, but `git blame` attributes it to concurrent `/pushall` commit `63af0c72`, not this urgent-track implementation. Defer as pre-existing/concurrent work. |
| BH-02 | false | The opening worktree evidence showed five already-dirty submodules; `/pushall` subsequently recorded their existing checked-out commits plus FrontComposer in the parent repository. This implementation did not edit or move the protected submodule worktrees, so the claimed preservation violation does not occur. Reject. |
| BH-03 | false | No repository dispatcher consumes `depends_on`/`blocks`, and Story 4.14 has no implementation artifact yet. The authoritative Epic 4 prose already places Stories 4.0–4.3 before staging; there is no demonstrated metadata bypass to fix. Reject. |
| BH-04 | medium | `epics.md:611` still accepts staging on 1.34 after the EOL date while Story 4.1 requires the upgrade before staging. The conflicting AR-64 text predates the baseline and was not changed by this story. Defer for planning reconciliation. |
| BH-05 | medium | Story 4.0's singular `artifactSha256` does not explicitly bind every CNPG, WAL, Redis, FalkorDB and logical-export object. Patch the proof contract to bind a signed manifest and every object checksum. |
| BH-06 | medium | Story 4.0 requires second-operator validation but its evidence schema omits validator identity, time, result and signature. Patch the gate evidence contract. |
| BH-07 | high | The proof schema cannot demonstrate the required encryption, immutability, retention and off-node failure domain even though those properties gate a destructive upgrade. Patch the schema and Story 4.1 validation. |
| BH-08 | medium | `capturedAt` and evidence expiry do not prove the recovery point satisfies its approved RPO. Patch each proof with the data cutoff, approved RPO and compliance result. |
| BH-09 | high | New namespaces/storage alone do not prove restore isolation from live identity, network, DNS or credentials, and cleanup is not executed. Patch concrete negative-isolation checks and cleanup evidence. |
| BH-10 | medium | The Memories flow pauses intake but has no successful resume, backlog/in-flight reconciliation or post-resume health requirement. Patch the ordered workflow and evidence. |
| BH-11 | medium | Counts plus one Keycloak smoke test can miss row/content corruption. Patch non-secret source/restored integrity invariants or checksums. |
| BH-12 | high | Story 4.1 accepts an external-etcd snapshot and procedure without integrity verification or a current isolated-restore proof. Patch the mutation gate and evidence requirements. |
| BH-13 | high | External etcd alone does not cover kubeadm configuration, static-pod manifests or cluster PKI needed to reconstruct the sole control plane. Patch a protected node/control-plane recovery bundle and restore procedure. |
| BH-14 | high | Kubeadm planning does not establish compatibility for Calico, CoreDNS, kube-proxy, OpenEBS, containerd, webhooks, operators or removed APIs. Patch per-hop compatibility gates. |
| BH-15 | medium | Existing mounted PVC health can pass while dynamic provisioning is broken. Patch a disposable provision/mount/write/restart/read/delete storage test before accepting each hop. |
| BH-16 | medium | Story 4.2 permits KubeSphere removal, but its acceptance criterion unconditionally requires console usability. Patch the criterion to accept either proven absence with CLI administration or Administrator-only console access. |
| BH-17 | medium | A Zot authentication change can break publication writers, replication and administrative clients even though only readers are inventoried. Patch least-privilege write/replication inventory and regression checks. |
| BH-18 | high | A retained set sourced only from approved release records can omit live/rollback images and multi-architecture child manifests. Patch reachability from current workloads, rollback targets and manifest lists. |
| BH-19 | low | A real GC run that deletes nothing does not violate the story's safety goal when the disposable-repository rehearsal already proves deletion behavior; requiring sacrificial live-registry content adds operational risk for negligible benefit. Reject. |
| EC-01 | high | A same-name CNPG cluster can be recreated between inventory and backup; without rechecking the UID the proof can bind the wrong incarnation. Patch source-UID validation at backup creation and proof signing. |
| EC-02 | medium | OpenBao verification names source inventory but never requires a snapshot-bound source UID, raft index and canary/count capture. Patch the capture and comparison evidence. |
| EC-03 | high | Restore targets holding production data can remain after proof completion because only a cleanup owner is named. Patch destruction, residual-storage checks and signed cleanup completion. |
| EC-04 | high | Partial quiescence, cordon or drain is not an explicit stop condition before kubeadm runs. Patch terminal-success evidence and abort behavior for every pre-mutation operation. |
| EC-05 | medium | Story 4.2 records ingress UIDs/config digests but never rechecks them before mutation, allowing stale plans to overwrite concurrent changes. Patch optimistic-concurrency validation. |
| EC-06 | medium | A credential proof can be satisfied from a local image cache without Zot authentication. Patch forced uncached pulls correlated with registry audit evidence. |
| EC-07 | medium | A consumer added after inventory can lose pulls at anonymous-read cutover. Patch a change freeze or immediate pre-cutover re-inventory and proof. |
| EC-08 | high | Registry writes between retained-set signing and GC can strand or delete new/in-flight content. Patch a write lock or generation-bound atomic snapshot. |
| EC-09 | high | A recreated/reconfigured runner deployment can be revoked or deleted using stale source evidence. Patch UID/config revalidation before credential revocation and deletion. |
| EC-10 | high | Deleting a runner PVC can leave credential-bearing cache data on a retained PV. Patch reclaim-policy inspection, secure erasure and residual PV/storage evidence. |
| EC-11 | medium | Denying only the named endpoint/CIDRs can leave aliases, proxies or another address family reachable. Patch complete endpoint enumeration and per-family negative probes. |
| EC-12 | medium | The concurrent AR-28 edit promises end-of-job credential cleanup without an abnormal-termination revoker or lease guarantee, which can retain recovery authority after a crashed job. Defer because the edit is unrelated to this story. |
| EC-13 | medium | The concurrent AR-32 tier list leaves RBAC, ServiceAccounts, CRDs, PDBs and admission objects unclassified despite requiring every object to have one tier. Defer because the edit is unrelated to this story. |
| EC-14 | false | AR-35 and FR-8 already define Administrator/deputy-started in-place recovery and deliberately exclude empty/degraded or named-recovery attempts from automatic rollback; absence of an automatic rollback generation is the accepted mode, not an unhandled path. Reject. |
| EC-15 | medium | This independently confirms BH-01: `stepsCompleted: []` can make a completed epic plan appear unvalidated, but commit provenance shows the change came from concurrent `/pushall` work. Defer with BH-01. |
| VG-01 | medium | The verification-gap reviewer demonstrated that Tenants canonical URLs can fall through to `FcModuleLandingPage` while direct-render and alias tests still pass. The change lives inside the concurrently advanced Tenants submodule, not this story. Defer a router-level regression test. |

## Design Notes

Story 4.0 avoids renumbering 25 existing Epic 4 stories and preserves the user’s reference to Stories 4.1–4.3. The split changes ownership, not safety: backup work starts independently, while the disruptive upgrade remains gated.

The live cluster is a single control-plane/worker node at v1.34.9 with external etcd configured at `192.168.1.30:2379`. Current supported Kubernetes branches are 1.35–1.37; kubeadm minor versions must be traversed sequentially. The target patch is therefore resolved and recorded immediately before the maintenance window rather than frozen in this planning change.

## Verification

**Commands:**
- `python3 -c "import yaml; yaml.safe_load(open('_bmad-output/initiative-platform/archive-v6/sprint-status.yaml'))"` -- sprint status parses.
- `rg '^### Story 4\.(0|1|2|3):' _bmad-output/initiative-platform/archive-v6/epics.md` -- exactly the activated stories are present with stable identifiers.
- `rg '^status:|^route:' _bmad-output/implementation-artifacts/{4-0-*,4-1-*,4-2-*,4-3-*}.md` -- story files have valid workflow states.
- `git diff --check` -- changed text has no whitespace errors.

