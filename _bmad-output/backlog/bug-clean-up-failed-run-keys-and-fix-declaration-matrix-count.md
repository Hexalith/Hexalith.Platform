---
id: 3
type: bug
title: "Clean up failed-run retention keys and fix reference declaration matrix server count"
parent: none
covers: []
invariants: []
context:
  - _bmad-output/initiative-platform/tickets/epic-develop-a-module-against-its-minimum-environment/epic-develop-a-module-against-its-minimum-environment-retrospective.md
  - _bmad-output/initiative-platform/initiative-platform.md
  - src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs
  - scripts/test-reference-module-declarations.py
after: []
refined: true
hitl: false
risk: medium
severity: P2
---

# Clean up failed-run retention keys and fix reference declaration matrix server count

## Description

Two small Platform-owned defects remain open from the Epic 1 retrospective and the November 19 code audit after Epic 1 closed:

1. **Failed-run temporary key retention (Audit Item 7):** During a local PostgreSQL retention experiment, Platform writes temporary TLS private keys, database passwords, and credential files into the run workspace and leaves them on disk after a failed run instead of removing temporary private material once consumers stop while preserving redacted diagnostics.
2. **Reference declaration matrix server count drift (Epic 1 Retro F4):** The reference module declaration verification script fails on current `HEAD` because it still asserts six distinct server app IDs across the reference modules, while the current reference module declarations register seven servers (after `memories-domain-service` joined Memories).

## Reproduction

### Defect 1 — Temporary private key material retained after failed run (Audit Item 7)

1. Run the local `memories` / `functional-retention` composition profile and trigger a run failure after preparation completes and consumers stop.
2. Inspect the retained workspace under `<workspace>/platform-components/retention/`.
3. **Actual:** Private key and credential files (`server.key`, `password`, `pgpass`, `init.sql`, and `access.json`) remain on disk alongside diagnostic output.
4. **Expected:** After consumers stop on a failed run, temporary private keys and secret files are removed while non-secret diagnostic artifacts remain available for investigation.

### Defect 2 — Reference declaration matrix fails on `HEAD` (Retro F4)

1. From repository root on `HEAD` (`f20125e2`), execute:
   ```bash
   python3 scripts/test-reference-module-declarations.py
   ```
2. **Actual output (verbatim):**
   ```text
   Traceback (most recent call last):
     File "/home/administrator/projects/hexalith/platform/scripts/test-reference-module-declarations.py", line 776, in <module>
       main()
       ~~~~^^
     File "/home/administrator/projects/hexalith/platform/scripts/test-reference-module-declarations.py", line 600, in main
       inspect_inventory(documents)
       ~~~~~~~~~~~~~~~~~^^^^^^^^^^^
     File "/home/administrator/projects/hexalith/platform/scripts/test-reference-module-declarations.py", line 363, in inspect_inventory
       require(len({server["appId"] for module in modules for server in module["identity"]["servers"]}) == 6)
       ~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
     File "/home/administrator/projects/hexalith/platform/scripts/test-reference-module-declarations.py", line 90, in require
       raise AssertionError()
   AssertionError
   ```
3. **Expected:** The reference module declaration matrix validates the current seven-server reference inventory (EventStore 1, Memories 4, Tenants 2) and completes all negative matrix checks with exit code `0`.

## Cause Hypothesis

- **Defect 1:** The retention profile prepares temporary TLS and credential files in the run workspace and delegates cleanup only to full workspace disposal, without a post-stop cleanup path that strips private key and password files when a failed run retains diagnostics.
- **Defect 2:** The reference inventory check hardcodes an obsolete server count of `6` from before `memories-domain-service` was added to the Memories module declaration.

## Acceptance Criteria

- **BUG-01 — Failed-run private key cleanup:** WHEN a retention-profile run fails and its consumers stop, Platform composition shall remove temporary private key and password material (`server.key`, `password`, `pgpass`, `init.sql`, and secret tokens in `access.json`) from the retained workspace while preserving non-secret diagnostics.
- **BUG-02 — Reference declaration matrix pass:** WHEN `python3 scripts/test-reference-module-declarations.py` runs against the current pinned reference declarations, the script shall validate the exact current reference server inventory without weakening provenance or negative-matrix assertions and exit with code `0`.
- **BUG-03 — Regression tests:** WHEN the Platform composition test suite and reference declaration matrix run, new regression tests covering failed-run private-material cleanup and current inventory validation shall fail without the fix and pass across all affected cases with zero skips.
- **BUG-04 — No-change proof:** IF either reproduction already passes on current code without changes, THEN the implementer shall record proof in `bug-clean-up-failed-run-keys-and-fix-declaration-matrix-count-result.md` without editing this ticket file (superseding the corresponding criterion above).

## References

- parent — none
- retrospective — [_bmad-output/initiative-platform/tickets/epic-develop-a-module-against-its-minimum-environment/epic-develop-a-module-against-its-minimum-environment-retrospective.md](../initiative-platform/tickets/epic-develop-a-module-against-its-minimum-environment/epic-develop-a-module-against-its-minimum-environment-retrospective.md), Findings F4
- audit — [_bmad-output/initiative-platform/_history/sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md](../initiative-platform/_history/sprint-change-proposal-2026-11-19/sprint-change-proposal-2026-11-19.md), Item 7
- initiative — [_bmad-output/initiative-platform/initiative-platform.md](../initiative-platform/initiative-platform.md), Notes

## Notes

- Decision: 2026-12-26. Converted Epic 1 open Platform items (Audit Item 7 and Retro F4 script drift) into this tracked standalone backlog bug so Epic 1 could close cleanly (`accepted-with-open-items`) while preserving accountability and making the fix immediately actionable.
- Risk rationale: Medium — leaving temporary private keys behind on failed local runs is a hygiene/secret-retention defect, and the broken declaration matrix masks negative-matrix regressions on `HEAD`.
- Implementation note: Keep `eng/tuple-ci-current-suites.json`, `eng/run_tuple_ci.py`, and matching tuple suite tests synchronized if adding new test methods to tracked `Hexalith.Platform.Composition.Tests` classes.
