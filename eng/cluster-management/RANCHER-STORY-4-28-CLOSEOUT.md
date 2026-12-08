# Story 4.28 Final Administrator Closeout Decision Procedure (AC9)

**Unsigned reference procedure. Grants no operational or acceptance authority until signed by the sole Administrator under namespace `hexalith-rancher-story-4-28-closeout`.**

This procedure governs the final Administrator **AC9** Story 4.28 closeout decision once all technical acceptance criteria (`AC1–8`, `AC10` deployed tuple, and `AC11–13`) are verified offline in [closeout-evidence-review.md](../../_bmad-output/implementation-artifacts/evidence/epic-4/4-28/closeout-evidence-review.md) and [`rancher_closeout_audit.py`](rancher_closeout_audit.py).

## Scope & fail-closed boundaries

1. **Exact evidence binding:** The signed `decision.json` cryptographically binds:
   - This procedure (`RANCHER-STORY-4-28-CLOSEOUT.md`) and every pinned operational/recovery/upgrade/qualification runbook (`RANCHER-RECOVERY.md`, `RANCHER-SUCCESSOR-QUALIFICATION.md`, `RANCHER-CLOSEOUT-DISPOSITION.md`, `RANCHER-PRESERVATION-CLOSEOUT-ATTEMPT.md`, `RANCHER-AUTH-OUTAGE-CLOSEOUT-ATTEMPT.md`, `RANCHER-RUNNING-RESTORE-ATTEMPT.md`, `RANCHER-STAGE-P4-INSTALL.md`, `RANCHER-STAGE-P8-BACKUP-RESTORE.md`).
   - Both committed predecessors (`4-1/20261202t1310z-hop2` and `4-27/s427-accept-20261130t1623z`) and all **18** prior signed Story 4.28 evidence folders (payload, detached `.sig`, `SHA256SUMS`, and `result.json` where present).
   - Every criterion outcome (`AC1–2`, `AC3,AC5–6`, `AC4,AC13`, `AC7–8`, `AC9`, `AC10`, `AC11–12`).
   - The exact deployed management profile, single-node/shared-host limits, sole Administrator ownership (`jpiquot@itaneo.com`, zero deputies), renewal/expiry dates (`2027-03-08T00:00:00Z` AC10 extra-image disposition; `2027-12-06` private TLS and named native admin certificates), and explicit handoff boundaries (Epic 8 owns integrated retention and RPO/RTO; Epic 9 owns recurring currency; native business-data and external-etcd backups remain independent of Rancher).
   - Separate measured initial timings: Stage P8 backup/inspection timings (`5s` Rancher app backup, `2s` native K3s backup, `1s` archive inspection only — explicitly not a running restore duration) and AC7–8 isolated running restore timings (`2.8s` native K3s restore, `83.05s` clean Rancher Backup Operator `Restore` CR + Rancher `v2.16.0`, `1.41s` off-site S3 authority reconciliation — explicitly not integrated Epic 8 RPO/RTO).
2. **Strict gate separation:** Signing this decision releases **Story 4.28 acceptance ONLY** (`releases.story428Acceptance: true`). It MUST keep all other gates strictly closed:
   - `releases.liveOperations: false`
   - `releases.restoredManagerReconnection: false`
   - `releases.staging414: false`
   - `releases.g1: false`
3. **Sole Administrator custody & monotonic timestamp:**
   - Must be signed by `jpiquot@itaneo.com` with pinned SSH key `SHA256:8XlNQvE3ucPf/e509wU4qtNgiyWA+TKmLei7F7+TCvk` under namespace `hexalith-rancher-story-4-28-closeout`.
   - `decidedAtUtc` must not precede the AC7–8 running restore completion timestamp (`2026-12-08T14:05:16.466941Z`).
   - `prepare --output` refuses paths inside the Git checkout, symlinks, and overwrites, writing mode `0600`.

## Offline preparation, check, and verification commands

Generate the unsigned final closeout payload outside Git:

```bash
python3 -B eng/cluster-management/rancher_story_428_closeout.py prepare \
  --output /path/to/owner-custody/s428-closeout-20261208/decision.json \
  --decision-id s428-closeout-20261208
```

Validate the unsigned payload offline before signing:

```bash
python3 -B eng/cluster-management/rancher_story_428_closeout.py check \
  --input /path/to/owner-custody/s428-closeout-20261208/decision.json
```

Sign with the pinned Administrator SSH key:

```bash
ssh-keygen -Y sign -f ~/.ssh/id_ed25519 \
  -n hexalith-rancher-story-4-28-closeout \
  /path/to/owner-custody/s428-closeout-20261208/decision.json
```

Verify both schema/digest integrity and the detached SSH signature offline:

```bash
python3 -B eng/cluster-management/rancher_story_428_closeout.py verify \
  --input /path/to/owner-custody/s428-closeout-20261208/decision.json \
  --signature /path/to/owner-custody/s428-closeout-20261208/decision.json.sig
```
