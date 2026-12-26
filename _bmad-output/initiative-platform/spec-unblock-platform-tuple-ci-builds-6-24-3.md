---
title: Unblock Platform tuple CI and source release for Builds 6.24.3 (Parties 4.1.0)
source: https://github.com/Hexalith/Hexalith.Parties/actions/runs/51962204148
references:
  - eng/tuple-source-preparation.md
  - docs/package-catalog-qualification.md
  - docs/contracts/module-intake-v1.md
  - docs/current-tuple-preparation.md
  - _bmad-output/initiative-platform/plan-parties-bug-5-tuple-intake.md
---

## Intent & Invariants

Restore exact-source `Platform tuple CI preflight` on `main` for the already-adopted Builds `v6.24.3` tuple (`parties: 4.1.0`, `conversations: 2.6.1`, `tenants: 8.2.6`, `eventstore: 7.6.0`) so `Qualified Platform source release` can publish a new Platform source tag after `v2.31.0` (`e942adf4`) and unblock `Hexalith.Parties` `prepare-native-build` (`HXW013`). Both reproduced blockers on `HEAD` (`96645cb3`) stem from post-adoption metadata drift: `references/Hexalith.Tenants` advanced to unreleased `a3b850cf` (introducing `create-run-tenant` / `disable-run-tenant` with `service-only` eligibility incompatible with pinned `Hexalith.EventStore.Contracts 7.6.0` and drifting from the released `v8.2.6` declaration), and `eng/module-intake.json` lacks verified intake records for `parties 4.1.0` and `conversations 2.6.1`.

- **INV-1:** The Platform repository shall never edit, reorder, or delete any existing entry in `eng/module-intake.json`; every intake update shall remain strictly append-only against `HEAD`.
- **INV-2:** The Platform repository shall never hand-edit generated tuple locks or owner declaration snapshots; every binding or intake update shall be produced by its owning script in `eng/` from exact Git objects, published NuGet archives, and published OCI image indexes.
- **INV-3:** The Platform repository shall never initialize nested submodules beneath `references/*` (`HXW003`).
- **INV-4:** The Platform repository shall preserve the Builds `v6.24.3` (`f2b7186a`) catalog selection, `eng/owner-packages.lock.json` (24 verified packages), `Declarations/provenance.json`, and all existing suite inventory totals (`current: 488`, `base: 29`, `extensions: 27`, zero skips).
- **INV-5:** Local builds and unit tests shall never be reported as hosted CI, candidate, or runtime acceptance; publishing a new Platform source tag requires both hosted `Platform tuple CI preflight` and `Catalog builder consumer binding` to pass on the exact `main` HEAD.

**Out of scope:**
- Adopting `Hexalith.EventStore v7.7.0` or an unreleased `Hexalith.Builds` commit (no Builds release selects `7.7.0`, and `Hexalith.Parties` targets `v6.24.3`).
- Editing `Hexalith.Parties` or bumping its `references/Hexalith.Platform` gitlink before the new Platform tag is published.
- Changing any C# production behavior, test suite counts, or image attestation policies (`attestation` remains `null` for unattested owner images).

**Must not change:**
- Pinned Builds `v6.24.3` (`f2b7186a`), `references/Hexalith.EventStore` (`da3f8ac97`, required for Memories bound-stream-read receiver declarations), `references/Hexalith.Parties` (`20531655`, `v4.1.0`), `eng/builds-tool.lock.json`, `eng/owner-packages.lock.json`, and `src/Hexalith.Platform.Composition/Declarations/*`.
- All existing refusal paths for invalid route eligibility, unrecorded intake releases, mismatched commits, mismatched declaration hashes, or tampered locks.

## Requirements

- **REQ-01:** WHEN Platform resolves direct owner checkouts for the Builds `v6.24.3` tuple, the `references/Hexalith.Tenants` gitlink shall select tagged release `v8.2.6` (`f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6`), whose declaration bytes match `src/Hexalith.Platform.Composition/Declarations/tenants.json` (`16eb566f21800e1be434afaac6dd48fd70ce6052b43f8a0b276bb6ea69d66746`).
- **REQ-02:** WHEN `eng/current-tuple-source.json` is validated against the committed Platform tree, `eng/current-tuple-source.json` shall bind the exact Git object identities of all four owner gitlinks (including `tenants` at `f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6` with declaration SHA-256 `16eb566f21800e1be434afaac6dd48fd70ce6052b43f8a0b276bb6ea69d66746`) and the unchanged `packageProvenanceSha256`.
- **REQ-03:** WHEN Release `Hexalith.Platform.Composition` composes a source-mode environment and validates the generated routing catalog against Builds `v6.24.3` (`Hexalith.EventStore.Contracts 7.6.0`), `PlatformRoutingCatalog.Generate` shall accept the generated catalog without `RouteCatalogValidationException` (`invalid-operation-eligibility`).
- **REQ-04:** WHEN Release `Hexalith.Platform.Composition` validates package-mode synthetic tenant resolution, the released Tenants manifest snapshot and synthetic-tenant executable shall match the direct `references/Hexalith.Tenants` checkout byte-for-byte.
- **REQ-05:** WHEN `eng/module-intake.json` is validated for the Builds `v6.24.3` tuple, `eng/module-intake.json` shall append one verified release record for `parties 4.1.0` (`205316559c1527b1e679c745b4379cdee0a0856a`) and one verified release record for `conversations 2.6.1` (`8978540cfc6d8c561e17ec516a88b0f296bedbfd`), each recording its published NuGet `.nupkg` SHA-256 digests, published OCI image index digests, release evidence URLs, `attestation: null`, and exact declaration classification matching `Declarations/provenance.json`.
- **REQ-06:** IF any prior release entry, repository mapping, or shared working-baseline version map in `eng/module-intake.json` is altered, THEN `eng/module_intake.py --check --against <base>` shall refuse with a nonzero exit code.
- **REQ-07:** WHEN `CompletePackageIntakeResolvesVerifiedReleasesAndRefusesMissingOrMismatchedInputs` and `CompletePackageQualificationRefusesTamperedClosureAndMissingOrMismatchedLockEntries` execute against the updated repository, every executable owner in `Declarations/provenance.json` (including `parties 4.1.0` and `conversations 2.6.1`) shall resolve to its unique verified OCI index digest while missing, mismatched, and tampered negative controls continue to refuse.

| Target | Required identity / condition | Failure if violated |
| --- | --- | --- |
| `references/Hexalith.Tenants` | `v8.2.6` (`f7c7b7e6d1bee245c89ba09f8a8ef492aceea8d6`), declaration `16eb566f…` | `test-7` `invalid-operation-eligibility`; `PackageModeResolvesReleasedSyntheticTenantExecutable` byte mismatch |
| `eng/current-tuple-source.json` | Generated from exact Git tree (`git write-tree`) matching all 4 owner gitlinks | `resolve-sources` `read_selection` / `verify_checkout` refusal |
| `eng/module-intake.json` → `parties 4.1.0` | Commit `20531655…`, 11 NuGet packages, 3 OCI indexes (`parties`, `parties-mcp`, `parties-ui`), declaration `a02a5e6c…` | `CompletePackageIntake…` unmatched `parties 4.1.0`; `CompletePackageQualification…` missing digest |
| `eng/module-intake.json` → `conversations 2.6.1` | Commit `8978540c…`, 5 NuGet packages, 2 OCI indexes (`conversations`, `conversations-api`), declaration `e9c7fe58…` | `CompletePackageIntake…` unmatched `conversations 2.6.1` |

## Verification

1. **Metadata, intake, lock, and pin guards (REQ-01, REQ-02, REQ-05, REQ-06, INV-1..INV-4):**
   - Run `python3 -B eng/module_intake.py --check --against <baseline_revision>` and `python3 -B eng/test_module_intake.py`; cross-check the 11 Parties and 5 Conversations package SHA-256 digests against their published `hexalith-package-publication.v1.json` release assets and the 5 OCI index digests against `docker buildx imagetools inspect`.
   - Run `python3 -B eng/test_current_tuple_source.py`, `python3 -B -c "import sys; from pathlib import Path; sys.path.insert(0, 'eng'); from current_tuple_source import verify_checkout; verify_checkout(Path.cwd(), '<head_sha>')"`.
   - Run `python3 -B eng/verify-platform-pins.py`, `python3 -B eng/owner_packages_lock.py --check`, `python3 -B eng/test_owner_packages_lock.py`, and `python3 -B eng/builds_publication.py --revision HEAD`.
   - Run `python3 -B eng/run_tuple_ci.py --audit-only --suite <suite> --evidence <fresh-dir>` for `current`, `base`, and `extensions`.
2. **Release test seams matching `tuple-ci.yml` (REQ-03, REQ-04, REQ-07, INV-4):**
   - Build `Hexalith.Platform.slnx` in Release with `-p:UseHexalithProjectReferences=false`, `-p:HexalithBuildsRoot=references/Hexalith.Builds`, and the lock-verified published `HexalithBuildsPublishedToolRoot`, using a clean `TMPDIR` without stray `.git` markers.
   - Execute the reproduced failing tests and full suites with zero skips and exact counts (`current: 488`, `base: 29`, `extensions: 27`), specifically verifying:
     - `PlatformAppModelTests.ActualDaprCliListenersAndTokensRemainServerScopedAsync` (`tuple-ci-current` group #7)
     - `PlatformCompleteEnvironmentTests.CompleteSourceCompositionBindsAllSevenMvpModulesConversationsRealmCatalogAndExtensions`, `CompletePackageIntakeResolvesVerifiedReleasesAndRefusesMissingOrMismatchedInputs`, and `CompletePackageQualificationRefusesTamperedClosureAndMissingOrMismatchedLockEntries` (`tuple-ci-current` group #29)
     - `PlatformAppModelTests.PackageModeResolvesReleasedSyntheticTenantExecutable` and the remaining post-tuple Release test commands in `.github/workflows/tuple-ci.yml`
   - Run `tests/catalog-builder/verify_sdk_gates.py`, `verify_catalog_builder.py`, and `verify_owner_package_lock_reader.py` against fresh scratch evidence directories.
3. **Hosted CI and source release qualification (INV-5):**
   - After landing on `origin/main`, confirm both `Platform tuple CI preflight` (`resolve-sources`, `host-evidence`, `tuple`, `tuple-verdict`) and `Catalog builder consumer binding` (`consumer-binding`) pass on the exact `main` HEAD, and confirm `Qualified Platform source release` publishes the new Platform tag (`v2.32.0`) carrying Builds `v6.24.3` / Parties `4.1.0`.
