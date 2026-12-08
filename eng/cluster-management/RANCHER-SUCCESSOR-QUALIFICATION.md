# Story 4.28 Pinned Successor Operational Restore & Upgrade Qualification Procedure

**Unsigned reference procedure. Grants no operational, reconnection, staging, or acceptance authority.**

This document pins the executable offline schema, digest, and signature contracts for [RANCHER-RECOVERY.md §4](RANCHER-RECOVERY.md#4-successor-procedure-and-evidence-to-bind):

1. **Running Isolated Operational Restore Qualification (`hexalith-rancher-running-restore`, AC7–9):**
   Qualifies both recovery paths (native K3s SQLite/config/PKI/token/OS-disk boot AND clean isolated Rancher Backup Operator application restore with pinned `k3sVersion`, `backupOperatorChartVersion`, and `backupCrdChartVersion`) on separate non-live isolated target states with distinct dual backup versions/ciphertexts sharing the bound `backupCutSeq`, proves bidirectional network fencing before and after boot, refuses live management/workload/IdP endpoints on isolated target identities, positive-control surfaces, and credential-denial surfaces, verifies off-site Administrator-signed authority lineage and `headTimestampUtc` freshness under simulated source loss (and requires `--ledger-dir` direct ledger replay via [`authority_lineage.py`](authority_lineage.py) for `restore-verify`, enforcing zero non-genesis active grants), exercises a paired positive control on the exact same isolated `serviceSurface` and explicit HTTP `401`/`403` service-level refusal for each of stale manager, stale agent, and post-cut revoked credentials, verifies representative direct native workload maintenance while Rancher is unreachable, requires six distinct per-phase receipt digests, and leaves the restored target disconnected (`reconnected: false`).
2. **Pinned Successor Upgrade Qualification (`hexalith-rancher-upgrade-plan`, AC9–10):**
   Binds the exact deployed §1 source tuple (including `Ubuntu Server 24.04.5 LTS amd64`), `stopAndForwardRecoveryProcedureSha256`, distinct pre-change recovery point digests, and every non-downgrading intermediate or final OS (`Ubuntu Server <major>.<minor>[.<point>] LTS amd64[ (YYYY-MM-DD patched)]` with any patch date bounded between Stage P8 baseline date and `decidedAtUtc`)/K3s/Rancher Community (`>= v2.16.0`, `license: Apache-2.0`)/aligned Backup Operator and Backup CRD charts/Helm transition where each step strictly advances at least one parsed component version or OS patch date (with artifact bundle, rendered manifests, realized image ledger, and command/tool digests), requires separate hosting support, generic downstream import support, and advisory/CVE verification within the 24 hours preceding `decidedAtUtc`, reopens the AC10 SBOM/vulnerability gate for every rendered and realized image, requires fenced rehearsal prior to any live window, and forbids automatic downgrade, automatic reconnection, or unattended downstream upgrades.

## Fail-closed invariants enforced by `rancher_successor_qualification.py`

- **Cryptographically verified source baseline pinning:** Before accepting any record, `pinned_source_baseline()` verifies the detached SSH signatures on Stage P3 (`hexalith-stage-p3-artifacts`) and Stage P4 (`hexalith-stage-p4-install`) decisions and cross-checks the Stage P3 `artifact-ledger.json` SHA-256 against both signed decisions.
- **No archive-only or synthetic-lab substitution:** Restore qualification refuses `targetKind: archive-container-only`, requires `phase1Fencing.targetIdentities` to exactly match the two distinct Phase 3 target identities (`nativeK3sRestore.targetIdentity` and `cleanRancherAppRestore.targetIdentity`), enforces six distinct per-phase receipt SHA-256 digests, refuses reusing committed non-covering Story 4.28 evidence digests in restore or upgrade fields, enforces anti-backdating against `max(Stage P8 completion, management-inventory capture)` (`2026-12-07T01:03:38.077976Z`, the earliest valid AC10 disposition instant), rejects non-finite JSON constants (`NaN`/`Infinity`), enforces `revivedUserLocalTokenCount == 0` and `keycloakOidcSoleAdminVerified: true`, refuses counting SQLite-inherited objects as Backup Operator application-restore proof, refuses treating boundary drops or timeouts as credential revocation proof, refuses health-read-only native continuity claims, and requires finite separate timings for native restore, application restore, and authority reconciliation.
- **Direct authority-lineage ledger replay:** `restore-verify` requires `--ledger-dir /path/to/offsite-ledger` (and `restore-check` supports it for pre-sign validation), invoking `authority_lineage.verify_and_reconcile_ledger()` directly and verifying that the signed chain, off-site head SHA-256, signed `head.json` ISO-8601 UTC timestamp (`headTimestampUtc` or Stage P8-compatible `recordedAtUtc`, which must match if both are present), `fencedPendingReconnectionApproval`, `deputyPresent: false`, zero non-genesis active grants, and unique `postCutRevocationsApplied` match the qualification record.
- **Owner-only custody outside Git & no gate release:** `restore-template` and `upgrade-template` refuse `--output` paths inside the Git checkout or containing symlinks and write mode `0600`. Neither procedure can release `restoredManagerReconnection`, `liveUpgradeWindow`, `story428Acceptance`, `staging414`, or `g1`.

## Offline preparation and verification commands

### Running isolated restore qualification

```bash
# 1. Generate unsigned template bound to committed signed P3/P4/runbook hashes (outside Git, mode 0600)
python3 -B eng/cluster-management/rancher_successor_qualification.py restore-template \
  --output /path/to/owner-custody/s428-running-restore-qual.json

# 2. Validate completed record offline (add --ledger-dir to replay the signed off-site authority ledger)
python3 -B eng/cluster-management/rancher_successor_qualification.py restore-check \
  --input /path/to/owner-custody/s428-running-restore-qual.json \
  --ledger-dir /path/to/owner-custody/offsite-authority-ledger

# 3. Verify Administrator detached SSH signature (namespace: hexalith-rancher-running-restore)
python3 -B eng/cluster-management/rancher_successor_qualification.py restore-verify \
  --input /path/to/owner-custody/s428-running-restore-qual.json \
  --signature /path/to/owner-custody/s428-running-restore-qual.json.sig \
  --ledger-dir /path/to/owner-custody/offsite-authority-ledger
```

### Pinned successor upgrade qualification

```bash
# 1. Generate unsigned upgrade transition template bound to the signed §1 deployed baseline (outside Git, mode 0600)
python3 -B eng/cluster-management/rancher_successor_qualification.py upgrade-template \
  --output /path/to/owner-custody/s428-upgrade-plan.json

# 2. Validate completed upgrade transition manifest offline
python3 -B eng/cluster-management/rancher_successor_qualification.py upgrade-check \
  --input /path/to/owner-custody/s428-upgrade-plan.json

# 3. Verify Administrator detached SSH signature (namespace: hexalith-rancher-upgrade-plan)
python3 -B eng/cluster-management/rancher_successor_qualification.py upgrade-verify \
  --input /path/to/owner-custody/s428-upgrade-plan.json \
  --signature /path/to/owner-custody/s428-upgrade-plan.json.sig
```
