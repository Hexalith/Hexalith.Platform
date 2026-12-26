---
title: "Clean up failed-run retention keys and fix reference declaration matrix server count"
ticket: 3
status: built
interactive: true
review: "medium"
baseline_revision: "30ce5a65653795bd37622246f7503d1153771d0c"
---

## Summary

Resolved both Epic 1 closeout defects tracked in Backlog 3:

1. **Failed-run retention private key and secret cleanup (`BUG-01`, Audit Item 7):**
   - Added thread-safe, idempotent `PlatformRetentionProfile.CleanupTemporarySecrets()` in [PlatformRetentionProfile.cs](../../src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs) that removes only this run's temporary secret files (`retention/server.key`, `retention/password`, `retention/pgpass`, `retention/init.sql`, `retention/access.json`, `secrets.json`, `telemetry-state.yaml`, and `<certificates>/issuer.key`), wipes in-memory passwords, clears read-only attributes, unlinks symlinked files without touching targets, refuses symlinked directories, and preserves non-secret diagnostics (`ca.pem`, `server.crt`, `pg_hba.conf`, `gate.json`, `ca.crt`, `issuer.crt`, `apphost-retained.log`, and `diagnostics/.../native-sidecars/*`) and any sibling run's files.
   - Guarded `access.json` creation in `PlatformRetentionProfile.ObserveAsync` behind `observation.IsComplete`, `cancellationToken.ThrowIfCancellationRequested()`, and `_cleanupGate`/`_cleanedUp` so neither an incomplete observation (`HXR026`) nor a post-cleanup race after `AppHostRunner`'s 3-second drain can leave `access.json` on disk.
   - Added [PlatformRetentionSecretCleanup.cs](../../src/Hexalith.Platform.Composition/PlatformRetentionSecretCleanup.cs) registered in [PlatformAppModel.cs](../../src/Hexalith.Platform.Composition/PlatformAppModel.cs) (eagerly constructed during `builder.Build()` via `IConfigureOptions<HostOptions>`) to invoke cleanup on `IHostApplicationLifetime.ApplicationStopped` and host `Dispose()`, plus a `ProcessExit` fallback registered during `Compose` (and unregistered by cleanup/disposal) so `--validate-platform` preflight exits without leaving temporary secrets behind.
2. **Reference declaration matrix server count and pinned contract alignment (`BUG-02`, Epic 1 Retro F4):**
   - Updated [test-reference-module-declarations.py](../../scripts/test-reference-module-declarations.py) to validate the current 7-server reference inventory (EventStore 1, Memories 4 including `memories-domain-service`, Tenants 2), exact per-module task expectations (`tenants` `create-synthetic-tenant`), and Tenants' hardened bound-workload `accesscontrol.eventstore.yaml` policy with exact Dapr trie order enforcement.
   - Added negative self-tests rejecting a stale 6-server inventory, an extra 8th server, dropped `eventstore-admin` `/api/v1/commands/bound/workload` `deny`, and reordered `deny` rules.
   - Updated [test_reference_module_declarations.py](../../eng/test_reference_module_declarations.py) to test the unmodified current pinned manifests and real Tenants ACL under `python -O`.

**Ruling:** Aligned `inspect_inventory` (`tenants` `create-synthetic-tenant` task from `583ea9e9`) and `inspect_acl` (Tenants hardened `accesscontrol.eventstore.yaml` from `00b5dee0`/`22644726`) alongside the 6→7 server count fix — required because `scripts/test-reference-module-declarations.py` stopped at line 363 before exposing these subsequent pinned owner updates, and `BUG-02` requires exit `0` against the current pinned reference declarations without weakening provenance or ACL checks — low cost if reverted since all assertions remain exact and fail-closed.

## Baseline Reproduction

Reproduced both defects on `HEAD` `30ce5a65653795bd37622246f7503d1153771d0c` before editing production code:

- **Defect 1 (`BUG-01`):** `PlatformRetentionSecretCleanupTests.RetentionComposeRunDisposedWithoutStartStillRemovesTemporarySecretsAsync` failed on untouched `HEAD` with `File.Exists(Path.Combine(retention, "server.key")) should be False but was True`.
- **Defect 2 (`BUG-02`):** `python3 scripts/test-reference-module-declarations.py` exited `1` with `AssertionError` at `scripts/test-reference-module-declarations.py:363` (`len({server["appId"] ...}) == 6`).

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| `BUG-01` | [PlatformRetentionProfile.cs:117-230,336-359](../../src/Hexalith.Platform.Composition/PlatformRetentionProfile.cs), [PlatformRetentionSecretCleanup.cs:9-37](../../src/Hexalith.Platform.Composition/PlatformRetentionSecretCleanup.cs), [PlatformAppModel.cs:538-544,629-630,903-911,940](../../src/Hexalith.Platform.Composition/PlatformAppModel.cs) | `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class PlatformRetentionSecretCleanupTests -class PlatformRetentionObservationTests -class PlatformCompositionWorkspaceFailureDiagnosticsTests -class PlatformDaprDiagnosticsTests -class PlatformDaprToolchainTests` | Exit `0`: **72 passed, 0 failed, 0 skipped**. Verifies `server.key`, `password`, `pgpass`, `init.sql`, `access.json`, `secrets.json`, `telemetry-state.yaml`, and `issuer.key` are removed on `ApplicationStopped`, host `Dispose()`, and preflight cleanup while preserving non-secret diagnostics (`apphost.lifecycle.jsonl`, `*.console.jsonl`, `ca.pem`, `server.crt`, `pg_hba.conf`, `gate.json`) and sibling-run files. Live Aspire 17 / DCP container teardown ordering under a real Docker `functional-retention` run is `NOT VERIFIED` here (offline host/eventing/DI verification only). |
| `BUG-02` | [test-reference-module-declarations.py:296-416,459-473,530-544,650-740](../../scripts/test-reference-module-declarations.py) | `python3 scripts/test-reference-module-declarations.py` | Exit `0`: validated 7-server inventory (EventStore 1, Memories 4, Tenants 2), stale-6/extra-8 refusals, 18 ACL refusal checks (including Tenants bound-workload deny ordering), and 24 manifest/security/malformed-input negative matrix checks (`PASS joint declaration set, readiness, routes, inventories and tasks`). |
| `BUG-03` | [PlatformRetentionSecretCleanupTests.cs](../../tests/Hexalith.Platform.Composition.Tests/PlatformRetentionSecretCleanupTests.cs), [test_reference_module_declarations.py](../../eng/test_reference_module_declarations.py) | `dotnet build tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release -p:TreatWarningsAsErrors=true`, `dotnet build apphost.cs -p:TreatWarningsAsErrors=true`, `dotnet ... -method` (19 retention methods on `PlatformAppModelTests`), `python3 -B -m unittest eng/test_reference_module_declarations.py -v`, `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py eng/test_current_catalog_view.py -v`, `python3 -B eng/verify-platform-pins.py` | All exit `0`: `PlatformRetentionSecretCleanupTests` (10 cases) + companion classes (**72/72**, 0 skips), existing `PlatformAppModelTests` retention suite (**63/63**, 0 skips), `eng/test_reference_module_declarations.py` (**5/5** under `python -O`), tuple/catalog unit tests (**21/21**), `verify-platform-pins.py` OK, `apphost.cs` build 0 errors. |
| `BUG-04` | N/A (both defects reproduced on `HEAD`) | Baseline reproductions above | Both defects reproduced on untouched `HEAD` `30ce5a65`; `BUG-01`–`BUG-03` apply in full. |

## Review

- **Level:** `medium` (independent two-pass review: spec-blind Pass 1 + contract/standards Pass 2 against `30ce5a65653795bd37622246f7503d1153771d0c`).
- **Reviewer target:** Default host `self` subagent on session model (fallback; no explicit `review_model` pinned).
- **Verdict:** **PASS after 1 fix pass** (initial review returned 2 verified Medium findings on the retention secret-cleanup path and 0 findings on the declaration matrix fix).
- **Resolved findings:**
  1. `PlatformRetentionProfile.ObserveAsync` post-cleanup `access.json` rewrite race and incomplete-observation write — fixed by gating `access.json` emission on `observation.IsComplete`, `cancellationToken.ThrowIfCancellationRequested()`, and `_cleanupGate`/`_cleanedUp`, with regression tests in `PlatformRetentionSecretCleanupTests`.
  2. `--validate-platform` preflight exiting without `builder.Build()` leaving temporary retention secrets on disk — fixed by registering an `AppDomain.CurrentDomain.ProcessExit` cleanup fallback during `Compose` and detaching it inside `CleanupTemporarySecrets()` (verified leak-free on build/dispose and preflight paths).
- **Coverage gaps:** Live Aspire 17 / DCP container teardown ordering relative to `ApplicationStopped` on a real Docker `functional-retention` run remains `NOT VERIFIED` in this offline verification run.
- **Rejected findings:** None.
