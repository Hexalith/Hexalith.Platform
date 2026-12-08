# Story 4.28 Historical & AC10 Artifact Disposition Procedure

**Unsigned reference procedure. Grants no operational or acceptance authority.**

This procedure defines the Administrator-signed disposition required to reconcile four offline evidence gaps documented in the [closeout evidence review](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-evidence-review.md) and [management image content reconciliation](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/management-image-archive-reconciliation.md):

1. **Historical Stage P2 launch timing and input mismatch:** The P2 launch receipt (`s428-stage-p2-vm-20261206/launch-result.json`) reports `2026-12-06T12:03:18Z`, before the committed P2 decision window opens at `12:32:54Z`. The reconstructed earlier decision (`0d5e0b4f…`) covers the launch timestamp but bound different `user-data`, and its signature bytes were not recovered.
2. **Historical Stage P8 runner post-start edit:** The passing P8 execution receipt (`s428-stage-p8-backup-restore-20261206/result.json`) was produced by checkout runner bytes (`0bf7bca4…`) edited after the P8 attempt started, whereas the committed P8 signature binds the recovered earlier runner bytes (`ba833669…`).
3. **AC10 extra management images:** Five P4 receipt-only system images (`rancher/fleet`, `rancher/fleet-agent`, `rancher/rancher-webhook`, `rancher/system-upgrade-controller`, `rancher/turtles`) and `rancher/cluster-api-controller` (observed at config-level ID only, with 1 High, 3 Medium, and 1 Unknown findings in its local scan) have verified content-to-scan bindings in `management-image-archive-reconciliation.json` but lack pre-use approval and bound scanner/database identities.
4. **AC10 deployed P6 workload webhook OCI index (`p6WorkloadWebhookDisposition`):** The deployed workload-cluster webhook OCI index (`rancher/rancher-webhook@sha256:260378e7…`, mapped to P4 scanned amd64 subject `rancher/rancher-webhook@sha256:12a2fd19…`, `approval: "not-established"`) must be separately bound with its historical pre-use omission assessment and forward digest-bound disposition.

## Fail-closed rules

- **No backdating:** An after-the-fact disposition cannot claim that a historical execution or AC10 pre-use gate passed before it ran, and `decidedAtUtc` must not precede Stage P8 completion (`2026-12-06T17:22:31Z`) or the bound management-inventory capture completion (`2026-12-07T01:03:38.077976Z`). Every entry records the historical omission separately from the forward disposition.
- **No blanket or tag-only waivers:** Every one of the six extra images and the deployed P6 workload webhook index must bind its exact committed digests and committed severity counts (`s428-stage-p4-install-20261206/result.json` for the five P4 images and P6 webhook; `0 critical / 1 high / 3 medium / 0 low / 1 unknown` for `rancher/cluster-api-controller`), plus explicit forward scanner image digest, vulnerability DB update timestamp (`<= decidedAtUtc`), provenance basis, mitigation, expiry timestamp (`> decidedAtUtc`), and sole Administrator owner (`jpiquot@itaneo.com`).
- **Branch consistency:** Recovering a contemporaneous P2 signature requires both `contemporaneousDecisionSha256` (distinct from `0d5e0b4f…` and the committed post-launch P2 decision) and `contemporaneousSignatureSha256` (distinct from the committed P2 signature); `require-remediation-before-closeout` requires at least one item in `successorProofRequired`. Selecting `require-full-p8-rerun` requires `creditsArchiveVerificationOnly: false`, and `recovered-signed-amendment` requires both `signedAmendmentSha256` (distinct from the committed P8 decision, receipt, and runner digests) and `signedAmendmentSignatureSha256` (distinct from the committed P8 signature). Claiming `preUseApprovalEstablished: true` on any AC10 extra image or the P6 workload webhook requires both `contemporaneousApprovalSha256` and a distinct detached `contemporaneousApprovalSignatureSha256`, and rejects known non-covering committed Stage P3/P4/P6 decision, ledger, signature, receipt, procedure, reconciliation, archive, SBOM, and scan digests. For `rancher/cluster-api-controller`, `resolved-via-runtime-manifest` requires `resolvedRuntimeManifestDigest` (`sha256:<64-hex>`) distinct from the bare config `runtimeImageId` (`sha256:1306f147…`), and `replace-before-closeout` must match between `action` and `runtimeManifestResolution`.
- **Running restore stays mandatory:** Dispositioning the historical P8 runner gap never substitutes for a running isolated K3s and Rancher restore under AC7–8 (`runningIsolatedRestoreStillRequired: true`).
- **Owner-only custody outside Git & no gate release:** `template --output` refuses paths inside the Git checkout or symlinks and writes mode `0600`. Signing this disposition releases neither live operations nor Story 4.28 acceptance, restored-manager reconnection, Story 4.14 staging, or G1.

## Offline preparation and verification commands

Generate an unsigned disposition template bound to the current committed repository hashes (outside Git, in owner-only custody):

```bash
python3 -B eng/cluster-management/rancher_closeout_disposition.py template \
  --output /path/to/owner-custody/s428-closeout-disposition.json
```

After the Administrator completes every historical and forward disposition field, validate the unsigned JSON offline:

```bash
python3 -B eng/cluster-management/rancher_closeout_disposition.py check \
  --input /path/to/owner-custody/s428-closeout-disposition.json
```

After the Administrator signs the canonical file with the pinned SSH key (`SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk`) under namespace `hexalith-rancher-closeout-disposition`, verify both schema/digest integrity and the detached signature offline:

```bash
python3 -B eng/cluster-management/rancher_closeout_disposition.py verify \
  --input /path/to/owner-custody/s428-closeout-disposition.json \
  --signature /path/to/owner-custody/s428-closeout-disposition.json.sig
```
