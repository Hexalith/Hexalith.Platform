# Story 4.28 Pinned Successor Operational Restore & Upgrade Qualification Procedure

**Unsigned reference procedure. Grants no operational, reconnection, staging, or acceptance authority.**

This document pins the executable offline schema, digest, and signature contracts for [RANCHER-RECOVERY.md §4](RANCHER-RECOVERY.md#4-successor-procedure-and-evidence-to-bind):

1. **Running Isolated Operational Restore Qualification (`hexalith-rancher-running-restore`, AC7–9):**
   Qualifies both recovery paths (native K3s SQLite/config/PKI/token/OS-disk boot AND clean isolated Rancher Backup Operator application restore) on separate isolated target states, proves bidirectional network fencing before and after boot, verifies off-site Administrator-signed authority lineage under simulated source loss (and replays the signed ledger directory directly via [`authority_lineage.py`](authority_lineage.py) when `--ledger-dir` is supplied), exercises paired positive control and explicit HTTP `401`/`403` service-level refusal for stale manager, stale agent, and post-cut revoked credentials on the isolated target, verifies representative direct native workload maintenance while Rancher is unreachable, and leaves the restored target disconnected (`reconnected: false`).
2. **Pinned Successor Upgrade Qualification (`hexalith-rancher-upgrade-plan`, AC9–10):**
   Binds the exact deployed §1 source tuple and every strictly ascending candidate transition above `v2.16.0` (OS, K3s, Rancher Community edition, license, Backup Operator, Backup CRD, Helm, artifact bundle, rendered manifests, realized image ledger, and command/tool digests), requires separate hosting and generic downstream import support verification within the 24 hours preceding `decidedAtUtc`, binds pre-change recovery point digests, reopens the AC10 SBOM/vulnerability gate for every rendered and realized image, requires fenced rehearsal prior to any live window, and forbids automatic downgrade, automatic reconnection, or unattended downstream upgrades.

## Fail-closed invariants enforced by `rancher_successor_qualification.py`

- **Cryptographically verified source baseline pinning:** Before accepting any record, `pinned_source_baseline()` verifies the detached SSH signatures on Stage P3 (`hexalith-stage-p3-artifacts`) and Stage P4 (`hexalith-stage-p4-install`) decisions and cross-checks the Stage P3 `artifact-ledger.json` SHA-256 against both signed decisions.
- **No archive-only or synthetic-lab substitution:** Restore qualification refuses `targetKind: archive-container-only`, requires distinct target identities and per-phase receipt SHA-256 digests, enforces `revivedUserLocalTokenCount == 0` and `keycloakOidcSoleAdminVerified: true`, refuses counting SQLite-inherited objects as Backup Operator application-restore proof, refuses treating boundary drops or timeouts as credential revocation proof, refuses health-read-only native continuity claims, and requires finite separate timings for native restore, application restore, and authority reconciliation.
- **Direct authority-lineage ledger replay:** Passing `--ledger-dir /path/to/offsite-ledger` to `restore-check` or `restore-verify` invokes `authority_lineage.verify_and_reconcile_ledger()` directly and verifies that the signed chain, off-site head SHA-256, `fencedPendingReconnectionApproval`, `deputyPresent: false`, and `postCutRevocationsApplied` match the qualification record.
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
