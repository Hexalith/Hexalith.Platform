---
title: "Rehearse the released Registry binding offline"
ticket: 11
status: built
interactive: false
review: high
review_model: "session model"
baseline_revision: "2e8a69271a1190081e199b29f4e524e7ba1e68be"
---

## Scope and input reconciliation

Platform branch `registry-13-11-offline` retains the implementation from `ec31c144` and the later shipping tuple. The initial isolated rehearsal passed five startup cases and four joined tests per mode. It did not independently verify the standalone writer or either compiled actor startup. See the [reproduction guide](../../../../../docs/package-catalog-qualification.md#works-registry-offline-rehearsal) and [input helper](../../../../../eng/prepare_registry_rehearsal.sh).

- Works 13.10 uses review base `f52027da10aa4ae0c4f3f605bd77339b50854c4d` plus the six-file patch with SHA-256 `ba029f33c3fe4a26d5bcb665ae77450bc1642056087fe27e1d11e3d7f50c62f0`. The disposable commit is `dd9e418155152473615bfa30c990529276ba56f0`, tree `5b26cffe51ce5cbe212add033bb6662989817dec`. The detached 13.1 input lacks the caller cases. Works main has different caller diagnostics, tests and verifier changes. Preserve both. The helper also selects the direct Parties gitlink `48760d1d822e7b7d8fc817e9addb87adb7eea314`.
- EventStore 13.9 uses the committed successor `25f11e44ef5eedc2f5b468e6521bcb990d679084`, tree `2b1e3d5b9f293d3832b5c15d370f8db3be6252e8`. Its binary diff from its parent hashes to `461f43afe9485bb9199ea262ecc9aa6d0169c432ac4c77d21b34c2f4f9c10f06`. The earlier uncommitted diff has a different hash. Rechecked this commit against the six 13.9 classes. Effect identity, restricted gateway, archive, status, receipt and retention passed 23, 43, 12, 36, 27 and 18 tests respectively, with zero skips. LiveSidecar compiled only.
- Builds `bdd9c38a72ce734356d5b3eab053025baf7a60c4` supplies the opt-in Server and Contracts catalog entries. Platform keeps shipping gitlinks Works `c3845823`, EventStore `339addc2` and Builds `7077a301`. The disposable package versions are EventStore 99.0.0 and Works 99.0.1. No source was adopted.
- The separate 13.10 G5 check refused the pinned IntegrationTests dependency set. The known YamlDotNet 18.1.1 audit issue remains open. A scratch-only 18.1.2 selection passed 15 policy, 22 golden and four harness cases with zero skips. The 19 verifier tests passed. Old readers remain incompatible and must be excluded before any future writer clearance.

## Verification & AC Proof

All paths below are relative to Platform. Run the [ticket commands](story-rehearse-the-released-registry-binding-offline.md#verification) in fresh direct-only copies under `run-with-temp` on Linux with .NET SDK 11.0.100. The reports carry no runtime or candidate acceptance.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| E13-REQ-01 — Binding | src/Hexalith.Platform.Composition/PlatformEventStoreExtensionBindings.cs:178, WorksPreviewModel.cs:420, src/Hexalith.Platform.EventStoreHost/WorksRegistryWriter.targets:4 | Release rehearsal and independent executable build | The project-reference rebuild produced different bytes. The standalone package import matched Server and Contracts and selected packaged Reactor and Projections. |
| E13-REQ-01 — Parity | tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Gateway.cs:120,225 | Five selected Identity methods per mode | Five source and five package tests passed with no skips. Both matched the single prebuild observation on all twenty installed intents and the catalog digest. |
| E13-REQ-06 — Drift | eng/rehearse_works_registry_packages.py:68,83,111,168 and eng/owner_packages_lock.py:126 | test_rehearse_works_registry_packages.py and actor startup | Ten tests check inputs, archives, project paths, lock hashes, startup rows and CI inventory. The actor refused a valid resealed catalog with a changed retention policy. |
| E13-REQ-06 — Provenance | eng/rehearse_works_registry_packages.py:194,407 | Inspect report inputs and selection | Engineering inputs and deployment gitlinks are separate. The report sets qualifying false and writerClearance withheld. |
| INV-1 — Authority | src/Hexalith.Platform.EventStoreHost/WorksRegistryActorServices.cs:48 and tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Gateway.cs:120 | JoinedActorRequiresPrivateAuthorityAndMatchingWriter | Missing authority, disabled package UI and changed writer refused. The valid case registers exactly one gateway without starting the app. |
| INV-2 — Deployment | src/Hexalith.Platform.Composition/WorksPreviewModel.cs:420,607 | verify-platform-pins.py, run_tuple_ci.py --audit-only --suite current | Pins match, graph-verified 34. No changes to shipping locks, snapshots, workflows or gitlinks. |
| INV-3 — Evidence | eng/rehearse_works_registry_packages.py:83 and eng/run_tuple_ci.py:250 | Inspect report and negative selection fixtures | Missing or duplicated cases, changed digests and qualification claims fail. No live evidence or credentials. |
| INV-4 — Ownership | eng/rehearse_works_registry_packages.py:133 and eng/prepare_registry_rehearsal.sh:24 | verify_sdk_gates.py, verify_catalog_builder.py, verify_owner_package_lock_reader.py | 355 SDK evaluations, 15 catalog cases and 22 reader cases passed. Used hash-matched signed archives from local NuGet caches in a private feed. |
| Isolated EventStore then Works package feeds, no sibling resolution | eng/rehearse_works_registry_packages.py:267,322,348 | Direct rehearsal | Verified nine EventStore archives and five Works archives, seven EventStore source projects, both imports and all four independent writer libraries. Removed the producer exports before building or loading the package consumers. |
| Joined source versus package-only Release | tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Gateway.cs:188,225 | Authenticated MVC requests, status, pages and SDK handler | Four permitted and sixteen excluded commands exercised real routing and binding. Verified status, both domains' pages, private enrollment and one gateway per actor. Five original startup cases and the separate binding export passed. |
| Old SDK, absent Works policy, missing compile symbol, stale lock, missing authority or lost joined test | src/Hexalith.Platform.EventStoreHost/WorksRegistry.props:18 and eng/test_rehearse_works_registry_packages.py:30 | Isolated compiler reference controls, RequireRegistryBinding and Python negatives | Gateway 7.4.0 refused with CS0246. Removing Works.Server refused with CS0234. Missing symbol, stale archive, lost test and missing authority refused. |
| Normal non-Registry builds | src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj:27 | Ordinary Release build, test_tuple_collectors, test_tuple_sdk_suites, test_owner_packages_lock, test_verify_works_host and test_verify_works_registry | Zero build errors and warnings. Default Client 7.5.1 and no Works packages. Respectively 4, 8, 11, 111 and 15 offline tests passed. |

## Retained evidence

The final [selection report](/home/administrator/.local/state/registry-13-11.C7vV9WmC/final.json) hashes to `ebfaced056e95d5231de19b220bac7632a0cfb24bfd8856cad92cbeb972c5c9f`. It identifies Platform tree `3a7c1205d0a73b5f27fe473592236d07323a96be` with rehearsal overlay SHA-256 `6576df4b172123e317f62e9f0b4e0a533f86a39921217b67d58c1121c2846776`. The catalog digest is `2c11761e46d07895e25413535b6c25a1664b008b75c1dc7a4bfae2dfe223e9b9`. The writer, both host outputs and packaged Server match SHA-256 `a1f72f1d423523aa9f4995984dec79d92516f56d17b25ecbbf89025bda0a5867`.

The owner CI entry `eng/run_tuple_ci.py --suite registry` passed on the first review fixes. After the gap sweep the direct rehearsal reran the full pipeline, including its shared CI selection check. A concurrent unrelated Story 4.19 commit `ef7af29a` advanced the shared branch. On that base with the Registry changes, Release Composition compiled with seven existing Aspire API deprecation warnings. Pins, the 34-path local graph audit and the 159 targeted Python tests also passed. The full feed rehearsal used the baseline above. A setup mistake briefly detached the checkout at local scratch commit `36d16c51`. It has the same tree as the baseline. The original successor branch was restored and no Registry changes were committed.

## Review

High review used four independent session-model reviewers for control flow, cross-file behavior, coverage and contracts, followed by one fresh gap sweep. Confirmed and repaired permissive source selection, repeated startup rows, divergent host settings, missing positive actor startup, disabled UI fallback, writer substitution, compile guards and assets validation. The sweep exposed the independent writer build and the shared-catalog comparison. The writer now selects the packaged libraries. Each actor derives the twenty digests from its installed adapter declarations. No rejected findings.

The historical bundles and eight guard hashes verified. The five Dapr inputs and coordinator remain unchanged. Current SHA-256 values are `79dcaa46d701835199399939188bcca83256d5a1520c3268b71d1b6d9c13bc3a` for WorksRegistry.props and `fcf261d6bae3e3017847b0b6a5d88942956e5fe7156589fb4254191651839be6` for WorksPreviewModel.cs. Keep 13.1 open, 13.2 and Step 5b on hold. Exact-source CI, adoption, authorization and live qualification remain outside this check.
