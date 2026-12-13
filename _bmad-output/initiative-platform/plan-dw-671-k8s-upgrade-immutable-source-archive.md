---
title: 'Bind Kubernetes upgrade preparation source hashes to an immutable source archive'
type: feature
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: 'a77e3749239783a503207b4a2b8ed47813c94455'
route: full
route_source: auto
risk: medium
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
followup_review_recommended: true
context:
  - _bmad-output/implementation-artifacts/spec-timesheets-staging-upgrade-handoff.md
  - eng/cluster-management/prepare_retirement.py
warnings: [oversized]
deferred: []
---

<intent-contract>

## Intent

**Problem:** Deferred-work ledger item originally at line 671 (currently line 679) of `_bmad-output/initiative-platform/deferred-work.md`: `eng/kubernetes-upgrade/prepare.py` records only SHA-256 digests (`evidenceHashes`) of local preparation sources and drops their consumed bytes, so later local edits or deletions make the consumed preparation inputs unavailable for operational audit reproduction. In addition, `inspect_record` reads local bundle JSON files twice (once to hash, once to parse), and `SHA256SUMS` currently hashes only `*.json` files.

**Approach:** Retain an immutable, deterministic, owner-only `preparation-sources.zip` (`ZIP_STORED`) containing the exact consumed source bytes read once per source file (no TOCTOU double-read), verify every archived member against its recorded SHA-256 and byte length on disk before publishing the attempt atomically, bind `sourceArchive`, `sourceArchiveSha256`, and `sourceArchiveMembers` in `attempt.json` and every `hop-gate-*.json`, cover `preparation-sources.zip` in `SHA256SUMS`, expose a read-only `verify_source_archive(directory)` audit check, and update tests and documentation while keeping all mutation gates closed.

## Boundaries & Constraints

**Always:** Keep all generated files and directories owner-only (`0o600` / `0o700`), create-only, unsigned, outside Git, and mutation-unauthorized (`gateState: "closed"`, `mutationAuthorized: false`, `signed: false`). Read each source file and inspected bundle record once so hashing, parsing, and archiving consume identical bytes. Preserve `eng/kubernetes-upgrade/MAINTENANCE.md` and `eng/timesheets-deployment/plan.json` byte-for-byte. Keep existing `attempt.json` / `hop-gate-*.json` fields (`evidenceHashes`, `intendedMinorHops`, `targetLineage`, `procedureLineage`, etc.) backwards-compatible so existing tests and downstream verifiers stay green. Never copy private backup-bundle records or `.sig` files into `preparation-sources.zip`.

**Never:** Execute operational, network, signing, or Git commands; grant execution authority; touch unrelated working-tree changes or `references/*` submodules; commit, branch, or revert anything; alter committed historical evidence under `_bmad-output/implementation-artifacts/evidence/epic-4/4-1/`.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| S1 | Standard two-hop preparation | Valid `SOURCE_FILES` under `project_root` | `preparation-sources.zip` (`0o600`, `ZIP_STORED`, deterministic `ZipInfo`) retains all 13 consumed sources under `project/<posix_path>`; `attempt.json` and both `hop-gate-*.json` bind `sourceArchive`, `sourceArchiveSha256`, `sourceArchiveMembers`, and lineage `archiveMember`; `SHA256SUMS` covers all JSON records and `preparation-sources.zip`; `verify_source_archive` passes | No error expected |
| S2 | Hop 2-only preparation | Valid `hop1_closeout`, `procedure_trust`, `candidate_target`, `HOP_2_PROCEDURE`, `HOP_1_CLOSEOUT_VERIFIER` (no `TARGET_REVIEW`) | `preparation-sources.zip` retains the 14 Hop 2 sources (excluding `TARGET_REVIEW`, including `MAINTENANCE-V3.md` and `verify_prerequisites.py`); `attempt.json` and `hop-gate-1.35-to-1.36.json` bind `sourceArchiveSha256` and `sourceArchiveMembers`; `verify_source_archive` passes | No error expected |
| S3 | Source replaced or deleted after capture | Local source files mutated during/after capture or deleted after `prepare()` | Consumed bytes captured in `source_bytes` are hashed, parsed, and archived identically; deleting/mutating local sources after `prepare()` leaves `preparation-sources.zip` and `verify_source_archive` intact | No error expected |
| S4 | Symlink or non-regular preparation source | Source file or intermediate path under `project_root` is a symlink or non-regular file | Refuses before creating/publishing the attempt directory | `ValueError`; no attempt published |
| S5 | Missing required preparation source | Any file in `source_files` absent | Refuses before creating/publishing the attempt directory | `FileNotFoundError`; no attempt published |
| S6 | Single-read bundle inspection | Local `--backup-bundle` record mutated between hash and parse if double-read | `inspect_record` reads the record once (no symlink traversal, regular file only) and hashes + parses those exact bytes; private bundle files and `.sig` files are never copied into `preparation-sources.zip` | Malformed JSON yields `state: "malformed"` without exposing values |
| S7 | Archive write/verification failure or tampering | Verification mismatch during staging, or post-hoc tampered zip/member/checksum/hop-gate | Staging failure aborts without publishing `directory` or leaving staging remnants; `verify_source_archive` rejects tampered zip bytes, missing/extra/duplicate members, non-`ZIP_STORED` compression, non-`0o600` member mode, member hash/size mismatch, or `SHA256SUMS`/`hop-gate` drift | `ValueError` |

</intent-contract>

## Code Map

- `eng/kubernetes-upgrade/prepare.py` -- Primary implementation: `SOURCE_FILES` (lines 26–40), `inspect_record` (138–169), `write_record` (172–177), `prepare` (300–590), `SHA256SUMS` generation (583–587). Add `SOURCE_ARCHIVE`, `ARCHIVE_EPOCH`, `read_source_bytes`, `write_source_archive`, `verify_source_archive`, atomic staging/cleanup in `prepare()`, and `sourceArchive`/`sourceArchiveSha256`/`sourceArchiveMembers` bindings.
- `eng/kubernetes-upgrade/test_prepare.py` -- Existing 22 unit tests (`PreparationTests`). Extend with tests for S1–S7 without weakening any existing assertion.
- `eng/kubernetes-upgrade/README.md` -- Document `preparation-sources.zip`, its `sourceArchiveSha256`/`sourceArchiveMembers`/`SHA256SUMS` bindings, and unchanged non-authorizing posture.
- `eng/cluster-management/prepare_retirement.py` -- Reference pattern only (do not modify): lines 79–93 (`read_source`), 381–392 (`preparation-sources.zip` with `ZIP_STORED`, deterministic `ZipInfo`, `0o600` external_attr, read-back verification, `sourceArchiveSha256`).
- `eng/kubernetes-upgrade/verify_prerequisites.py` -- Read-only check; imported by `prepare.py` for `verify_hop1_closeout` (no changes needed).
- `_bmad-output/initiative-platform/deferred-work.md` -- Line 679 (originally 671): mark `status: done 2026-12-13` and single-line `resolution:` after verification passes.

## Tasks & Acceptance

**Execution:**
- [x] `eng/kubernetes-upgrade/prepare.py` -- add single-read `read_source_bytes` (rejecting symlinks/non-regular files and mid-read stat changes while preserving `FileNotFoundError` for missing files), eliminate `inspect_record` double-read without archiving private bundle data, write deterministic `ZIP_STORED` `0o600` `preparation-sources.zip` via `write_source_archive`, bind `sourceArchive`/`sourceArchiveSha256`/`sourceArchiveMembers` in `attempt.json` and `hop-gate-*.json` plus `archiveMember` in `targetLineage`/`procedureLineage`, cover `preparation-sources.zip` in `SHA256SUMS`, stage atomically with cleanup on failure, and validate via `verify_source_archive(directory)` before publishing -- satisfies immutable source reproduction and TOCTOU elimination.
- [x] `eng/kubernetes-upgrade/test_prepare.py` -- add focused tests covering S1–S7: archive determinism and `ZIP_STORED`/`0o600` metadata, exact consumed-byte reproduction after local source replacement and deletion, Hop 2-only archive member set, symlink/non-regular source refusal, `inspect_record` single-read and non-inclusion of private bundle files in archive, `SHA256SUMS` archive coverage, staging failure leaves no published attempt or staging dir, and `verify_source_archive` tamper detection -- proves every matrix row.
- [x] `eng/kubernetes-upgrade/README.md` -- document retained `preparation-sources.zip` archive, its `sourceArchiveSha256`/`sourceArchiveMembers`/`SHA256SUMS` bindings, and that retaining consumed source bytes confers no execution authority -- keeps operational documentation accurate.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- after verification passes, update only the entry originally at line 671 (now line 679) with single-line `status: done 2026-12-13` and `resolution:` fields -- closes the deferred-work item cleanly.

**Acceptance Criteria:**
- WHEN `prepare()` succeeds in standard or Hop 2-only mode, the attempt directory shall contain an owner-only (`0o600`) `preparation-sources.zip` (`ZIP_STORED`, deterministic `ZipInfo`) whose members exactly match the consumed `evidenceHashes` sources, bound by `sourceArchiveSha256` and `sourceArchiveMembers` in `attempt.json` and every `hop-gate-*.json` and listed in `SHA256SUMS`, while all gates remain closed and unsigned.
- WHEN local preparation source files are mutated during/after capture or deleted after `prepare()`, `preparation-sources.zip` shall still reproduce the exact consumed bytes matching every recorded SHA-256 and `verify_source_archive(directory)` shall pass.
- WHEN `prepare()` encounters a missing, symlinked, or non-regular preparation source or an archive verification failure during staging, `prepare()` shall refuse without publishing the attempt directory or leaving staging remnants.
- WHEN any member, header, checksum, or record binding of a published attempt is tampered with, `verify_source_archive(directory)` shall raise `ValueError`.
- WHEN `eng/kubernetes-upgrade` and `eng/cluster-management/test_prepare_retirement.py` test suites run, every test shall pass with zero failures and zero skips.

## Implementation Notes

Implemented `read_source_bytes`, single-read `inspect_record`, deterministic `ZIP_STORED` `0o600` `write_source_archive`, read-only `verify_source_archive`, atomic staging with parent cleanup on failure, and `sourceArchive`/`sourceArchiveSha256`/`sourceArchiveMembers`/`archiveMember`/`SHA256SUMS` bindings in `eng/kubernetes-upgrade/prepare.py`. Extended `eng/kubernetes-upgrade/test_prepare.py` with 7 new test methods covering S1–S7 (29 tests total), documented the immutable source archive in `eng/kubernetes-upgrade/README.md`, and marked the deferred-work entry done. Note: `read_source_bytes` runs `os.fstat(fd)` before `os.fdopen(fd, "rb")` so opening a directory raises `ValueError` rather than Python 3.14's `IsADirectoryError` from `os.fdopen`.

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 4 findings — high 0, medium 2, low 2, false 0, maybe-false 0
- findings:
  - `[medium]` `[patch]` `eng/kubernetes-upgrade/prepare.py:455-470` (`verify_source_archive`) did not cross-check each `hop-gate-*.json`'s `targetLineage` against `attempt.json`'s `targetLineage` — Patched `verify_source_archive` to derive expected per-gate `targetLineage` from `attempt["targetLineage"]` (adding `selectionField` in standard mode, exact match in Hop 2-only mode), reject duplicate hop entries/invalid `selectionField`, and assert equality; added regression coverage in `test_verify_source_archive_rejects_gate_lineage_role_id_and_key_tampering`.
  - `[medium]` `[patch]` `eng/kubernetes-upgrade/prepare.py:346-374` (`_verify_lineage_archive_bindings`) allowed omitting/nulling `sha256`, forging `archiveMember` in Hop 2-only `targetLineage`, or repointing `source` to arbitrary archived files — Patched `_verify_lineage_archive_bindings` to enforce exact role bindings (`TARGET_REVIEW`, `MAINTENANCE`, `RETIREMENT_PROCEDURE`, `HOP_2_PROCEDURE`) and forbid `sha256`/`archiveMember` when absent; added regression coverage in `test_verify_source_archive_rejects_gate_lineage_role_id_and_key_tampering`.
  - `[low]` `[patch]` `eng/kubernetes-upgrade/prepare.py:455-458` (`verify_source_archive`) compared `gate.get("attemptId") != attempt.get("attemptId")` without validating `attemptId` format, allowing `None == None` or `"" == ""` — Patched `verify_source_archive` to validate `attempt["attemptId"]` against `r"[a-z0-9][a-z0-9-]{0,79}"` before comparing hop gates; added regression coverage in `test_verify_source_archive_rejects_gate_lineage_role_id_and_key_tampering`.
  - `[low]` `[patch]` `eng/kubernetes-upgrade/prepare.py:418-435` (`verify_source_archive`) accepted `"."` and non-canonical relative `sourceArchiveMembers` keys (`"./eng/foo.md"`, `"eng//foo.md"`, backslashes) — Patched key validation to reject `"."`, backslashes, and any key where `Path(source_key).as_posix() != source_key`; added regression coverage in `test_verify_source_archive_rejects_gate_lineage_role_id_and_key_tampering`.

## Design Notes

- **Member map shape:** Use a dict keyed by the exact `evidenceHashes` key (`str(path)` / POSIX relative path) mapping to `{"archiveMember": "project/" + path.as_posix(), "sha256": digest, "bytes": len(content)}`. This preserves 1-to-1 lookup from `evidenceHashes` while matching `prepare_retirement.py`'s `project/` archive prefix.
- **Deterministic ZIP headers:** Construct `zipfile.ZipInfo(member_name, date_time=(1980, 1, 1, 0, 0, 0))`, set `compress_type = zipfile.ZIP_STORED` and `external_attr = (stat.S_IFREG | 0o600) << 16`, and write members in sorted key order so identical consumed source bytes yield byte-identical `preparation-sources.zip` and `sourceArchiveSha256`.
- **Atomic publication without breaking existing directory semantics:** Track which directories under `evidence_root` (up to `directory.parent`) are newly created; stage inside `tempfile.mkdtemp(prefix=f".{attempt_id}.staging-", dir=directory.parent)`, run `verify_source_archive(staging)`, then `os.rename(staging, directory)`. On any exception before rename completes, remove `staging` and prune any newly created empty parent dirs so refused runs leave `evidence_root` absent when it did not previously exist.
- **Keep `prepare.py` self-contained:** Follow `prepare_retirement.py`'s pattern directly inside `prepare.py` rather than creating a cross-directory shared module, avoiding new import-path coupling between `eng/kubernetes-upgrade` and `eng/cluster-management`.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s eng/kubernetes-upgrade -p 'test_*.py' -v` -- expected: all tests pass, 0 failures, 0 errors, 0 skips
- `python3 -B -m unittest discover -s eng/cluster-management -p 'test_prepare_retirement.py' -v` -- expected: all tests pass, 0 failures, 0 errors, 0 skips
- `git diff --check -- eng/kubernetes-upgrade/ _bmad-output/initiative-platform/deferred-work.md _bmad-output/initiative-platform/plan-dw-671-k8s-upgrade-immutable-source-archive.md` -- expected: exit 0, no whitespace issues
- `sha256sum eng/kubernetes-upgrade/MAINTENANCE.md` -- expected: unchanged `834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5`

## Auto Run Result

Status: built

- Summary: Bound Kubernetes upgrade preparation source hashes (`eng/kubernetes-upgrade/prepare.py`) to an immutable, deterministic, owner-only (`0600`), uncompressed (`ZIP_STORED`, epoch `1980-01-01T00:00:00Z`) source archive (`preparation-sources.zip`) retaining the exact single-read consumed bytes of every preparation source under `project/<posix-path>`. Eliminated TOCTOU double-reads in both preparation source ingestion and `--backup-bundle` `inspect_record` (keeping private bundle files and `.sig` files excluded from the archive), bound `sourceArchive`, `sourceArchiveSha256`, and `sourceArchiveMembers` in `attempt.json` and every `hop-gate-*.json` plus `archiveMember` in `targetLineage`/`procedureLineage`, covered `preparation-sources.zip` in `SHA256SUMS`, staged attempts atomically with cleanup on failure, added read-only audit verifier `verify_source_archive(directory)`, documented the archive in `eng/kubernetes-upgrade/README.md`, and marked deferred-work ledger item originally at line 671 (now line 679) `done 2026-12-13` while keeping all mutation gates closed and unsigned.
- Files changed:
  - `eng/kubernetes-upgrade/prepare.py` -- added single-read `read_source_bytes`, single-read `inspect_record`, deterministic `ZIP_STORED` `0600` `write_source_archive`, read-only `verify_source_archive`, atomic staging/cleanup, `sourceArchive`/`sourceArchiveSha256`/`sourceArchiveMembers`/`archiveMember` bindings, and full-directory `SHA256SUMS` coverage.
  - `eng/kubernetes-upgrade/test_prepare.py` -- preserved all 22 existing tests and added 8 focused tests (30 total) covering S1–S7 plus review-patch regressions for per-gate `targetLineage`, strict lineage role bindings, `attemptId` format, and canonical source keys.
  - `eng/kubernetes-upgrade/README.md` -- added `Immutable preparation source archive` documentation.
  - `_bmad-output/initiative-platform/deferred-work.md` -- updated only the line 671/679 entry with single-line `status: done 2026-12-13` and `resolution:` fields.
  - `_bmad-output/initiative-platform/plan-dw-671-k8s-upgrade-immutable-source-archive.md` -- this plan and auto-run record.
- Review findings: 4 findings (4 patched: high 0, medium 2, low 2; 0 deferred; 0 rejected).
- Follow-up review recommendation: true (patched: high 0, medium 2, low 2). Unverified risk: the post-review patches to `verify_source_archive` and `_verify_lineage_archive_bindings` (per-gate `targetLineage` equivalence, strict role bindings, `attemptId` validation, and canonical POSIX source-key enforcement) passed all unit/regression tests but have not had an independent second review pass.
- Verification:
  - `python3 -B -m unittest discover -s eng/kubernetes-upgrade -p 'test_*.py' -v` -- 74 passed (`test_prepare.py` 30/30), 0 failed, 0 errors, 0 skipped.
  - `python3 -B -m unittest discover -s eng/cluster-management -p 'test_prepare_retirement.py' -v` -- 31 passed, 0 failed, 0 errors, 0 skipped.
  - `git diff --check -- eng/kubernetes-upgrade/ _bmad-output/initiative-platform/deferred-work.md _bmad-output/initiative-platform/plan-dw-671-k8s-upgrade-immutable-source-archive.md` -- exit 0, no whitespace issues.
  - `sha256sum eng/kubernetes-upgrade/MAINTENANCE.md` -- unchanged `834be8225ca05175e7cbf7c6d4ee35324401c196002002269223b9000a97d8b5`.
  - `sha256sum eng/timesheets-deployment/plan.json` -- unchanged `04b24f38d1910390bb075b8fe27e8f159ba202b6aeacf35f517bcc272a8043dc`.
- Residual risks: changes left uncommitted per caller instructions for parent inspection and commit; post-patch `verify_source_archive` hardening has unit test coverage but has not undergone a second review pass.
