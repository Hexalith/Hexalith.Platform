# Story 4.1 preparation and maintenance handoff

The [story](../../_bmad-output/implementation-artifacts/4-1-upgrade-the-cluster-off-kubernetes-1-34-after-verified-backu.md) governs this procedure. The local tool creates an owner-only attempt under `~/hexalith-upgrade-evidence/evidence/epic-4/4-1/<attempt-id>/`. It reads local files, inventories checksums and signature files, and writes sanitized, checksummed records. The Hop 2 mode verifies the two historical closeout signatures with the pinned Administrator key. The mutation gate stays closed. Records marked `not-run` reserve filenames for the operational proofs.

```bash
python3 eng/kubernetes-upgrade/prepare.py --operator 'Codex (preparation only)'
```

Use `--backup-bundle /absolute/path/to/final-bundle` only to inventory a selected local bundle. A rehearsal is not a final recovery proof. A successful preparation command means files were created; it never means the upgrade is authorized. Preserve each attempt rather than overwrite it. The tool refuses evidence output inside the repository or selected recovery bundle. The committed summary may include the attempt ID and digests; full logs and recovery material must be encrypted and access controlled outside Git.

## Immutable preparation source archive

Each preparation attempt atomically stages and verifies an owner-only (`0600`), deterministic, uncompressed (`ZIP_STORED`, epoch `1980-01-01T00:00:00Z`) archive named `preparation-sources.zip` containing the exact single-read source bytes consumed by `prepare.py` under `project/<posix-path>` (13 sources in standard two-hop mode; 14 sources in Hop 2-only mode, excluding `target-review.json` and including `MAINTENANCE-V3.md` and `verify_prerequisites.py`). `attempt.json` and every `hop-gate-<from>-to-<to>.json` bind `sourceArchive`, `sourceArchiveSha256`, and `sourceArchiveMembers` (1-to-1 with `evidenceHashes`), lineage entries record their `archiveMember`, and `SHA256SUMS` covers all `*.json` records plus `preparation-sources.zip`. `verify_source_archive(directory)` provides a read-only audit check of the archive headers, member digests/lengths, `SHA256SUMS`, and record bindings even if local working-tree sources are later modified or deleted. Private `--backup-bundle` records and `.sig` files are read once for sanitized metadata inspection and are never copied into `preparation-sources.zip`. Retaining consumed source bytes enables operational audit reproduction only; it confers no signing, approval, or mutation authority (`gateState: "closed"`, `signed: false`, `mutationAuthorized: false`).

The [2026-10-22 checkpoint](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261022t175352z-prerequisite-check/summary.md) independently authenticates all eight retained recovery signatures/bindings but finds their signed-policy deadline expired on October 15. Story 4.27 remains in progress. Its unsigned preparation leaves both hops closed; it records no current live health or operational acceptance. Follow its restart prerequisites before attempting a hop.

The [2026-10-23 local preparation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261023t065418z-local-preparation/summary.md)
adds concrete per-hop collection requirements and verifies all 44 local safety
tests plus the same eight retained signatures/bindings. All freshness checks
still fail; no upstream publication, provider or cluster observation was refreshed.

The [recovery/preflight preparation continuation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261023t085443z-recovery-preflight-preparation/summary.md)
fills the remaining empty collection requirements for live preflight, external-etcd
snapshot/isolated restore and node recovery. It also names all pre-uncordon checks
and includes the runner in final workload outcomes. All 44 local tests pass;
the new private records remain unsigned, pending and closed. Retained signature
authentication and remote readback were not repeated in this continuation.

The [2026-10-31 per-hop transition preparation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261031t222850z-per-hop-transition-preparation/summary.md)
separates each hop's terminal transitions and before/after storage evidence.
All 46 local tests pass. Its 16 private records remain unsigned and closed;
historical maintenance and all eight retained signed recovery records/signatures
are unchanged. No operational proof, cryptographic acceptance or remote readback
was refreshed, and every actual upgrade task remains incomplete.

The [2026-11-30 post-retirement preparation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t164500z-post-retirement-preparation/summary.md)
adds the read-only cryptographic prerequisite verifier (`verify_prerequisites.py`)
and the proposed two-hop post-retirement successor procedure ([MAINTENANCE-V2.md](MAINTENANCE-V2.md)),
preserving historical [MAINTENANCE.md](MAINTENANCE.md) byte-for-byte. It verifies
Story 4.27's 8/8 `hexalith-retirement` signatures and post-retirement etcd/node
recovery handoff (earliest overall postflight expiry `2026-12-01T16:00:00Z`;
etcd/node recovery artifacts valid through `2026-12-01T16:21:00Z`), confirms Story 4.0 run
`20261129t163256z` is expired past `2026-11-30T16:33:07Z`, refreshes upstream
targets to `v1.35.11` / `v1.36.7`, clears Hop 1 component compatibility, and flags
Calico (`v3.31.3`) and Velero (`v1.18.1`) upgrade blockers for Hop 2 (`1.36`).
At that checkpoint both hop gates were closed and unsigned.

The [signed Hop 1 closeout](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t1740z-hop1/summary.md)
records `node1` Ready and schedulable on `v1.35.11`, 30 preserved workload PVC
bindings, and passing post-upgrade workload checks. The hop used Story 4.0
recovery run `20261130t174204z`. Its signed gate and recovery record apply to
Hop 1. The selected `1.36.x` target is still pending.

## Verify retained prerequisite evidence

The default `--story40-bundle` points to the historical preparation checkpoint.
Select the recovery bundle for the attempt under review. The Administrator
approved the exact V2 bytes with a detached signature, so pass its signature
and the `hexalith-upgrade` trust file together. This example audits the retained
Hop 1 inputs at the timestamp of the signed gate.

```bash
hop1_evidence="$HOME/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261130t1740z-hop1"
python3 -B eng/kubernetes-upgrade/verify_prerequisites.py \
  --story40-bundle "$HOME/hexalith-recovery-evidence/4-0/20261130t174204z" \
  --procedure-signature "$hop1_evidence/MAINTENANCE-V2.md.sig" \
  --procedure-trust "$hop1_evidence/allowed_signers" \
  --now 2026-11-30T18:29:13Z
```

Use the wall clock for a new prerequisite evaluation. This verifier checks
local signatures, bindings, freshness, and the supplied component inventory.
It passes only the namespace-scoped entries for the pinned Administrator key
to OpenSSH and verifies the same signature bytes it hashes for the receipt.
Its report always has `gateState: closed` and `mutationAuthorized: false`.
Check the operational attempt's signed gate and closeout for execution state.

## Hop 2 preparation

Create a dedicated attempt for the remaining hop using the retained signed
closeout and the patch selected for qualification.

```bash
hop1_evidence="$HOME/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261130t1740z-hop1"
python3 -B eng/kubernetes-upgrade/prepare.py --operator 'Preparation operator' \
  --hop1-closeout "$hop1_evidence" \
  --procedure-trust "$hop1_evidence/allowed_signers" \
  --candidate-target v1.36.7
```

The attempt records the authenticated prior result and workload closeout
digests as lineage and hashes the candidate [V3 procedure](MAINTENANCE-V3.md).
Use the attempt ID to collect the fresh inputs in V3's qualification steps.
The supplied patch remains a candidate until it is refreshed and approved
for the exact hop. The tool reserves only the `1.35 → 1.36` gate, transition
and outcome records for this attempt.

- [2026-11-30 Hop 2 qualification](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/summary.md) confirms the live `v1.35.11` source and selects `v1.36.7` for the next window. It records the exact package and image identities, isolated Calico, Velero and OpenEBS evidence, the draft add-on approval and the fresh proof plan.
- [Isolated qualification follow-up](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t2020z-hop2-rehearsal/summary.md) records the dedicated Scaleway bucket, versioned provider checks and Velero cross-version CRD and restore evidence.
- [Calico topology rehearsal](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t2040z-calico-topology/summary.md) records both exact Kubernetes patches with IPIP/BGP and IPVS, the source Typha hold and continuity samples, and the offline render against the production Helm values.
- [Production signing preparation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t2050z-production-signing-preparation/summary.md) records the Velero candidate render and the exact manifest, baseline and recovery inputs each add-on decision needs.
- [Add-on approval drafts](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261130t2106z-addon-approval/summary.md) propose December 2 windows of 19:00–20:15 UTC for Calico and 20:15–21:30 UTC for Velero, conditional on Calico passing postflight. The drafts are unsigned. The retained metadata census found 177 Kopia uploads and zero retained Restic repository versions. Recheck that disposition at the approved Velero preflight.
- The Calico candidate has conditional Administrator approval for the December 2 slot. Before production execution, replay the exact digest-pinned and externally managed CRD layout in isolation with the agreed failure recovery. The slot also requires verified host access to `node1`, fresh recovery evidence, scheduling clearance and live preflight. The retained host access attempt recorded public-key authentication rejection. [Calico production approval packet](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261201t0515z-calico-production-approval/summary.md)
- [MAINTENANCE-V3.md](MAINTENANCE-V3.md) is the unsigned procedure draft for
  `1.35 → 1.36`. It binds the historical and V2 procedures, the accepted
  retirement result, and the signed Hop 1 result and workload closeout.
- Apply the separately approved Calico and Velero changes on Kubernetes 1.35
  and record their postflight. The isolated OpenEBS LocalPV 4.4.0 results support
  the proposed retain decision. Record the approved disposition and repeat the
  target API, add-on, admission, and storage checks on the resulting inventory.
- Bind a newly approved procedure to the refreshed inventory. Preserve the signed
  V2 bytes and include the first-hop recovery findings in the new approval.
  During the cordoned checks, wait for the Typha endpoints before testing CoreDNS
  service connectivity and compare the explicit kubeadm DNS image tag with the
  target plan. During restoration, submit Dapr Sentry before waiting on Placement
  readiness and bring the isolated workload identity provider up before its
  dependents. Require every terminal health check after these dependencies are up.
- Collect fresh post-Hop-1 Story 4.0 backups and restore proofs, independent
  immutable readback, external-etcd and node recovery, live target preflight,
  and storage and workload proofs. Obtain a separate signed `1.35 → 1.36` gate
  before quiescing workloads. Sign the overall upgrade result after the selected
  target and workload outcomes are verified.

For a Hop 2 readiness receipt, supply `--hop1-closeout "$hop1_evidence"`
and `--procedure-trust "$hop1_evidence/allowed_signers"`. Supply the fresh
component inventory with `--components` and the fresh Story 4.0 bundle with
`--story40-bundle` when available. Check `hop2BlockingReasons` for current
prerequisites. The verifier checks the original Story 4.27 signatures and
bindings at the signed retirement closeout time for historical acceptance.
The next hop still needs current private native access and fresh post-Hop-1
recovery evidence. For an approved V3, use `--hop2-procedure-signature` with
the Administrator detached signature covering the pinned `MAINTENANCE-V3.md`
bytes (or a successor runbook with `procedure_approved: true`).
The receipt stays closed even if all local verification checks pass.

## Hop 2 execution and closeout verification

The [2026-12-02 Hop 2 summary](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md) records the completed add-on upgrades (Calico `v3.32.4` / Tigera Operator `v1.42.8`, Velero `v1.19.0` / AWS plugin `v1.15.0`, OpenEBS LocalPV `4.6.0`), fresh Story 4.0 (`20261202t082339z`) and post-add-on etcd/node recovery, Hop 2 execution (`v1.35.11 → v1.36.7`, CoreDNS `v1.14.2`), and full non-destructive post-upgrade verification (`20261202t1310z-hop2-closeout`).

Verify the final signed closeout packet and signed sanitized summary against the pinned Administrator key before transitioning Story 4.1 to `done`:

```bash
hop1_evidence="$HOME/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261130t1740z-hop1"
hop2_evidence="$HOME/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261202t1310z-hop2"
hop2_closeout="$HOME/hexalith-upgrade-evidence/evidence/epic-4/4-1/20261202t1310z-hop2-closeout"
python3 -B eng/kubernetes-upgrade/verify_prerequisites.py \
  --story40-bundle "$HOME/hexalith-recovery-evidence/4-0/20261202t082339z" \
  --procedure-signature "$hop1_evidence/MAINTENANCE-V2.md.sig" \
  --procedure-trust "$hop2_evidence/allowed_signers" \
  --hop1-closeout "$hop1_evidence" \
  --hop2-procedure-signature "$hop2_evidence/MAINTENANCE-V3.md.sig" \
  --hop2-closeout "$hop2_closeout" \
  --summary _bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261202t1310z-hop2/summary.md \
  --components "$hop2_evidence/components.json"
```

`hop2CloseoutVerification.storyCompletionEligible` becomes `true` only when `minor-hop-1.35-to-1.36.json`, `post-upgrade-health.json`, `upgrade-result.json`, and the sanitized `summary.md` all carry valid Administrator `hexalith-upgrade` signatures and pass all lineage, version, PVC, and workload-outcome bindings.

## Retained two-hop preparation

The recorder reads `workloadHop.tag` and `workloadTarget.tag` from the
[2026-10-04 target review](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-26/20261004t095137z-target-review/target-review.json):
**1.34 → v1.35.9 → v1.36.5**. It requires exact sequential 1.35/1.36 patches,
hashes the same input bytes used for selection, and refuses missing or malformed
required sources before creating an attempt. This is dated selection lineage;
current support, security, Rancher import compatibility and execution identities
remain unvalidated and must be refreshed at each hop.

`attempt.json` now records both selected hops and target/procedure hashes. Each
hop has its own `hop-gate-<from>-to-<to>.json`,
`minor-hop-<from>-to-<to>.json`, `pre-upgrade-health-<from>-to-<to>.json`,
`post-upgrade-health-<from>-to-<to>.json`,
`dynamic-storage-proof-<from>-to-<to>-before-hop.json`, and
`dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`, an exact
dated target, closed gate, source hashes and fresh-prerequisite requirements.
Live source and actual resulting/final versions remain unknown. The second gate
additionally requires the accepted first-hop outcome and newly collected
recovery, preflight and approval after that outcome. These pending records
never approve an automatic chained upgrade.

The compatibility, pre/post workload-health and storage records include explicit
`collectionRequirements` scoped per hop (and per storage phase). Newly prepared
attempts emit only distinct hop-scoped health and hop/phase-scoped storage
filenames—never shared unsuffixed `pre-upgrade-health.json`,
`post-upgrade-health.json`, or `dynamic-storage-proof.json`—so second-hop or
post-hop evidence cannot overwrite retained first-hop or pre-hop evidence. Each
`hop-gate-<from>-to-<to>.json` binds its own
`pre-upgrade-health-<from>-to-<to>.json` and
`dynamic-storage-proof-<from>-to-<to>-before-hop.json`; each
`minor-hop-<from>-to-<to>.json` binds its own
`post-upgrade-health-<from>-to-<to>.json` and
`dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`.
`verify_source_archive(directory)` enforces these distinct per-hop bindings and
rejects shared legacy filenames in newly prepared attempts. Historical signed
closeouts retain their original committed filenames (including
`post-upgrade-health.json`). These records name the minimum component matrix,
concrete protected workloads, authenticated owner expectations, complete
API/schema/runtime coverage and provider cleanup. Additional installed
controllers, admission webhooks, workloads and dynamic StorageClasses still
require a fresh complete census.
Every per-hop accepted target and evidence hash starts null; selected dated patches
and collection instructions establish no live result. The transition record also
names terminal quiesce/cordon/drain and accountable stop/recovery evidence, leaving
the exact successor-procedure and recovery-decision hashes null until approved.
`maintenance-transition.json` reserves a separate `perHopTransitions` entry for
each minor hop, bound to that hop's signed gate and approved procedure. Each
`minor-hop` record references its own transition entry and leaves both record
and entry acceptance hashes null. Record ordered terminal quiesce/workflow,
cordon observation and drain evidence after the corresponding signed-open gate
and before that hop's control-plane upgrade. An already paused workload still
needs fresh approved paused-state evidence for the next hop.
Storage collection likewise separates `before-hop`
(`dynamic-storage-proof-<from>-to-<to>-before-hop.json`) and
`after-hop-before-uncordon`
(`dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`)
evidence for each hop. The gate references the before-hop proof; the hop outcome
references its own after-hop proof. All timestamps, accepted hashes and live
class censuses remain unknown, and provider cleanup remains unestablished. A
prior hop or phase cannot supply these proofs.
The preflight and recovery instructions require fresh per-hop identities, matching
snapshot/configuration bindings, independent immutable readback, isolated comparison
and signed cleanup. Each hop's pre-uncordon requirements remain `not-run` with
`uncordonAuthorized: false`; final component versions, runner and other workload
outcomes, discovered additional workloads and signed-summary evidence stay pending.

Both gates explicitly require accepted 4.27 signed retirement/preservation and
private native access, fresh post-retirement external-etcd/isolated-restore and
matching node/configuration recovery, current signed 4.0 validation/readback,
and an exact separately approved successor maintenance/outage procedure. The
successor stays blocked until accepted retirement and a fresh remaining
controller/admission/outage census. `MAINTENANCE.md` remains byte-for-byte
historical; its hash and the retirement runbook hash are retained as lineage.
Story status, passing declarations and signature-file presence validate none
of these gates. Read the [Timesheets staging handoff](../timesheets-deployment/staging-dependency-handoff.md)
for the current dependency order, command proposal and local receipt.

## Historical preparation

Actual delegated preparation is recorded in the [2026-10-01 recovery/preflight evidence](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261001t095344z-recovery-preparation/summary.md). SSH access, encrypted immutable node/etcd recovery with isolated tests, target kubeadm plans and both baseline StorageClass probes passed. The signed API/add-on result remains incomplete; no hop gate was opened. These operational proofs were collected separately from this local-only tool.

The [maintenance continuation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261001t114842z-maintenance-continuation/summary.md) records this conversation as incident channel and the Administrator's acknowledged incident/recovery/outage roles for the five protected services. The [latest window amendment](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-1/20261129t160215z-maintenance-window-amendment.json) starts the current window immediately, recorded at 2026-11-29 17:02:15 Europe/Paris (16:02:15 UTC), and runs through December 31, 2026. The exclusive end is 2027-01-01 00:00 Europe/Paris (`2026-12-31T23:00:00Z`). Earlier window records (including `20261007t144445z-maintenance-window-amendment.json`) remain historical. The [concrete maintenance/recovery proposal](MAINTENANCE.md) remains unapproved and is a historical SHA-bound proposal with the superseded end time; its additional workload outage scope and accountable stop/recovery decisions still need approval. The tested node bundle covers file/key recovery; complete OS reconstruction/replacement capacity is a disclosed conditional limitation, not a new requirement for this story.

The source remains v1.34.9 with all 16 running protected pods Ready and 17 unchanged Bound PVCs. Extended structural and isolated exact-v1.35.9 checks are partial: KubeSphere 4.2.1's documented support ends at 1.34 and a fresh fixture denies licensed writes. Forgejo's native consistency check reports five orphaned objects despite exit 0. Complete compatibility/admission clearance and authenticated workload expectations remain unresolved. New continuation records are local unsigned checksums; they do not replace the retained signed/off-node evidence or authorize a hop.

## Resolve before scheduling mutation

Record the Administrator's window, outage approval, incident channel, incident commander, rollback owner, operator and acknowledgements from every workload owner. The baseline source version is historical; record the live source version and requalify the retained 1.34 → 1.35 → 1.36 selection. Each hop requires fresh current target identities and its own signed-open gate; preparation requests no operational execution.

The [release page](https://kubernetes.io/releases/) checked on 2026-10-01 lists supported branches 1.35–1.37 and Kubernetes 1.34 end of life on 2026-10-27. Resolve the current patch again at window start. Record exact package versions, package SHA-256, signed repository metadata/source, kubeadm binary version and all control-plane/add-on image digests; do not install from an unbound wildcard version.

Use the target minor's instructions: [1.34 → 1.35](https://v1-35.docs.kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/), [1.35 → 1.36](https://v1-36.docs.kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/), or [1.36 → 1.37](https://kubernetes.io/docs/tasks/administer-cluster/kubeadm/kubeadm-upgrade/). Kubernetes requires sequential minor upgrades. The existing client v1.36.1 was outside skew for the baseline v1.34 server: choose a compatible client before collecting live evidence, and record [version-skew compliance](https://kubernetes.io/releases/version-skew-policy/) per hop.

Installing the target kubeadm package and changing repository/package state are mutations under this story. Do the initial live planning with the current kubeadm and, when needed, an approved standalone target-version binary without replacing installed packages. If planning requires installation first, stop and resolve that ordering with the Administrator; preparation cannot authorize a package change. Re-run the exact target kubeadm plan after authorized installation and stop on any failure. Never skip preflight errors.

Live node inspection found manually installed binaries and no dpkg Kubernetes/containerd packages or Kubernetes apt repository. The candidate hop uses exact upstream-checksummed binary identities. Replacing an installed binary is a gated mutation too; do not introduce an apt-based installation assumption. The standalone target plan succeeded from a temporary executable location after `/run` proved noexec, and both that temporary binary and capture directory were removed.

## Populate and sign the gate evidence

| Record | Required evidence before a hop |
| --- | --- |
| `attempt.json` | Operator, approver, window, incident/recovery owners, observed source version, selected sequential hops, evidence hashes and workload-owner acknowledgements. |
| `gate-validation.json` | Story 4.0 is `done`; direct Administrator signature verification of `backup-gate.json`, all three restore proofs and passing final `validation/validation.json` against the approved trust root; unexpired proof/gate timestamps and final validation age within the signed policy; immutable off-node object versions independently read back with matching checksums. Bind final validation to the exact backup-gate/manifest SHA-256, recovery ID and policy SHA-256, checking its signed `inputs` map, `gateSha256`, `evidenceManifestSha256`, `policySha256`, `recoveryId` and gate-binding results. Bind this new signed validation to the attempt ID. Missing, failed, stale, unsigned or differently bound final validation closes the gate even if sprint status is `done`. |
| `preflight.json` | Fresh API, node, kubeadm, kubelet, kubectl, runtime, CNI and kube-proxy versions; explicit skew result; exact supported target patch, release notes, repository/package/image identities; current-hop kubeadm plan/preflight exits, warnings and blocker decisions. |
| `external-etcd-recovery-point.json` | Owner-controlled health/member inventory for `192.168.1.30:2379`; fresh snapshot, integrity/status result, encrypted immutable off-node version and read-back checksum; signed source revision, key count/hash and approved non-secret canary digests. |
| `external-etcd-isolated-restore.json` | Distinct target/member identity, verified isolation from the source, successful restore/member health, source revision/key-count/hash/canary agreement, cleanup absence evidence and signature. |
| `node-recovery-bundle.json` | Encrypted off-node bundle covering kubeadm config, static manifests, PKI/certificates/keys, kubelet configuration and package/repository state. Record owner/mode-preserving per-file checksums, independent read-back digest, custody/access-control evidence and the tested node recovery procedure. Private contents never enter Git. |
| `api-addon-compatibility.json` | Live and desired API versions plus removed/deprecated-API scans; installed CRDs, admission webhooks and operators. Per-hop result for Calico/CNI, CoreDNS, kube-proxy, OpenEBS/CSI/storage, CloudNativePG, Dapr, Traefik, cert-manager and every other discovered add-on, with vendor-source evidence and no unresolved blocker. |
| `dynamic-storage-proof-<from>-to-<to>-before-hop.json` / `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json` | Distinct per-hop before-hop and cordoned after-hop storage proofs for every required dynamic StorageClass: unique disposable PVC/pod, provision completion, non-secret write/read comparison, deletion/cleanup and provider-volume absence. Record class/provisioner, PVC/PV UID and provider handle, timestamps and exits. Do not bind or replace a workload PVC or reuse proofs across hops or phases. |
| `pre-upgrade-health-<from>-to-<to>.json` | Distinct per-hop fresh readiness, data-service/native health, smoke checks, workload image versions/digests, PVC state and workload-owner expectation for every protected workload below. |
| `hop-gate-<from>-to-<to>.json` | New Administrator signature, attempt ID, exact source/target patch and hashes of all fresh prerequisite records, binding this hop's `pre-upgrade-health-<from>-to-<to>.json` and `dynamic-storage-proof-<from>-to-<to>-before-hop.json`. Revalidate proof expiry, etcd restore, node bundle, compatibility, storage probe, health, accountable owners and outage approval before every hop. |

Newly prepared attempts always emit per-hop reserved filenames (`pre-upgrade-health-<from>-to-<to>.json`, `post-upgrade-health-<from>-to-<to>.json`, `dynamic-storage-proof-<from>-to-<to>-before-hop.json`, and `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`) and never emit shared unsuffixed legacy filenames; historical signed closeouts retain their original committed filenames (including `post-upgrade-health.json`).

Do not include Secret values, kubeconfigs, certificates, key material, tokens, database rows or OpenBao values in the sanitized evidence. Raw workload specs/logs and etcd snapshots may contain credentials or tenant data; keep them in the approved encrypted store and commit projections/digests only.

External etcd is a separate recovery responsibility: kubeadm's local-etcd backup directory is empty for external etcd. Use the installed etcd version's tools and [restore instructions](https://etcd.io/docs/v3.6/op-guide/recovery/), never a live data directory. Snapshot restore changes cluster/member identity. The isolated rehearsal must preserve the snapshot revision for comparison; production recovery needs an approved decision on revision bump and watch-cache invalidation. Neither procedure is an improvised downgrade.

The storage probe is a cluster mutation even though disposable; execute it only within its explicitly approved preparation scope. Before the hop it must be fresh. After the hop, run it while the node is still cordoned with an approved scheduling method: a scheduler-managed pod selecting `node1` and tolerating its unschedulable taint must also satisfy the control-plane taints and storage topology. Check `WaitForFirstConsumer` binding; setting `nodeName` directly bypasses the scheduler and can prevent that binding. Record scheduling/binding and never uncordon merely to make a failed probe run. A `Retain` class needs an explicit provider-volume cleanup procedure; deleting the PVC alone is not proof of cleanup.

## Outage, hop and recovery sequence

1. Verify the signed-open per-hop gate immediately before the first package change or outage action. If any prerequisite is absent, stale, ambiguous or failed, stop. Preparation files and checksums do not authorize mutation.
2. Quiesce Keycloak, OpenBao, Memories and Forgejo through their approved owner procedures, including runner jobs and every tracked workflow. Record every workflow terminal and a successful quiesce in this hop's `maintenance-transition.json` entry, binding its own gate and approved procedure. The approved Memories backup playbook alone does not approve the other workloads' upgrade quiescence.
3. Cordon `node1` and observe `spec.unschedulable=true`. Drain to exit 0 with only named, approved static-pod/DaemonSet/local-data exceptions. A control-plane mirror pod or DaemonSet exception never excuses an untracked application. Do not automatically use force, bypass disruption budgets or delete local data. Record the exact command, exit and exceptions. Do not start kubeadm apply while quiesce, cordon or drain is pending, failed or ambiguous.
4. Follow the selected target minor's Kubernetes instructions: upgrade the control plane first, then kubelet/kubectl packages and restart only the required components. Capture exact command/tool versions, exit codes and resulting component versions in `minor-hop-<from>-to-<to>.json`. Preserve sanitized diagnostics on any failure; the recovery owner follows the approved control-plane/etcd/workload recovery procedure.
5. Before uncordoning, require API readiness, `node1` Ready, CNI/DNS/add-on/operator health, cleared API scan, healthy external etcd, valid skew and the fresh functional storage probe including cleanup recorded in `dynamic-storage-proof-<from>-to-<to>-after-hop-before-uncordon.json`. Any unhealthy protected workload also stops the next hop. If another hop is selected, repeat planning and the whole signed gate without skipping a minor; account for the still-paused workload state through its approved procedure.
6. Restore service through the owner procedures and verify the complete baseline workload set. Record pre/post comparisons and smoke/restore outcomes in `post-upgrade-health-<from>-to-<to>.json` (historical signed closeouts retain their original committed `post-upgrade-health.json` filename). Do not replace a PVC or attempt kubeadm downgrade.
7. Record actual server/node/kubeadm/kubelet/kubectl/runtime and workload versions, all hop records, workload/restore outcomes and remaining incidents in `upgrade-result.json`. The Administrator signs the result and sanitized summary. Only supported actual versions and every successful workload outcome permit completion.

## Protected workloads to compare before and after

| Workload | Required post-outage outcome |
| --- | --- |
| `keycloak/Cluster/keycloak-postgres` and Keycloak pods/deployment | Desired/ready instances and baseline database health; login/OIDC and representative realm/client/role smoke checks. |
| `openbao/StatefulSet/hexalith-keys` | Healthy raft peers, unsealed through the approved custodian workflow, approved read/write canary with no retained values. |
| `hexalith-memories/StatefulSet/redis-stack`, `StatefulSet/falkordb`, Memories deployments and `StatefulSet/access-telemetry-postgresql` | Persistence/native database health, API/MCP readiness and representative search checks; telemetry PostgreSQL readiness/health. Approved Story 4.0 recovery only if needed. |
| Forgejo workload and `forgejo-runner/Deployment/forgejo-runner` | Discover and record exact Forgejo namespace/kind and baseline UI/repository health; runner status and job expectation match baseline. |

The historical inventory does not establish today's resource versions, health, Forgejo workload identity, required StorageClass set or complete installed add-on inventory. Local-only preparation leaves those fields pending until actual live collection is authorized.

## Approved management migration ordering — 2026-10-01

The [approved correction](../../_bmad-output/initiative-platform/_history/sprint-change-proposal-2026-10-01/sprint-change-proposal-2026-10-01.md) introduces [qualification and retirement handoff](../cluster-management/README.md): 4.26 qualifies retirement, 4.27 retires KubeSphere, 4.1 clears its full gate and upgrades, then 4.28 qualifies private Rancher. Rancher installation is not an upgrade prerequisite.

`MAINTENANCE.md` and its SHA-256 identify the original proposal. The Administrator approved the exact `MAINTENANCE-V2.md` digest and full outage for Hop 1 after the post-retirement workload, controller, and admission census. The Hop 2 handoff above records the remaining approvals and proofs.
