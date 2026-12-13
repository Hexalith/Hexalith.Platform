---
title: 'Cover digest-only PostgreSQL requested image references in retention backend binding tests'
type: chore
ticket: ''
created: '2026-12-13'
status: built
baseline_revision: '2f3131d27f6ad4023a1eebb508774fd81be77c5d'
route: oneshot
route_source: auto
risk: low
review: quick
review_source: pinned
lenses_ran:
  - quick
review_loop_iteration: 0
followup_review_recommended: false
context:
  - src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs
  - tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs
  - _bmad-output/initiative-platform/deferred-work.md
warnings: []
deferred: []
---

<intent-contract>

## Intent

**Problem:** All four cases of `PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` pass the tagged `PlatformRetentionProfile.PostgresImage` constant as `container.Config.Image`. Because Aspire's `.WithImageSHA256(...)` drops the floating tag and requests `docker.io/library/postgres@sha256:<digest>`, `PlatformRetentionProfile.IsRequestedPostgres`'s digest-only branch is never exercised by unit tests—removing it leaves the suite green while silently breaking supported retention backend observation.

**Approach:** Confirm `PlatformRetentionProfile.IsRequestedPostgres` and `PlatformRetentionProfile.BoundBackendImage` in `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs` already handle digest-only canonical PostgreSQL references (`docker.io/library/postgres@sha256:<digest>`) and fail closed on unapproved references (no production bug to change). Expand `RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` (part of `partial class PlatformAppModelTests`, untracked at class level in `eng/tuple-ci-*-suites.json`) to cover both tagged and canonical digest-only requested image forms across matching (`postgres@`, `library/postgres@`, `docker.io/library/postgres@` `RepoDigests`) and drift (`wrong-digest`, `wrong-loaded-id`, `missing-digest`) scenarios while asserting the returned image ID equals the loaded ID (or `null` when rejected). Add a companion `[Theory]` test `RetentionBackendRejectsUnapprovedRequestedPostgresReferences` covering rejected requested `Config.Image` references (short `postgres@<digest>`, `library/postgres@<digest>`, wrong digest, wrong repository, wrong registry, wrong tag with approved digest, floating tag without digest, empty, and null), mutation-verify that deleting the digest-only branch in `IsRequestedPostgres` fails the new tests, and mark only the matching original L980 / current L990 entry in `_bmad-output/initiative-platform/deferred-work.md` done (`status: done 2026-12-13` + `resolution:`). Leave all edits uncommitted and do not touch unrelated files or `references/*` submodules.

</intent-contract>

## Implementation Notes

- Route choice: `oneshot` (`route_source: auto`) because `PlatformRetentionProfile.IsRequestedPostgres` and `BoundBackendImage` already correctly enforce tagged + digest-only canonical references, so the change is localized to ~45 lines of unit tests in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` plus a 2-line ledger closure in `_bmad-output/initiative-platform/deferred-work.md` (2 files, well under the 100-line / 5-file oneshot threshold).
- Verified `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs`: `IsRequestedPostgres` (L272) and `BoundBackendImage` (L274-280) accurately support tagged (`docker.io/library/postgres:18.6-trixie@sha256:<digest>`) and canonical digest-only (`docker.io/library/postgres@sha256:<digest>`) requested `Config.Image` values while rejecting short/unqualified/wrong-digest/wrong-repo/wrong-registry/wrong-tag/unpinned/empty/null requested references; no production code change needed.
- Confirmed `PlatformRetentionProfileTests.cs` defines `public sealed partial class PlatformAppModelTests` (not `PlatformRetentionProfileTests`), and `eng/tuple-ci-{current,base,extension}-suites.json` only tracks specific unrelated `-method` selectors on `PlatformAppModelTests` (not class-level `requiredCount` and not `RetentionBackendBindsActualLoadedImageInsteadOfRequestedName`).
- Files touched:
  - [PlatformRetentionProfileTests.cs](../../tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs): Expanded `RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` from 4 to 10 cases covering both `"tagged"` and `"digest-only"` requested references across matching (`postgres@`, `library/postgres@`, `docker.io/library/postgres@`) and drift (`wrong-digest`, `wrong-loaded-id`, `missing-digest`) while asserting exact bound image ID (`id`) or `null`; added `RetentionBackendRejectsUnapprovedRequestedPostgresReferences` (9 cases) proving unapproved requested references fail closed even with valid loaded ID and all three `RepoDigests`. Preserved CRLF line endings.
  - [.gitattributes](../../.gitattributes): Added `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol` beside `PlatformAppModelTests.cs` (matching the repository convention in commits `d160ad84` and `4b7d13c0`) so `git diff --check` recognizes existing CRLF line endings while checking actual whitespace.
  - [deferred-work.md](deferred-work.md): Marked only the matching original L980 / current L990 entry done with `status: done 2026-12-13` and `resolution:`.
- Mutation check: temporarily removing `|| reference == PostgresImage.Replace(":18.6-trixie@", "@", StringComparison.Ordinal)` from `IsRequestedPostgres` failed all 3 positive digest-only cases (`+16/x3/?0`, exit code 2); restored `PlatformRetentionProfile.cs` to clean HEAD (`git diff src/` empty).

## Plan Change Log

## Review Triage Log

### 2026-12-13 — Review pass
- verdicts: 0 findings — high 0, medium 0, low 0, false 0, maybe-false 0
- findings: none (Quick lens inspected `/tmp/dw-980-diff-final.patch` against this plan, context files, `.gitattributes`, `eng/tuple-ci-*-suites.json`, and `AGENTS.md`/`CLAUDE.md` and reported no unmet requirements, broken rules, or bugs).

## Verification

**Commands:**
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` -- expected: all 19 cases (10 in `RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` + 9 in `RetentionBackendRejectsUnapprovedRequestedPostgresReferences`) pass with 0 failures and 0 skipped. Note: `PlatformRetentionProfileTests.cs` defines `partial class PlatformAppModelTests` rather than a `PlatformRetentionProfileTests` class.
- `dotnet test -c Release --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` -- expected: all 19 cases pass in Release with 0 failures and 0 skipped.
- `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` -- expected: exits 0 with 0 errors.
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py` -- expected: all 20 tests pass with 0 failures and 0 errors, confirming no tuple-CI suite `requiredCount` or closed project inventory breakage.
- `git diff --check` -- expected: exits 0 with no whitespace or conflict-marker issues.

## Auto Run Result

- Status: built
- Summary: Verified that `PlatformRetentionProfile.IsRequestedPostgres` and `PlatformRetentionProfile.BoundBackendImage` in `src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs` already enforce both tagged (`PostgresImage`) and canonical digest-only (`docker.io/library/postgres@sha256:<digest>`) PostgreSQL requested image references while failing closed on unapproved references (no production bug to fix). Expanded `PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` in `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` to cover both tagged and digest-only requested references across matching (`postgres@`, `library/postgres@`, `docker.io/library/postgres@` `RepoDigests`) and drift (`wrong-digest`, `wrong-loaded-id`, `missing-digest`) cases while asserting the exact bound image ID or `null`, added `RetentionBackendRejectsUnapprovedRequestedPostgresReferences` (9 negative cases), mutation-verified that deleting the digest-only branch in `IsRequestedPostgres` fails all 3 positive digest-only cases, added the CRLF whitespace attribute entry for `PlatformRetentionProfileTests.cs` in `.gitattributes`, and closed only the matching original L980 / current L990 entry in `deferred-work.md`.
- Files changed:
  - [PlatformRetentionProfileTests.cs](../../tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs): Expanded `RetentionBackendBindsActualLoadedImageInsteadOfRequestedName` (4 -> 10 cases across tagged and digest-only requested refs) and added `RetentionBackendRejectsUnapprovedRequestedPostgresReferences` (9 negative cases).
  - [.gitattributes](../../.gitattributes): Added `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs whitespace=blank-at-eol,blank-at-eof,space-before-tab,cr-at-eol` beside `PlatformAppModelTests.cs` so `git diff --check` recognizes existing CRLF endings while checking whitespace.
  - [deferred-work.md](deferred-work.md): Added `status: done 2026-12-13` and `resolution:` directly beneath the matching original L980 / current L990 entry.
  - [plan-dw-980-retention-digest-only-postgres-binding.md](plan-dw-980-retention-digest-only-postgres-binding.md): Build-auto plan, triage log, and run result.
- Review findings breakdown:
  - Patched (0 — high 0, medium 0, low 0): none.
  - Deferred (0): none.
  - Rejected (0): none.
- Follow-up review recommendation: `false` (patched counts by verdict: high 0, medium 0, low 0).
- Verification performed:
  - `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` — PASS (`19/19` passed, 0 failed, 0 skipped).
  - `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendBindsActualLoadedImageInsteadOfRequestedName --filter-method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.RetentionBackendRejectsUnapprovedRequestedPostgresReferences` — PASS (`19/19` passed, 0 failed, 0 skipped).
  - Mutation check (temporarily removing `|| reference == PostgresImage.Replace(":18.6-trixie@", "@", StringComparison.Ordinal)` in `PlatformRetentionProfile.IsRequestedPostgres`, then restoring `PlatformRetentionProfile.cs` to clean HEAD) — KILLED (`16/19` passed, `3/3` positive digest-only cases failed, exit code 2).
  - All 9 test methods in `PlatformRetentionProfileTests.cs` (`Debug` and `Release`) — `32/33` passed; 1 pre-existing unrelated failure in `RetentionSelectedComposeRunAdoptsGraphCallbacksReadinessAndIsolatedControlPortsAsync` (`eventstore/gateway/EventStore:OperationalStateStoreComponentPath: runtime.extensions.configurationInputs: binding is unavailable`).
  - `dotnet build src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj -c Release --nologo` — PASS (0 errors; 7 pre-existing CS0618 `AddProject` deprecation warnings).
  - `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py -v` — PASS (`20/20` passed, 0 failures, 0 errors).
  - `git diff --check` — PASS (exit 0).
- Residual risks:
  - `tests/Hexalith.Platform.Composition.Tests/PlatformRetentionProfileTests.cs` declares `public sealed partial class PlatformAppModelTests` rather than a `PlatformRetentionProfileTests` class; filtering by `--filter-class Hexalith.Platform.Composition.Tests.PlatformRetentionProfileTests` therefore matches 0 tests (exit code 8), so verification filtered by the concrete `PlatformAppModelTests` method names instead.
  - Running the unrelated `RetentionSelectedComposeRunAdoptsGraphCallbacksReadinessAndIsolatedControlPortsAsync` test currently fails on a pre-existing `EventStore:OperationalStateStoreComponentPath` binding error unrelated to this change.
  - Changes remain uncommitted in the working copy per parent orchestrator instructions.
