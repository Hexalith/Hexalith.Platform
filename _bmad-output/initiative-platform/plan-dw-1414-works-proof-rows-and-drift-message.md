---
status: built
deferred_work_line: 1414
finding_id: B14, V5
source_spec: _bmad-output/implementation-artifacts/spec-ext-protection-1-custody-guard-admission.md
date: 2026-12-14
---

# Build Plan: Scope Works Proof Row `targetCommands` Per Row and Generalize Linked-Fixture Drift Error (DW L1414 / B14, V5)

## Problem
1. **Unscoped `targetCommands` on proof rows (`B14`)**: `eng/verify_works_host.py` assigned `row["targetCommands"] = target_commands(summary["commands"])` identically to every proof row (`R1`–`R11`), copying all six live/retained-readiness commands (`retained-host-preflight`, `platform-recovery`, `platform-historical`, `platform-ha`, `platform-mtls`, `platform-projection`) onto every row—even rows whose phases only come from earlier or specific lanes, plus `retained-host-preflight` whose isolated evidence explicitly cannot supply parity or rollback proof.
2. **Stale linked-snapshot drift error message (`V5`)**: `eng/verify_works_host.py:1346` raised `"Explicit linked test-only Identity or Parties fixture sources changed during execution"` even though `linked_fixture_snapshot(works, platform)` also binds `Hexalith.Platform.Composition` sources, its explicit `<Compile>` / `<EmbeddedResource>` links (such as `DaprSelfHostedMtls.cs` and `public-joint-plan.json`), and dependency revisions.

## Changes
1. **`eng/verify_works_host.py`**:
   - Extracted `TARGET_COMMAND_NAMES` and extended `target_commands(commands, row=None)` so callers omitting `row` keep the existing six-command live/retained-readiness filter while per-row calls scope to `row_target_command_names(row)`.
   - Added `PHASE_COMMANDS` mapping every required persisted phase in `PROOFS` / `CROSS_CHECKS` to its producing live command (`platform-recovery`, `platform-historical`, `platform-ha`, `platform-projection`), plus `ROW_EXTRA_TARGET_COMMANDS = {"R10": ("platform-mtls",)}` for the live mTLS authorization lane (which has no JSONL phase).
   - Added `row_target_command_names(row)` deriving each row's exact command set from `PROOFS[row]`, failing closed on unknown rows, unmapped phases, unknown commands, or `retained-host-preflight`.
   - Updated `run_verification` to assign `row["targetCommands"] = target_commands(summary["commands"], row=key)` per row (`R1`/`R3`/`R5`: recovery + historical; `R2`/`R7`/`R8`/`R9`/`R11`: recovery; `R4`: recovery + projection; `R6`: recovery + ha; `R10`: recovery + historical + ha + mtls).
   - Updated `require_unchanged_inputs` to raise `ValueError("Explicit linked test-only fixture sources changed during execution")` on `linked_fixture_snapshot` drift.
2. **`eng/test_verify_works_host.py`**:
   - Preserved `test_r10_points_at_the_current_workload_policy_and_attaches_all_live_commands` for the unscoped `target_commands(commands)` contract.
   - Added `test_proof_rows_scope_target_commands_to_each_rows_actual_live_lanes` asserting `required_phases() == set(PHASE_COMMANDS)`, exact per-row scoping for all 11 rows (`R1`–`R11`) without copying unrelated later commands or `retained-host-preflight`, coverage of all 5 live proof lanes across rows, and fail-closed refusal on unknown rows, unmapped phases, and `retained-host-preflight`.
   - Extended `test_complete_pipeline_checks_final_inputs_before_accepting_persisted_evidence` to verify exact per-row `targetCommands` in the emitted `ledger.json`.
3. **`eng/test_works_verifier_inputs.py`**:
   - Added a Composition `<EmbeddedResource>` linked input (`eng/ext-secrets-1/public-joint-plan.json`) to `FinalInputClosureTests`.
   - Updated `test_linked_identity_parties_and_composition_inputs_are_rechecked` and `test_linked_dependency_revision_is_rechecked` to verify Identity, Parties, Composition `.cs`, Composition linked `<Compile>`, Composition linked `<EmbeddedResource>`, and both linked dependency revisions raise `"Explicit linked test-only fixture sources changed during execution"` and never `"Identity or Parties"`.
4. **`_bmad-output/initiative-platform/deferred-work.md`**:
   - Marked the original line 1414 entry `done 2026-12-14` with factual resolution summary.

## Verification
- `cd eng && python3 -B -m unittest -v test_verify_works_host test_works_toolchain test_verify_works_producer test_isolated_daprd test_retained_works_host test_works_host_snapshot test_works_verifier_command test_works_verifier_inputs test_works_managed_runtime test_bound_builds`: 228/228 passed
- `git diff --cached --check`: clean
