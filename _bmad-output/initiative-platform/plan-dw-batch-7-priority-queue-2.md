---
title: 'Implement seven priority deferred-work items (L1884, L1967/L1978, L1980, L2004, L2008, L2279, L2283)'
type: bugfix
ticket: ''
created: '2026-12-14'
status: built
baseline_revision: '86e4ed3276b839f33fe4d1ff8def5160544d951e'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context:
  - _bmad-output/initiative-platform/deferred-work.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Seven actionable Platform-owned deferred-work defects remain open at the head of the untriaged priority queue across Composition lifecycle tests (`L1884`), test-environment provisioning hooks (`L1967`/`L1978`), Secrets Authority persistence (`L1980`), standalone Secrets Custody Dapr endpoint and `/ready` admission control (`L2004`, `L2008`), and hosted McpCli operator setup validation (`L2279`, `L2283`).

**Approach:** Implement each of the seven items fully in its own dedicated subagent, verify each item's build and targeted tests cleanly, mark the completed entry (and exact duplicates) in `_bmad-output/initiative-platform/deferred-work.md`, and commit each item separately on `main` referencing its ledger line(s). Record verified triage for all already-fixed and blocked/external items encountered between `L1808` and `L2283`.

**Success signal:** All seven items build cleanly with `-p:TreatWarningsAsErrors=true` (for C# changes) and pass every targeted test suite (plus new regression tests), each has its own clean commit on `main` referencing its deferred-work line(s), pre-existing dirty `eng/staging-foundation/*`, `walkthrough-s414-stage1-successor/`, and `references/*` submodules remain untouched, and `deferred-work.md` accurately reflects all completed and triaged items.

## Boundaries & Constraints

**Always:**
- Stage and commit only each item's own changed files plus `_bmad-output/initiative-platform/deferred-work.md`; leave pre-existing dirty `eng/staging-foundation/*`, `_bmad-output/initiative-platform/walkthrough-s414-stage1-successor/`, and all `references/*` submodule gitlinks untouched.
- Stay infrastructure-agnostic in `src/`; never reference `infrastructure/Hexalith.Platform.Custody.Dapr*` from `src/` or touch `eng/ext-secrets-1/local-transport/`.
- Use xUnit v3 (`-- --filter-class` / `--filter-method`), Shouldly, and NSubstitute in C# tests; keep new C# types file-scoped and `sealed` or `record`.
- Never interpolate credentials, tokens, or untrusted secret values into error messages; use constant refusal codes in Python verifiers.
- Preserve existing public contracts, CLI/env interfaces of `eng/test-environment-provisioning/{suite.py,startup-verify.sh}`, and `eng/mcpcli-operator-setup/{evidence/,preparation-status.json,v1/}`.

**Never:**
- Edit external submodules under `references/*` or hand-edit generated locks/declarations.
- Add new `.csproj` files (closed inventory in `eng/test_current_catalog_view.py`) or modify/rename tracked methods in `eng/tuple-ci-*-suites.json`.
- Weaken existing fail-closed storage checks (`CorruptMissingOrOversizedStorageNeverReturnsCachedOrEmptyAuthority`), audit archive rollover, or `/ready` timeout/cancellation/retirement invariants.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| DW-L1884 | Peer `StartAsync` fails after issuing a `RunId` | `CompositionStartResult` with non-empty `RunId` and non-`Success` `ExitCode` | `RunId` is added to `owned` before asserting `ExitCode == Success` so `finally` cleanup retries it | Assertion fails with `RunId` already tracked |
| DW-L1967 | Non-live provisioning hook execution | `suite.py` with `lifecycle-success`, `lifecycle-failure`, `lifecycle-timeout`, two-peer `descriptor-isolation` against fake RESP server; `startup-verify.sh` with valid/invalid `HEXALITH_G4_RUN_ID` and `--fail-after-readiness` | Expected TRX/JSON outputs and exit codes (`0`, `1`, `42`) verified deterministically without Docker/live env | Non-zero exit on invalid run ID or failure branch |
| DW-L1980 | Genesis `AuthorityRepository` interrupted before or after `Save` | (a) Crash before genesis `Save`; (b) crash after genesis `Save` before `initialized` marker; (c) `authority.json` deleted after `initialized` marker committed | (a) Next open initializes cleanly; (b) next open loads `authority.json` and durably writes `initialized` marker; (c) fails closed (`InvalidOperationException`) | Fail closed only when `initialized` exists without `authority.json` |
| DW-L2004 | Standalone custody Dapr HTTP endpoint resolution | Default (unset), nondefault `DAPR_HTTP_PORT`, explicit `DAPR_HTTP_ENDPOINT`, non-loopback or invalid scheme | Both `AuthenticatedSecretsInvoker` `HttpClient.BaseAddress` and `DaprClientBuilder().UseHttpEndpoint(...)` use the identical validated loopback HTTP URI ending in `/` | Fail closed with `InvalidOperationException` on non-loopback/invalid URI |
| DW-L2008 | Concurrent `/ready` requests exceed admission bound while authority hangs | `> maxConcurrent` concurrent `CustodyBinding.ReadyAsync` calls against hanging authority | Excess calls return `false` (`503`) immediately without invoking `GetCurrentProfileAsync`; slots stay held across caller timeout until underlying tasks finish, then release cleanly | Non-queuing immediate `false` on saturation |
| DW-L2279 | Hosted McpCli setup with mismatched `operatorSubject` | `profile['operatorSubject'] != plan['operatorSubject']` or `review['operatorSubject'] != profile['operatorSubject']` | `prepare.validate_profile` / `seed.validate` / `seed.verify_review` refuse mismatch; matching subjects pass | Fail closed with `operator-subject-mismatch` refusal |
| DW-L2283 | Hosted McpCli operator packet with undeclared secret refs in `environment` or non-`secretKeyRef` shapes | Undeclared secret in `environment` docs or in `volumes[].secret.secretName`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef.name`, `imagePullSecrets[].name` | `prepare` traverses `docs`, `components`, and `environment` across all secret reference shapes and refuses undeclared secret names or missing keys | Fail closed with `undeclared-secret-reference` refusal |

</frozen-after-approval>

## Code Map

- `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRunLifecycleTests.cs` (L47–50, L141–227) -- L1884: registers `peer.RunId` after asserting `startedPeer.Result.Outcome.ExitCode`. Extract small helper to track `startedPeer.RunId` before assertion and add offline unit test; not in `eng/tuple-ci-*-suites.json`.
- `eng/test-environment-provisioning/suite.py` (L1–111), `startup-verify.sh` (L1–7), `manifest.v2.json` -- L1967/L1978: add `eng/test-environment-provisioning/test_hooks.py` using stdlib `unittest`, in-process `socketserver.TCPServer` fake RESP server, and `subprocess`. Do not alter hook CLI/env contracts or `manifest.v2.json`.
- `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs` (L109–124) & `tests/Hexalith.Platform.Secrets.Authority.Tests/AuthorityRepositoryTests.cs` (L58–99) -- L1980: `LockedAsync` writes `initialized` before genesis `Save`. Reorder to genesis `Save` first, then durable `initialized` marker + `FlushDirectory`, and self-heal missing `initialized` when `File.Exists(path)`. Reuse `WriteAtomicFile`, `FlushDirectory`, `FailingFlushRepository`.
- `src/Hexalith.Platform.Secrets.Custody/Program.cs` (L14–17) & `tests/Hexalith.Platform.Secrets.Custody.Tests/` -- L2004: hardcoded `http://127.0.0.1:3500/` on `HttpClient` while `DaprClientBuilder` reads SDK config. Resolve once via `Dapr.DaprDefaults.GetDefaultHttpEndpoint(builder.Configuration)` in a small helper, validate loopback HTTP + trailing `/`, and pass to both `HttpClient.BaseAddress` and `DaprClientBuilder().UseHttpEndpoint(...)`.
- `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` (L8–96) & `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyTests.cs` (L160–270) -- L2008: add finite non-queuing `SemaphoreSlim` admission gate in `ReadyAsync` held until the underlying `GetCurrentProfileAsync` task finishes (modeled on `AdministratorChannelTokenReader` / `PermittedReferencesStartup`). Reuse `HangingCustodyAuthority`.
- `eng/mcpcli-operator-setup/prepare.py` (L114–115, L199–214), `seed.py` (L29–33, L88–100), `test_prepare.py`, `test_seed.py`, `test_guard_matrix.py` -- L2279 & L2283: validate `operatorSubject` alignment across `profile`, `plan`, and `review` (L2279), and scan `docs`, `components`, and `environment` across `secretKeyRef`, `volumes[].secret`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef`, and `imagePullSecrets` (L2283). Do not touch `evidence/`, `preparation-status.json`, or `v1/`.

## Tasks & Acceptance

**Execution:**
- [x] `tests/Hexalith.Platform.Composition.Tests/PlatformLocalRunLifecycleTests.cs`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 1 (L1884):** Track `startedPeer.RunId` in `owned` before readiness/exit-code assertions via a small testable helper, add offline unit test proving failed startup `RunId` is tracked, mark `L1884` done, and commit separately. -- Ensures failed peer startup teardown is never skipped.
- [x] `eng/test-environment-provisioning/test_hooks.py`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 2 (L1967 / L1978):** Add non-live `unittest` suite covering `suite.py` (`lifecycle-success`, `lifecycle-failure`, `lifecycle-timeout`, two-peer `descriptor-isolation`) and `startup-verify.sh` (valid/invalid `HEXALITH_G4_RUN_ID`, normal exit 0, `--fail-after-readiness` exit 42), mark `L1967` and `L1978` done, and commit separately. -- Exercises lifecycle hooks without Docker/live env.
- [x] `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs`, `tests/Hexalith.Platform.Secrets.Authority.Tests/AuthorityRepositoryTests.cs`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 3 (L1980):** Commit genesis `authority.json` before writing+fsyncing `initialized`, self-heal missing `initialized` on existing `authority.json` load, add crash-window and post-commit deletion tests, mark `L1980` done, and commit separately. -- Eliminates permanently wedged marker-only directory on genesis crash.
- [x] `src/Hexalith.Platform.Secrets.Custody/Program.cs`, `src/Hexalith.Platform.Secrets.Custody/CustodyDaprEndpoint.cs`, `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyDaprEndpointTests.cs`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 4 (L2004):** Resolve and validate loopback HTTP Dapr endpoint via `DaprDefaults.GetDefaultHttpEndpoint(builder.Configuration)` and apply it to both `HttpClient.BaseAddress` and `DaprClientBuilder().UseHttpEndpoint(...)`; add default/nondefault/refusal unit tests, mark `L2004` done, and commit separately. -- Prevents split Dapr client ports under nondefault configuration.
- [x] `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs`, `tests/Hexalith.Platform.Secrets.Custody.Tests/CustodyTests.cs`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 5 (L2008):** Add finite non-queuing `SemaphoreSlim` admission bound to `CustodyBinding.ReadyAsync` held until underlying profile probe completion (even after caller timeout), add saturation and post-completion release tests with `HangingCustodyAuthority`, mark `L2008` done, and commit separately. -- Bounds concurrent lingering work on unauthenticated `/ready`.
- [x] `eng/mcpcli-operator-setup/prepare.py`, `eng/mcpcli-operator-setup/seed.py`, `eng/mcpcli-operator-setup/test_prepare.py`, `eng/mcpcli-operator-setup/test_seed.py`, `eng/mcpcli-operator-setup/test_guard_matrix.py`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 6 (L2279):** Require `plan['operatorSubject'] == profile['operatorSubject']` in `seed.validate` / `prepare.validate_profile` and verify `review['operatorSubject']` when present in `seed.verify_review`, add mismatch refusal tests, mark `L2279` done, and commit separately. -- Prevents reviewing a different operator subject than the private seed plan.
- [x] `eng/mcpcli-operator-setup/prepare.py`, `eng/mcpcli-operator-setup/test_prepare.py`, `eng/mcpcli-operator-setup/test_guard_matrix.py`, `_bmad-output/initiative-platform/deferred-work.md` -- **Item 7 (L2283):** Scan `docs`, `components`, and `environment` across `secretKeyRef`, `volumes[].secret`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef`, and `imagePullSecrets` against declared external/private secrets, add refusal and valid-ref tests, mark `L2283` done, and commit separately. -- Closes undeclared environment secret dependency bypasses.
- [x] `_bmad-output/initiative-platform/deferred-work.md` -- Record verified `status: superseded (2026-12-14)` for already-fixed items and `triage: skipped 2026-12-14 (blocked)` for blocked/external/live-only items encountered between `L1808` and `L2283`, and commit triage separately. -- Keeps the ledger accurate and auditable.

**Acceptance Criteria:**
- DW-L1884: WHEN `StartAsync` returns a non-empty `RunId` with a non-`Success` exit code, `PlatformLocalRunLifecycleTests` shall record that `RunId` in `owned` prior to asserting exit code.
- DW-L1967: WHEN `python3 -B -m unittest discover -s eng/test-environment-provisioning -p 'test_*.py' -v` runs without Docker or `HEXALITH_PLATFORM_LIFECYCLE_LIVE`, all `suite.py` profile branches and `startup-verify.sh` branches shall execute and pass deterministically.
- DW-L1980: WHEN `AuthorityRepository` crashes after writing genesis `authority.json` but before writing `initialized`, the next open shall recover and persist `initialized`; WHEN `authority.json` is missing after `initialized` exists, the repository shall fail closed.
- DW-L2004: WHEN `DAPR_HTTP_PORT` or `DAPR_HTTP_ENDPOINT` configures a nondefault loopback endpoint, standalone `Hexalith.Platform.Secrets.Custody` shall configure both `AuthenticatedSecretsInvoker`'s `HttpClient` and `DaprClient` with that identical endpoint and refuse non-loopback/non-HTTP values.
- DW-L2008: WHEN concurrent `CustodyBinding.ReadyAsync` calls exceed the configured admission limit while probes are in flight (including past caller timeout), excess calls shall return `false` immediately without invoking the authority, and slots shall free once underlying probes finish.
- DW-L2279: WHEN `profile['operatorSubject']` differs from `plan['operatorSubject']` or `review['operatorSubject']`, `prepare.py` / `seed.py` shall refuse fail-closed.
- DW-L2283: WHEN an `environment` document or any `secretKeyRef`, `volumes[].secret`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef`, or `imagePullSecrets` entry references an undeclared secret (or missing key), `prepare.py` shall refuse fail-closed.

## Implementation Notes

- **Item 1 (L1884):** Committed `5457f1a2e3b9c1b35b8ad478dced5431e3b56ce1`. Extracted `RequireStartedPeer` in `PlatformLocalRunLifecycleTests.cs` to record non-whitespace `startedPeer.RunId` before asserting `ExitCode == ToolExitCode.Success` and non-null `Session`; added 2 offline unit tests (`3` passed, `1` live-gated skipped, `0` failed).
- **Item 2 (L1967 / L1978):** Committed `c53284466d2d79741d15715d1d6b60ce85721d9e`. Added `eng/test-environment-provisioning/test_hooks.py` (`11/11` passing in 1.16s without Docker/live env) covering `startup-verify.sh` and `suite.py` (`lifecycle-success`, `lifecycle-failure`, `lifecycle-timeout`, positive/negative two-peer `descriptor-isolation`, and contract refusals against an in-process fake RESP TCP server).
- **Item 3 (L1980 / R23B-3):** Committed `9211c810b99a8f0cb5002c8575d6c8b38aaf4cf3`. Reordered genesis in `AuthorityRepository.cs` to durably `Save` `authority.json` before writing+fsyncing `initialized`, self-healing missing `initialized` on existing snapshot load while preserving fail-closed `IOException("Authority state is missing.")` (required by `AuthorityHttp.cs:78` 503 mapping and `CorruptMissingOrOversizedStorageNeverReturnsCachedOrEmptyAuthority`). Added 8 regression cases (`111/111` `Secrets.Authority.Tests` passing, 0 warnings).
- **Item 4 (L2004 / R23B-8):** Committed `25cb0bc94a89fd0117d03c0ef444db9021bfaa49`. Added `CustodyDaprEndpoint.cs` resolving via `DaprDefaults.GetDefaultHttpEndpoint(configuration)` with strict loopback HTTP validation and constant refusal messages; wired `Program.cs` so both `AuthenticatedSecretsInvoker` and `DaprClient` share the identical validated endpoint. Added 66 unit/integration cases (`158/158` `Secrets.Custody.Tests` passing, 0 warnings in Debug and Release).
- **Item 5 (L2008 / R23B-9):** Committed `9c481c3a144f479401b49e3ab3ac96888a021dc3`. Enforced finite non-queuing `SemaphoreSlim` admission bound (`DefaultMaxConcurrentReadyProbes = 4`, configurable `>= 1`) on `CustodyBinding.ReadyAsync` held across `GetCurrentProfileAsync` and `ResolveAsync` until underlying task completion (including past caller timeout/cancellation) with deterministic fault observation. Added 15 regression cases (`173/173` `Secrets.Custody.Tests` passing, 0 warnings in Debug and Release).
- **Item 6 (L2279):** Committed `7b3215ab837d1de14e552a950c8cc554c7a90f36`. Enforced `operatorSubject` alignment across `profile`, private seed `plan`, and `review` in `prepare.py` and `seed.py` with constant `'operator-subject-mismatch'` refusal and zero subject leakage (`11/11` `test_prepare.py`, `7/7` `test_seed.py`, `11/11` `test_guard_matrix.py`).
- **Item 7 (L2283):** Committed `8401f46e6e5ab6896865e4aed522bda6394d40de`. Added `validate_secret_references` in `prepare.py` traversing `docs`, `components`, and `environment` across `secretKeyRef`, `volumes[].secret`, `volumes[].projected.sources[].secret`, `envFrom[].secretRef`, and `imagePullSecrets`, enforcing explicit `ExternalSecret`/`privateSecretFiles` declarations with constant `'undeclared-secret-reference'` refusal (`15/15` `test_prepare.py`, `7/7` `test_seed.py`, `12/12` `test_guard_matrix.py`).
- **Ledger Triage:** Committed `c4d2b66e83cc2a80deee59b80fda2e934f016575`. Recorded verified `status: superseded (2026-12-15)` for 13 already-fixed items and `triage: skipped 2026-12-15 (blocked)` for 61 blocked/external/live-only/planning items encountered between `L1808` and `L2275`, leaving `261` untriaged open items remaining (next open: `L2389`).

## Plan Change Log

## Review Triage Log

### Pass 1 (`quick` lens — `high: 1, medium: 2, low: 0, false: 1, maybe-false: 0`)

| # | Location | Verdict | Route | Evidence |
|---|----------|---------|-------|----------|
| 1 | `src/Hexalith.Platform.Secrets.Custody/CustodyBinding.cs` (`DaprPlatformHmacBinding.cs:56-62`, `SecretsDapr.cs:186-190`) | `medium` | `defer` | Verified real on pre-existing files outside this diff: `IDaprPlatformHmacAuthority.GetCurrentProfileAsync` default method (`DaprPlatformHmacBinding.cs:56-62`) and `SecretsDaprSession.CallCoreAsync` (`SecretsDapr.cs:186-190`) return `WaitAsync(budget.Token)` so the outer task completes early as Canceled if a synchronous authority or non-cancelling invoker hangs. Production `AuthenticatedSecretsInvoker` honors `budget.Token` natively, and `CustodyBinding.ReadyAsync` must keep passing `budget.Token` per `Readiness_EnforcesShorterConfiguredCallTimeoutAndPropagatesCallerCancellation`. Appended new entry to `_bmad-output/initiative-platform/deferred-work.md`. |
| 2 | `eng/mcpcli-operator-setup/prepare.py:186-235` | `high` | `patch` | Verified real: `_collect_secret_references` computed `is_configmap = node.get('kind') == 'ConfigMap'` on every nested dict and skipped `volumes`, `envFrom`, and `imagePullSecrets`, allowing nested `"kind": "ConfigMap"` inside `spec.template.spec` to bypass validation. Patched in commit `12ee76b670a77f1a0d89e3367fe7bd58eb68f825` by restricting `data`/`binaryData` skipping to top-level `ConfigMap` manifests (`top_level=True`) and never skipping `volumes`/`envFrom`/`imagePullSecrets`, with regression test `test_nested_kind_configmap_cannot_bypass_secret_validation`. |
| 3 | `src/Hexalith.Platform.Secrets.Custody/CustodyDaprEndpoint.cs:66-83` | `medium` | `patch` | Verified real: `System.Uri` canonicalizes RFC 3986 dot-segment paths (`/.`, `/..`, `/extra/..`) to `AbsolutePath == "/"`, so `Validate(Uri)` accepted them despite the no-path contract. Patched in commit `2c9e7c56aa26788c39cb715b4143c23bea077721` by adding `HasNoRawPathSegment(endpoint.OriginalString)` and 8 dot-segment refusal test cases in `CustodyDaprEndpointTests.cs`. |
| 4 | `src/Hexalith.Platform.Secrets.Authority/AuthorityRepository.cs:122` vs `plan-dw-batch-7-priority-queue-2.md` | `false` | `reject` | Plan-only text finding naming no defect in code: `AuthorityRepository.cs:122` rightly preserves `IOException("Authority state is missing.")` required by `AuthorityHttp.cs:78` HTTP 503 mapping and `CorruptMissingOrOversizedStorageNeverReturnsCachedOrEmptyAuthority` (`AuthorityRepositoryTests.cs:70-72`), as already documented in `Implementation Notes`. |

## Design Notes

- **Item 3 (`AuthorityRepository.cs`):** Write genesis `authority.json` atomically (`Save(path, state, latestArchive: null)`), then write+fsync `initialized` + `FlushDirectory`. On load when `File.Exists(path)` and `!File.Exists(marker)`, durably write+fsync `initialized` + `FlushDirectory` before returning or mutating so post-genesis crash self-heals while post-commit snapshot loss (`!File.Exists(path) && File.Exists(marker)`) remains fail-closed.
- **Item 5 (`CustodyBinding.cs`):** Use `SemaphoreSlim` (`Wait(0)` non-queuing) and release the slot in a continuation attached to the underlying `GetCurrentProfileAsync` task (`ContinueWith` or wrapper `try/finally` after observing/finishing the task) so timed-out callers cannot leak slots or stack unbounded background probes.

## Verification

**Commands:**
- `dotnet build tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -p:TreatWarningsAsErrors=true && dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -- --filter-class Hexalith.Platform.Composition.Tests.PlatformLocalRunLifecycleTests` -- expected: 0 warnings; non-live lifecycle tests pass (live test cleanly skipped without `HEXALITH_PLATFORM_LIFECYCLE_LIVE=1`).
- `python3 -B -m unittest discover -s eng/test-environment-provisioning -p 'test_*.py' -v` -- expected: all hook unit tests pass with exit code 0.
- `dotnet build tests/Hexalith.Platform.Secrets.Authority.Tests/Hexalith.Platform.Secrets.Authority.Tests.csproj -p:TreatWarningsAsErrors=true && dotnet test --project tests/Hexalith.Platform.Secrets.Authority.Tests/Hexalith.Platform.Secrets.Authority.Tests.csproj` -- expected: 0 warnings; all Authority tests pass.
- `dotnet build tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj -p:TreatWarningsAsErrors=true && dotnet test --project tests/Hexalith.Platform.Secrets.Custody.Tests/Hexalith.Platform.Secrets.Custody.Tests.csproj` -- expected: 0 warnings; all Custody tests pass.
- `python3 -B -m unittest discover -s eng/mcpcli-operator-setup -p 'test_prepare.py' -v && python3 -B -m unittest discover -s eng/mcpcli-operator-setup -p 'test_seed.py' -v && python3 -B -m unittest discover -s eng/mcpcli-operator-setup -p 'test_guard_matrix.py' -v` -- expected: all McpCli operator-setup tests pass with exit code 0.
