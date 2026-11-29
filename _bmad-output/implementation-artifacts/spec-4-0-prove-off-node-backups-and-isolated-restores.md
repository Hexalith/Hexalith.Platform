---
title: 'Refresh Story 4.0 off-node backups and isolated restores'
type: 'chore'
created: '2026-11-29'
status: 'in-progress'
route: 'dispatch'
review_loop_iteration: 0
baseline_commit: '1453709fd54f6a7f8e050caa747649f2229f21bd'
context:
  - '{project-root}/_bmad-output/implementation-artifacts/epic-4-context.md'
  - '{project-root}/_bmad-output/implementation-artifacts/4-0-prove-off-node-backups-and-isolated-restores.md'
---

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
- [ ] `~/hexalith-recovery-evidence/4-0/runtime/` -- Stage checksum-verified `kubectl` v1.34.12, `age` v1.3.2, and a `uv` Python venv with `boto3` -- Replaces absent host runtime paths.
- [ ] `~/hexalith-recovery-evidence/4-0/tools-complete-v4/` -- Build pragmatic checksummed toolset from `final-run-tools/` + `access-telemetry-postgresql` capture/restore/validate contract, fixing `memories/census.json` and OpenBao `abortedAttempt` assumptions, and run offline self-test/schema tests -- Satisfies `retire.py:443-558` without Nov-1 bloat.
- [ ] Cluster (`recovery-4-0-{kc,bao}`, `cnpg-system/cnpg-controller-manager`) -- Delete held restore namespaces, verify 4 PVs and temporary OpenBao seal key absent, and restore `WATCH_NAMESPACE=keycloak,cnpg-system` -- Clears stale 28-day residuals.
- [ ] `~/hexalith-recovery-evidence/4-0/<new-rid>/` -- Run fresh Story 4.0 cycle: sign policy -> Keycloak, OpenBao, and Memories (Redis + FalkorDB + `access-telemetry-postgresql`) captures & isolated restores -> Memories resume -> cleanup + sign -> manifest & 3 proofs + sign -> gate + sign -> M1/M2 + validator-only `validate` (`dryRun: false`) + sign -- Produces fresh unexpired 4.27/4.1 gate.
- [ ] `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/<new-rid>/` & `4-0-prove-off-node-backups-and-isolated-restores.md` -- Commit sanitized summary, hash ledger, and proof projections (zero secrets) and update status notes -- Auditable repository evidence.

**Acceptance Criteria:**
- Given `runtime/` and `tools-complete-v4/`, when checksums and offline tests run, then all pass with zero live mutations.
- Given held-target cleanup, when checked, then `recovery-4-0-{kc,bao}` and their 4 PVs are absent and CNPG `WATCH_NAMESPACE` is `keycloak,cnpg-system`.
- Given the completed `<new-rid>` bundle, when validated against `eng/cluster-management/retire.py` (`validate_backup` + `validate_memories_telemetry`) and `prepare.py`, then all 8 signed records pass with 0 fail/skip, `dryRun: false`, matching off-node readbacks, and expiry within 24 h.

## Implementation Notes

## Spec Change Log

## Review Triage Log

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
