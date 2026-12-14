---
status: built
deferred_work_line: 1437
finding_id: B1-follow-up
source_spec: spec-1-12-adopt-parties-as-the-reference-domain-module.md
date: 2026-12-14
---

# Build Plan: Replace `assert` Validation With Explicit Raises in Reference-Declaration Checker (DW L1437)

## Problem
`scripts/test-reference-module-declarations.py` enforced all 119 of its validation checks (path-traversal guards, validated-document gating, ACL YAML parsing, effective ACL policy inspection, cross-module inventory assertions, and negative mutation matrices) with Python `assert` statements. Under `python3 -O` / `python3 -OO`, Python strips every `assert`, causing `inspect_inventory(...)`, `inspect_acl(...)`, `materialize_declared_entries(...)`, `validated_documents(...)`, and negative-mutation assertions to vanish silently (for example, `python3 -O -B scripts/test-reference-module-declarations.py` previously skipped `inspect_inventory` and `inspect_acl` completely and only failed later at the `else: raise AssertionError(...)` branch for `"comment-only deny"`).

## Changes
1. **`scripts/test-reference-module-declarations.py`**:
   - Added `_NO_DETAIL = object()` and `require(condition: object, detail: object = _NO_DETAIL) -> None`, raising `AssertionError()` when `detail` is omitted and `AssertionError(detail)` otherwise so checks run unconditionally under `-O` / `-OO` while preserving exact `AssertionError` semantics and `error.args` payloads (including `error.args[0]` diagnostics list consumed by `main()` after `validated_documents(...)`).
   - Replaced all 119 `assert` statements (`ast.Assert` count reduced from 119 to 0) with `require(...)` calls without dropping or weakening any check or diagnostic message.
2. **`eng/test_reference_module_declarations.py`**:
   - Added deterministic unit and optimized-process (`python3 -O -B` and `python3 -OO -B`) regression tests covering:
     - AST check confirming zero `ast.Assert` nodes remain in `scripts/test-reference-module-declarations.py` (and >= 119 `require(...)` calls).
     - `require(...)` behavior and exact `AssertionError.args` preservation (empty, string, list payload, explicit `None`) under `-O` and `-OO`.
     - `inspect_acl(...)` acceptance of valid production ACL and refusal of all 12 unsafe/malformed ACL mutations under `python3 -O -B`.
     - `inspect_inventory(...)` acceptance of a normalized 6-server/empty-tasks reference fixture and refusal of inventory mutations, `materialize_declared_entries(...)` path traversal, and `validated_documents(...)` failure payloads under `python3 -O -B`.
     - End-to-end `main()` execution under `python3 -O -B` passing on a clean synthetic fixture (including all negative ACL and declaration mutation matrices) and failing closed on validator build failure, validator false-positive bypass, ACL drift, and inventory drift.

## Verification
- AST verification: `0` `ast.Assert` nodes and `119` `require(...)` calls in `scripts/test-reference-module-declarations.py`.
- `python3 -B -m unittest -v eng/test_reference_module_declarations.py`: 5/5 passed.
- `python3 -O -B -m unittest -v eng/test_reference_module_declarations.py`: 5/5 passed.
- `python3 -OO -B -m unittest -v eng/test_reference_module_declarations.py`: 5/5 passed.
- `python3 -B -m unittest discover -s eng -p 'test_reference_module_declarations.py' -v` and `python3 -O -B -m unittest discover -s eng -p 'test_reference_module_declarations.py' -v`: 5/5 passed each.
- `python3 -B scripts/test-reference-module-declarations.py` vs `python3 -O -B scripts/test-reference-module-declarations.py`: both exit `1` at the exact same `inspect_inventory` server-count check (`require(len({server["appId"] ...}) == 6)` on line 363; pre-existing post-Epic-1 owner manifest evolution where `Hexalith.Memories` now declares a 4th server `memories-domain-service`), confirming `-O` no longer bypasses checks.
