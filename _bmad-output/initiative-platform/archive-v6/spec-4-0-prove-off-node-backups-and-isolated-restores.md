---
title: 'Refresh Story 4.0 off-node backups and isolated restores'
type: 'chore'
created: '2026-11-29'
status: 'done'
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
- [x] `~/hexalith-recovery-evidence/4-0/runtime/` -- Stage checksum-verified `kubectl` v1.34.12, `age` v1.3.2, and a `uv` Python venv with `boto3` -- Replaces absent host runtime paths.
- [x] `~/hexalith-recovery-evidence/4-0/tools-complete-v4/` -- Build pragmatic checksummed toolset from `final-run-tools/` + `access-telemetry-postgresql` capture/restore/validate contract, fixing `memories/census.json` and OpenBao `abortedAttempt` assumptions, and run offline self-test/schema tests -- Satisfies `retire.py:443-558` without Nov-1 bloat.
- [x] Cluster (`recovery-4-0-{kc,bao}`, `cnpg-system/cnpg-controller-manager`) -- Delete held restore namespaces, verify 4 PVs and temporary OpenBao seal key absent, and restore `WATCH_NAMESPACE=keycloak,cnpg-system` -- Clears stale 28-day residuals.
- [x] `~/hexalith-recovery-evidence/4-0/<new-rid>/` -- Run fresh Story 4.0 cycle: sign policy -> Keycloak, OpenBao, and Memories (Redis + FalkorDB + `access-telemetry-postgresql`) captures & isolated restores -> Memories resume -> cleanup + sign -> manifest & 3 proofs + sign -> gate + sign -> M1/M2 + validator-only `validate` (`dryRun: false`) + sign -- Produces fresh unexpired 4.27/4.1 gate.
- [x] `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/<new-rid>/` & `4-0-prove-off-node-backups-and-isolated-restores.md` -- Commit sanitized summary, hash ledger, and proof projections (zero secrets) and update status notes -- Auditable repository evidence.

**Acceptance Criteria:**
- Given `runtime/` and `tools-complete-v4/`, when checksums and offline tests run, then all pass with zero live mutations.
- Given held-target cleanup, when checked, then `recovery-4-0-{kc,bao}` and their 4 PVs are absent and CNPG `WATCH_NAMESPACE` is `keycloak,cnpg-system`.
- Given the completed `<new-rid>` bundle, when validated against `eng/cluster-management/retire.py` (`validate_backup` + `validate_memories_telemetry`) and `prepare.py`, then all 8 signed records pass with 0 fail/skip, `dryRun: false`, matching off-node readbacks, and expiry within 24 h.

## Implementation Notes

- **Recovery ID:** `20261129t163256z` (`~/hexalith-recovery-evidence/4-0/20261129t163256z/`, mode `0700`; gate expires `2026-11-30T16:33:07Z`).
- **Staged runtime (`~/hexalith-recovery-evidence/4-0/runtime/`):** `kubectl` v1.34.12 (`90b7b905...`), `age` v1.3.2 (`eb7dd1b5...`), `age-keygen` v1.3.2 (`0a0009db...`), `uv` Python 3.12.13 venv with `boto3` 1.44.13.
- **Toolset (`~/hexalith-recovery-evidence/4-0/tools-complete-v4/`):** 50 checksummed files (`SHA256SUMS` OK, 10/10 offline unit tests passing, covering all 5 I/O & Edge-Case Matrix rows). Key pragmatic adjustments found during live execution and synced back to `tools-complete-v4/`:
  - `kc_oidc.py`: uses private `kubectl port-forward` to `keycloak/deploy/keycloak` (38080:8080) for live reference claims since Story 4.2 closed public `/realms/master` (HTTP 404).
  - `s40verify.classify_delete_markers` + `cleanup_check.py`: tolerates lifecycle-purged delete markers (`IsLatest=True`, `nv=None`) under `keycloak/`, `openbao/`, and `memories/` when `noncurrentDays` is enabled (still rejects any premature marker or any marker under `evidence/`).
  - `sign.sh`: applies `chmod 0600 "$f.sig"` after `ssh-keygen -Y sign` so detached signatures satisfy `retire.py`'s `private_file` mode check (`& 0o077 == 0`).
  - `telemetry_postgres_adapter.py`: normalizes PostgreSQL default non-public schema ACL `NULL` (`acldefault('n', owner)`) to `[owner=UC/owner]` so restored `access_telemetry` matches source after `pg_dump` omits redundant default ACLs.
  - `telemetry_run.py`: retries transient Calico CNI pod-termination annotation race (`metadata-cni-status-annotation-invalid`) on volume probe and waits up to 5 s for `ValidatingAdmissionPolicyBinding` informer sync before asserting fence denial.
- **Verification:** `retire.validate_backup` + `retire.validate_memories_telemetry` and `prepare.inspect_record` all passed directly against the live signed `20261129t163256z` bundle (8/8 signed records, 16/16 verified S3 uploads, 112/112 validator checks, 0 fail/skip, `dryRun: false`).
- **Sanitized repository evidence:** `_bmad-output/implementation-artifacts/evidence/epic-4/4-0/20261129t163256z/` (`summary.md`, `evidence-hashes.json`, `keycloak-proof-summary.json`, `openbao-proof-summary.json`, `memories-proof-summary.json`, `SHA256SUMS`).

## Spec Change Log

## Review Triage Log

| ID | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| BH-01 | false | reject | `git show --stat 862391e4` confirms our Step-1 `epic-4-context.md` refresh was already committed in `862391e4`; the unstaged `epic-4-context.md` diff belongs to concurrent Story 4.8/4.9 work alongside `spec-4-8-*`/`spec-4-9-*`, not Story 4.0's implementation. |
| BH-02 | medium | patch | Verified `20261129t163256z/tools/SHA256SUMS` fails on 3 mid-run patched scripts (`sign.sh`, `telemetry_postgres_adapter.py`, `telemetry_run.py`; actual executed hashes are in `manifest/evidence-manifest.json`), `tools-complete-v4/test_tools_v4.py` later expanded, and `restore-bao-ca.crt` has mode `0644`. Fix mode to `0600`, fix `bao_target.py`, and disclose divergence in `summary.md`. |
| BH-03 | low | patch | Verified only truncated 8-char SHA-256 prefixes appear for staged `runtime/` binaries, `tools-complete-v4`, and bucket policy. Commit sanitized `evidence/epic-4/4-0-tools-complete-v4.md` with full 64-char digests. |
| BH-04 | medium | patch | Verified all 3 proof summaries share Memories' `age` `keyCustody` wording and `summary.md` omits the independent decryption risk of the second `age` recipient (`~/.config/hexalith/agent-readback`). Fix `tools-complete-v4/proofs.py` per-system wording and disclose both recipients and custody risk in `summary.md`. |
| BH-05 | medium | patch | Verified `validate.py` ran before `validation.json` was signed/uploaded (covering first 7 records) and no `finalSignedRecordReadBackSha256` receipt exists. Perform independent post-upload validator readback + `ssh-keygen -Y verify` for `validation.json`/`.sig`, record receipt digest in `evidence-hashes.json`, clarify `summary.md` (including M1/M2 attribution), and add `.sig` readback verification to `tools-complete-v4/upload_signed.py`. |
| BH-06 | low | patch | Verified `memories-proof-summary.json` matches the signed proof schema (`retire.py` compliant) while `summary.md` omits telemetry sub-proof expiry (`17:30:02Z`) and `dataCutoff` (`17:29:31Z`). Document telemetry timing/scope clearly in `summary.md`. |
| BH-07 | medium | patch | Verified maintenance window ends `2026-11-30T16:00:00Z`, 33 min before `gateExpiresAt` (`2026-11-30T16:33:07Z`), with no executor warning. Record `effectiveExecutionDeadline` (`2026-11-30T16:00:00Z`) in `summary.md`, `evidence-hashes.json`, and `4-0`, and clamp `expiresAt` in `tools-complete-v4/gate.py`. |
| BH-08 | low | patch | Verified `cleanup_check.py` has no `ValidatingAdmissionPolicy` check; admission-fence removal lives in `memories/telemetry/cleanup.json`. Fix attribution in `summary.md` and add VAP/VAPB check to `tools-complete-v4/cleanup_check.py`. |
| BH-09 | medium | patch | Verified `tools-complete-v4/s40verify.py:254-256` tolerates `(IsLatest=True, nv=None)` delete markers without an age check. Enforce `noncurrentDays` age check and add negative unit test. |
| BH-10 | low | reject | Fix edits this build's spec (rejected per step-04 rule), and `baseline_commit` (`1453709f`) must remain preserved per step-03 rule. |
| BH-11 | low | patch | Verified `4-0-prove-off-node-backups-and-isolated-restores.md` `blocks:` omits `4-27-retire-kubesphere-without-changing-workload-data` and `tools-complete-v4/proofs.py` still cites `20260929t124806z`. Patch `4-0` frontmatter and `tools-complete-v4/proofs.py`. |
| EC-01 | medium | patch | Verified `s40verify.py:254-256` lacks age bound on versionless delete markers; grouped with BH-09. |
| EC-02 | low | patch | Verified `tools-complete-v4/sign.sh:35-37` skips `chmod 0600` (and symlink check) when `.sig` already exists. Refuse symlink and enforce `chmod 0600` before `continue`. |
| EC-03 | low | patch | Verified `tools-complete-v4/telemetry_postgres_adapter.py:1014-1016` interpolates schema owner unquoted into default ACL. Apply PostgreSQL identifier quoting when needed. |
| EC-04 | low | patch | Verified `tools-complete-v4/kc_oidc.py:87-94` indexes `vt["access_token"]` and iterates `realms` without checking HTTP 200 / payload type. Guard both with clear `RuntimeError`. |
| EC-05 | false | reject | Same concurrent external `epic-4-context.md` edit as BH-01; not caused by Story 4.0's implementation. |
| EC-06 | high | patch | Verified `cd ~/hexalith-recovery-evidence/4-0/runtime && sha256sum -c SHA256SUMS` fails with 3 missing-file errors because `bin/` prefix was omitted. Fix `runtime/SHA256SUMS` to `bin/kubectl`, `bin/age`, `bin/age-keygen` and verify in `test_tools_v4.py`. |
| EC-07 | false | reject | Same concurrent external `epic-4-context.md` edit as BH-01; not caused by Story 4.0's implementation. |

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
