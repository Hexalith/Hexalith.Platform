---
status: built
deferred_work_line: 1259
source_spec: _bmad-output/implementation-artifacts/spec-5-4-ext-host-1-full-qualification-verifier.md
date: 2026-12-14
---

# Build Plan: Align README Agents Host Verification With `verify-agents-host.sh` Full Refusal (DW L1259)

## Problem
`README.md` ("Verify Agents host contract (clean checkout)") still stated that running `./eng/verify-agents-host.sh` expects a passing Release build of the platform AppHost. In reality, `eng/verify-agents-host.sh` defaults to `--mode Full` without `--profile`, which validates platform pins and host-ownership boundaries and invokes `eng/ext-host-1/verify_full.py` (running `Hexalith.Platform.Custody.Tests`, EventStore `GovernanceScopeGuardTests`, and persisted composed-host `Hexalith.Platform.Agents.Host.Tests`) before exiting `1` with `DependencyNotAvailable: EXT-HOST-1` and zero live effects—matching `docs/ext-host-1-agents-composition.md`.

## Changes
1. **`README.md`**:
   - Replaced the stale Release-build expectation in `## Verify Agents host contract (clean checkout)` with the exact current behavior of `./eng/verify-agents-host.sh`:
     - Default `--mode Full` (no `--profile`): runs pin/ownership checks and the `EXT-HOST-1` verifier suites (`Hexalith.Platform.Custody.Tests`, EventStore `GovernanceScopeGuardTests`, and persisted composed-host `Hexalith.Platform.Agents.Host.Tests`) and exits `1` with `DependencyNotAvailable: EXT-HOST-1`, recording no live effect and neither running a Release AppHost build nor marking `EXT-HOST-1` Available.
     - `--mode Full --profile <path> --artifacts-path <dir>`: runs component and persisted composed-host qualification against a complete deployment profile and still exits `1` with `dependencyAvailable:false` while the live `OQ-5.4-1` joint route remains gated.
     - `--mode LocalScaffold --artifacts-path <dir>`: explicitly runs the local Debug scaffold build (`apphost.cs`) and ownership checks without marking `EXT-HOST-1` Available.
   - Linked directly to `[EXT-HOST-1 Agents composition](docs/ext-host-1-agents-composition.md)` for full verification modes and qualification boundaries.
2. **`eng/ext-host-1/test_verify_full.py`**:
   - Added `QualificationMatrixTests.test_readme_documents_default_full_refusal_and_modes` verifying that the `## Verify Agents host contract (clean checkout)` section in `README.md` no longer claims default `./eng/verify-agents-host.sh` succeeds as a Release AppHost build and accurately documents the default `DependencyNotAvailable: EXT-HOST-1` refusal, `--mode Full --profile` (`dependencyAvailable:false`), `--mode LocalScaffold`, and the link to `docs/ext-host-1-agents-composition.md`.
3. **`_bmad-output/initiative-platform/deferred-work.md`**:
   - Marked the deferred-work entry (original line 1259) `status: done 2026-12-14` with its resolution summary.

## Verification
- `python3 -B -m unittest discover -s eng/ext-host-1 -p 'test_*.py' -v`: 24/24 passed (including `test_readme_documents_default_full_refusal_and_modes`).
- `git diff --cached --check`: clean whitespace and LF endings across all staged files.
