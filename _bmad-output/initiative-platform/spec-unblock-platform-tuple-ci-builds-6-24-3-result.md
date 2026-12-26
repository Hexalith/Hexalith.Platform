---
title: "Unblock Platform tuple CI and source release for Builds 6.24.3 (Parties 4.1.0)"
ticket: ""
source: "_bmad-output/initiative-platform/spec-unblock-platform-tuple-ci-builds-6-24-3.md"
status: built
interactive: true
review: "medium"
baseline_revision: "96645cb3b0b94bd599c117ce61d7b8c81d38dca8"
---

## Summary

Restored local Release tuple CI readiness on `main` for the Builds `v6.24.3` (`f2b7186a`) tuple without altering C# production code, test inventories, Builds pins, owner package locks, or declaration snapshots:

- Rewound `references/Hexalith.Tenants` from unreleased `a3b850cf` to tagged release `v8.2.6` (`f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6`).
- Regenerated [current-tuple-source.json](file:///home/administrator/projects/hexalith/platform/eng/current-tuple-source.json) from the exact staged Git tree via `eng/prepare_tuple_sources.py binding`.
- Appended verified release records for `parties 4.1.0` (`205316559c1527b1e679c745b4379cdee0a0856a`, 11 NuGet packages, 3 OCI indexes) and `conversations 2.6.1` (`8978540cfc6d8c561e17ec516a88b0f296bedbfd`, 5 NuGet packages, 2 OCI indexes) to [module-intake.json](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json) via `eng/module_intake.py add`.
- Committed the three tuple metadata changes locally on `main` as `e8e9c1b367d37271dc11ccc6bd095f68fd5cc5c6` (above spec commit `dcc3522cb22932833745336203e1e68fb4cd4e81` and `origin/main` baseline `96645cb3b0b94bd599c117ce61d7b8c81d38dca8`).

## Baseline Reproduction

Before editing any file, all five blockers named in the spec reproduced on `96645cb3` in Release against the verified Builds `6.24.3` tool (`UseHexalithProjectReferences=false`, clean `TMPDIR` without a `.git` ancestor):

- `PlatformAppModelTests.ActualDaprCliListenersAndTokensRemainServerScopedAsync` failed with `RouteCatalogValidationException: Route catalog rejected: tenants-create-run-tenant: invalid-operation-eligibility`.
- `PlatformCompleteEnvironmentTests.CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions` failed with `RouteCatalogValidationException: Route catalog rejected: tenants-create-run-tenant: invalid-operation-eligibility`.
- `PlatformAppModelTests.PackageModeResolvesReleasedSyntheticTenantExecutable` failed with a byte mismatch between `src/Hexalith.Platform.Composition/Declarations/tenants.json` and `references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json`.
- `PlatformCompleteEnvironmentTests.CompletePackageIntakeResolvesVerifiedReleasesAndRefusesMissingOrMismatchedInputs` failed with `unmatchedReleases` = `["parties 4.1.0", "conversations 2.6.1"]`.
- `PlatformCompleteEnvironmentTests.CompletePackageQualificationRefusesTamperedClosureAndMissingOrMismatchedLockEntries` failed with `parties/domain: released image 'registry.hexalith.com/parties:4.1.0' has no unique digest`.

## Verification & AC Proof

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| `REQ-01` | [references/Hexalith.Tenants](file:///home/administrator/projects/hexalith/platform/references/Hexalith.Tenants) (`f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6`) | `git -C references/Hexalith.Tenants rev-parse HEAD` & `sha256sum references/Hexalith.Tenants/module/hexalith.module-manifest.v2.json src/Hexalith.Platform.Composition/Declarations/tenants.json` | Commit equals `v8.2.6` (`f7c7b7e6...`); both declaration SHA-256 digests equal `16eb566f21800e1be434afaac6dd48fd70ce6052b43f8a0b276bb6ea69d66746`. |
| `REQ-02` | [current-tuple-source.json:12-15](file:///home/administrator/projects/hexalith/platform/eng/current-tuple-source.json#L12-L15), [current-tuple-source.json:21](file:///home/administrator/projects/hexalith/platform/eng/current-tuple-source.json#L21) | `python3 -B eng/test_current_tuple_source.py` & `verify_checkout(Path.cwd(), 'e8e9c1b367d37271dc11ccc6bd095f68fd5cc5c6')` | 17/17 unit tests passed; `verify_checkout` passed on `e8e9c1b3...`; `packageProvenanceSha256` unchanged (`8eaba8d4...`). |
| `REQ-03` | [references/Hexalith.Tenants](file:///home/administrator/projects/hexalith/platform/references/Hexalith.Tenants) (`f7c7b7e6...`) | Release `tuple-ci-current-suites.json` groups #7 (`ActualDaprCliListenersAndTokensRemainServerScopedAsync`, 5/5) and #29 (`CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions`, 13/13) on clean `HEAD` `e8e9c1b3` | Both groups passed with 0 failures, 0 skips, and no `RouteCatalogValidationException`. |
| `REQ-04` | [references/Hexalith.Tenants](file:///home/administrator/projects/hexalith/platform/references/Hexalith.Tenants) (`f7c7b7e6...`) | `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj --configuration Release --no-build -- --filter-method ...PackageModeResolvesReleasedSyntheticTenantExecutable` (+ 7 sibling `PlatformAppModelTests` selectors from `tuple-ci.yml`) | Passed 27/27 (0 failed, 0 skipped) on clean `HEAD` `e8e9c1b3`. |
| `REQ-05` | [module-intake.json:1114-1187](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L1114-L1187), [module-intake.json:1986-2030](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L1986-L2030), [module-intake.json:2073-2077](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L2073-L2077), [module-intake.json:2163-2167](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L2163-L2167) | `python3 -B eng/module_intake.py --check --against 96645cb3b0b94bd599c117ce61d7b8c81d38dca8`, `python3 -B eng/test_module_intake.py`, plus cross-check against GitHub release `hexalith-package-publication.v1.json` assets and `docker buildx imagetools inspect` | Exit 0; 25/25 unit tests passed; all 11 Parties and 5 Conversations package SHA-256 digests and all 5 OCI index digests match; `attestation: null`; `declarationSha256` matches `Declarations/provenance.json`. |
| `REQ-06` | [module-intake.json](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json) (append-only enforcement in `eng/module_intake.py`) | `python3 -B eng/test_module_intake.py` & negative tamper check altering `parties 4.0.1` commit in a scratch manifest against `96645cb3` | Refused with nonzero exit code (`parties 4.0.1: existing release entry is append-only`); 25/25 unit tests passed. |
| `REQ-07` | [module-intake.json:1114-1187](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L1114-L1187), [module-intake.json:1986-2030](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json#L1986-L2030) | Release `tuple-ci-current-suites.json` group #29 (`CompletePackageIntakeResolvesVerifiedReleasesAndRefusesMissingOrMismatchedInputs`, `CompletePackageQualificationRefusesTamperedClosureAndMissingOrMismatchedLockEntries`, 13/13) on clean `HEAD` `e8e9c1b3` | Passed 13/13 (0 failed, 0 skipped), confirming unique OCI index digest resolution and all negative controls. |
| `INV-1` | [module-intake.json](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json) (+130 / -0 lines) | `git diff 96645cb3..e8e9c1b3 --stat -- eng/module-intake.json` & `python3 -B eng/module_intake.py --check --against 96645cb3...` and `--against dcc3522c...` | Strictly append-only (+130 insertions, 0 deletions); both `--check` runs exited 0. |
| `INV-2` | [current-tuple-source.json](file:///home/administrator/projects/hexalith/platform/eng/current-tuple-source.json), [module-intake.json](file:///home/administrator/projects/hexalith/platform/eng/module-intake.json) | Generated solely by `eng/prepare_tuple_sources.py binding` and `eng/module_intake.py add`; verified by `eng/test_current_tuple_source.py` and `eng/module_intake.py --check` | Zero hand-edited bytes; generated outputs match exact Git objects, NuGet `.nupkg` bytes, and OCI image indexes. |
| `INV-3` | [references/Hexalith.Tenants](file:///home/administrator/projects/hexalith/platform/references/Hexalith.Tenants) | `git -C references/Hexalith.Tenants checkout --detach f7c7b7e6...` (no `--recursive`) & independent reviewer nested `.git` check under `references/*` | Zero nested submodules initialized beneath `references/*`. |
| `INV-4` | Preserved Builds `v6.24.3`, `eng/owner-packages.lock.json`, `Declarations/*`, suite profiles | `eng/verify-platform-pins.py`, `eng/owner_packages_lock.py --check`, `eng/test_owner_packages_lock.py` (12/12), `eng/builds_publication.py --revision HEAD`, `eng/run_tuple_ci.py --audit-only --suite <current\|base\|extensions>` (`dirty: False`, 34 projects), full Release suites + `qualify-signed-component.py` + 5 post-tuple `tuple-ci.yml` commands + `tests/catalog-builder/verify_{sdk_gates,catalog_builder,owner_package_lock_reader}.py` | `owner-packages.lock.json` current (24 packages); Release suites passed exact counts with 0 skips (`current: 488/488` across 35 groups, `base: 29/29` across 2 groups, `extensions: 27/27` across 2 groups); post-tuple tests passed (`43/43`, `154/154`, `27/27`, `237/237`, `13/13`); `CatalogBuilder` Release build 0 warnings/errors and all 3 catalog-builder verifiers passed (`355` gates, `consumerBindingVerified: true`, `22/22` reader cases). |
| `INV-5` | Hosted GitHub Actions workflows (`.github/workflows/tuple-ci.yml`, `.github/workflows/catalog-builder.yml`, source release) | Hosted `Platform tuple CI preflight`, `Catalog builder consumer binding`, and `Qualified Platform source release` (`v2.32.0`) on pushed `origin/main` HEAD | `NOT VERIFIED` locally (local changes are committed on `main` without pushing; hosted CI execution on `origin/main` remains mandatory before candidate or release acceptance). |

## Review

- **Level:** `medium` (independent two-pass review: spec-blind Pass 1 + contract/spec Pass 2).
- **Reviewer target:** Default host `self` subagent on the session model (fallback; no explicit `review_model` pinned).
- **Verdict:** `PASS` — 0 code, contract, or spec defects across Pass 1 and Pass 2.
- **Coverage gaps:** None. All three changed targets, all twelve assigned callers/contracts, `AGENTS.md`, diff, verification log, and spec were checked. The clean-tree checks deferred pre-commit (`verify_checkout`, `run_tuple_ci.py --audit-only` with `--require-recorded`, and the nine `PlatformPartiesRunProof` groups in `current` and `base`) were executed and verified green on committed `HEAD` `e8e9c1b3`.
- **Rejected findings:** None.
