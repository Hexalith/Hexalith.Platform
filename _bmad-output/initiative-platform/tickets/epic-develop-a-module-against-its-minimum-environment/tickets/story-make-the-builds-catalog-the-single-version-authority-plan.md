---
ticket: 2
status: "done"
type: "refactor"
v6_key: "1-2-make-the-builds-catalog-the-single-version-authority"
v6_source: "_bmad-output/implementation-artifacts/spec-1-2-make-the-builds-catalog-the-single-version-authority.md"
baseline_revision: "fe25d0fda681cdde4fc4ecfab76bc32e9ead5132"
v6_record_status: "done"
title: '1.2 Make the Builds catalog the single version authority'
epic: 1
story: 2
created: '2026-10-08'
route: 'dispatch'
review_loop_iteration: 2
baseline_commit: 'fe25d0fda681cdde4fc4ecfab76bc32e9ead5132'
builds_baseline_commit: 'fc2e186fcd9dc29434e9e3448a8c775eb83ac9ff'
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Builds duplicates catalog versions and lacks Aspire CLI/SDK equality and hosting-pair compatibility checks.

**Approach:** Make `Props/Directory.Packages.props` the authority for tooling selections. Embed its evaluated values in installed tools, validate the hosting pair against package dependency metadata, and refuse incompatible composition startup.

## Boundaries & Constraints

**Always:** Implement in `references/Hexalith.Builds`. Preserve EventStore 3.117.1, FrontComposer 4.6.0, Dapr SDK 1.18.10, runtime 1.18.2, CLI 1.18.0, Builds AppHost SDK 13.6.0, and Redis image/tag/digest. Aspire CLI must match that SDK; Aspire.Hosting remains 13.6.1. Read evaluated CPM items; move non-NuGet selections into catalog properties. Preserve the Folders.Aspire exception; validate the Platform composition pair.

Use the selected EventStore.Aspire nuspec's Toolkit dependency range and NuGet version semantics. Cover historical 3.109.0/beta.767 in regressions. Build/validation may resolve metadata through cache/configured restore sources; installed tools work offline outside a checkout. Missing/invalid metadata fails without fallback pins.

Check Aspire before descriptors, run state, workspaces or resources. Compare release/prerelease versions, ignoring build metadata. Keep declaration/evidence validation, help and cleanup independent of Aspire.

**Never:** Upgrade selections, migrate historical baselines, rewrite bound fixtures or qualification evidence, grant package publication or Platform acceptance, launch a live environment, edit the Platform AppHost or other modules, or initialize nested submodules. Story 1.9 owns first Platform tool acceptance.

## I/O & Edge-Case Matrix

| State | Expected behavior |
| --- | --- |
| Complete evaluated catalog | All pin consumers and hints use its values |
| Missing, duplicate or malformed required selection | Actionable failure naming the catalog field; no fallback |
| Compatible EventStore.Aspire/Toolkit pair | Validation succeeds |
| Toolkit outside selected package's dependency range | Validation fails naming both packages, versions and required range |
| Aspire CLI matches SDK, including a build hash | Startup prerequisite succeeds |
| Different, missing, malformed, failed or timed-out CLI | Prerequisite failure identifies observed CLI and expected SDK; no run artifacts |
| Packaged tool outside source checkout | Embedded catalog remains available offline |

</frozen-after-approval>

## Code Map

Paths are relative to Builds. `T` = `src/libraries/Hexalith.Builds.Tooling`; `A` = `src/hosts/Hexalith.Builds.Module.AppHost`; `M` = `test/Hexalith.Builds.Module.Tests`. Grouped bare filenames share the preceding directory.

- `T/Manifest/SupportedPlatformPins.cs` feeds `ModuleManifestLoader`, `RuntimePrerequisiteGate` and `G4P0AcceptanceValidator`; keep the facade, replace constants with properties.
- `T/Runtime/CompositionEngine.cs:64` probes before descriptors/state; reuse `CompositionProcess` bounds/cancellation.
- `T/Hexalith.Builds.Tooling.csproj` already embeds the v2 schema. Register generated resources before `AssignTargetPaths`, including on incremental builds.
- `A/Hexalith.Builds.Module.AppHost.csproj` has a literal SDK pin; SDK scanners currently miss explicit imports.
- `Tools/validate-dapr-package-versions.ps1` hard-codes its target; derive it from evaluated Dapr.Client. Leave Dapr package rows in their existing form to preserve historical parser compatibility.


### Review-derived implementation requirements

- `T/Hexalith.Builds.Tooling.csproj` and `Tools/write-platform-version-catalog.ps1` — use the effective controlled build selections or reject inconsistent build overrides; use the same resolved resource path for relative/absolute intermediate directories. Test both paths and controlled override behavior.
- `Tools/write-platform-version-catalog.ps1` — detect duplicate unconditional declarations of required selection properties without rejecting intentional conditional exceptions. Restrict dependency extraction to actual metadata/dependencies and choose the framework group applicable to net10.0 using NuGet framework semantics; reject absent or invalid effective metadata. Test duplicate properties, misplaced dependency elements and valid differing framework groups.
- `T/Manifest/PlatformVersionCatalog.cs` and the generator — use consistent NuGet version/range semantics so every generated snapshot loads offline; accept valid wildcard/short ranges and reject inverted ranges, malformed versions and numeric prerelease leading zeros. Keep data-record semantics and existing facade names; add only the dependency needed to share semantics if required, without upgrading existing selections.
- Generator and snapshot reader — enforce identical case-sensitive Redis repository validation, including nonempty path components, and cover uppercase/empty-component cases.
- `Tools/g6_current.py`, `Tools/runtime_toolchain_v2.py` — derive current controlled properties/items through MSBuild evaluation, respecting imports, property-group conditions and nested references. Keep retained historical evidence unchanged and add hermetic evaluated-property regressions.
- `Tools/validate-package-version-exceptions.ps1` — parse active SDK XML declarations independent of quote style and ignore comments; keep root/element/import support and test active single-quoted/commented imports.
- `Tools/test-runtime-toolchain-evidence-validator.py` — invoke the new SDK-import controls from the existing CI wrapper separately from retained 103-control evidence counts.
- `M/CompositionTestFiles.cs`, affected test callers and `Tools/test-platform-version-catalog.ps1` — keep shell-specific tests guarded on Windows, strip existing SDK build metadata before constructing fake output, and create fixed synthetic regression catalogs independent of the live authoritative pin values. Test real current metadata separately. Do not rewrite any bound fixtures.

- Catalog evaluation/generation — remove inherited controlled selection properties before neutral catalog evaluation; reject differing build selections, including environment overrides, rather than embedding values from outside the catalog. Carry Configuration/TargetFramework context into standalone generation and reject only inconsistent controlled selections. Add environment and conditional-build regressions.
- SDK scanners in Python/PowerShell — use the consuming project's effective properties and conditions for controlled Aspire SDK declarations, including root/element/import forms and XML namespaces. Respect inactive imports; ignore unrelated SDK properties. The PowerShell validator must compare consuming selections with catalog authority free of inherited selection values, or fail closed on those inherited values; add an environment-injected SDK regression. Do not silently replace consuming-project overrides with neutral catalog values; report real drift. Capture SDK import version/condition at its MSBuild property/import evaluation point, before later project property assignments can overwrite it; include a later-assignment regression. Evaluate without launching an application and use hermetic projects for regressions.
- `Tools/g6-current-policy.json` — include the newly introduced evaluation helper in material inputs; preserve approval/tuple and all retained captures. Reuse one catalog observation per G6 direct-pin audit and register aligned/drifting consumer coverage in the normal CI controls.
- Offline parser and Aspire tests — validate the serialized selected hosting pair against its range; make fake Aspire executables require exactly `--version`.
- `Tools/package-version-audit.json` and `Tools/README.md` — the existing deterministic audit gate must remain strict. Prepare the exact owning-repository local-commit and audit-refresh sequence needed for new NuGet.Versioning/catalog/consumer declarations, preserving selections, historical observations and all bound qualification evidence. The existing generator rejects incremental refresh when a new package family is added, so a new NuGet.Versioning family requires complete refresh with the prior audit retained as historical context; do not weaken that contract. Do not commit, stage, fabricate revision/hash provenance, substitute synthetic evidence, or rewrite the audit before the user's separate authorization for a local commit. Run the validator and record its precise pending commit prerequisite; finish all other code and verification first. This remaining gate is a completion blocker, not a successful validation or a deferral.

## Tasks & Acceptance

**Execution:**

- [x] `Props/Directory.Packages.props` — add non-NuGet/SDK properties; preserve BOM/CRLF and selections.
- [x] `Tools/write-platform-version-catalog.ps1`, `Tools/validate-platform-version-catalog.ps1`, `T/Hexalith.Builds.Tooling.csproj` — generate and embed deterministic evaluated selections and resolved dependency requirements; validate the hosting pair without duplicated thresholds.
- [x] `T/Manifest/PlatformVersionCatalog.cs`, `SupportedPlatformPins.cs`, `T/Runtime/CompositionToolchainPins.cs`, `RuntimePrerequisiteGate.cs` — load the strict snapshot, replace constants and derive hints; retain facade names and data-record semantics.
- [x] `A/Hexalith.Builds.Module.AppHost.csproj`, `Tools/validate-package-version-exceptions.ps1`, `Tools/g6_current.py`, `Tools/runtime_toolchain_v2.py` — consume the SDK property and recognize explicit imports in current scanners, without changing retained evidence.
- [x] `T/Runtime/CompositionPrerequisiteProbe.cs`, `CompositionEngineOptions.cs`, `CompositionEngine.cs` — add injectable, bounded Aspire version probing before composition side effects.
- [x] `Tools/validate-dapr-package-versions.ps1`, `Tools/test-dapr-package-version-validator.ps1`, `.github/workflows/ci.yml`, `.github/workflows/build-release.yml` — derive SDK validation from the catalog and run the new compatibility gate before release.
- [x] `M/SupportedPlatformPinsCatalogTests.cs`, `CompositionPrerequisiteProbeTests.cs`, `CompositionEngineTests.cs`, `CompositionTestFiles.cs`, `Tools/test-platform-version-catalog.ps1`, `Tools/test-g4-tool-package-contracts.ps1` — cover the matrix, catalog mutation/rebuild, SDK imports, both pair changes, installed tools and affected scanners.
- [x] `README.md` — state tools are published and versions up to and including 4.27.4 are not Platform-accepted; describe catalog authority and startup diagnostics.

- [x] `Tools/package-version-audit.json` — after separately authorized local Builds commits, refresh the real revision-bound audit and pass its deterministic gate/fixtures before final review and completion.

**Acceptance Criteria:**

- Given a changed catalog selection, when tooling is rebuilt, then its consumers and hints reflect that value without editing C# pins, and a tooling-source search finds no selected version literals.
- Given either hosting pin changes, when catalog validation runs, then the selected nuspec determines compatibility and an incompatible pair fails naming both.
- Given incompatible Aspire CLI output, when run/test startup is requested, then human/JSON diagnostics name CLI and SDK versions and no descriptor or run resource starts.
- Given current selections and unchanged qualification fixtures, when existing suites and installed-tool contracts run, then they pass without granting new acceptance.

### Review Findings

Code review 2026-10-09 of Builds `fef0318..560fbaa`, with the generated `Tools/package-version-audit.json` excluded. Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor; none failed. Paths are relative to `references/Hexalith.Builds`.

- [x] [Review][Decision] The v1 manifest schema still hard-codes the selected platform pins — resolved 2026-10-09: keep v1 as a deliberately co-edited legacy contract, enforced by the existing parity test, and document it (patch below). `schemas/hexalith.module-manifest.v1.json:65-68` fixes EventStore 3.117.1, Dapr runtime 1.18.2, Dapr SDK 1.18.10 and FrontComposer 4.6.0 as `const`. The unchanged `ManifestValidationTests.PlatformPinSchemaAndRuntimeValidationRemainInParity` asserts those values equal `SupportedPlatformPins.*`, which now come from the catalog. A catalog-only change therefore fails the Module suite until someone edits the published v1 schema by hand. That leaves a second version authority, contrary to matrix row 1 and the README's "changing a selection requires editing the catalog". Options: generate the v1 consts from the catalog at build, keep the schema as a deliberate co-edited contract and document it, or drop the consts from v1. (acceptance-auditor, medium)
- [x] [Review][Patch] Document that a catalog pin change must also update the v1 schema consts [README.md:243] — from the resolved decision above. In the catalog section, state that `schemas/hexalith.module-manifest.v1.json` is a fixed legacy contract whose EventStore/Dapr runtime/Dapr SDK/FrontComposer consts must be edited alongside the catalog, and that `PlatformPinSchemaAndRuntimeValidationRemainInParity` enforces this. (acceptance-auditor, medium)
- [x] [Review][Patch] Two existing `run` tests depend on the host's real Aspire CLI being exactly 13.6.0 [test/Hexalith.Builds.Module.Tests/PublicCompositionCommandTests.cs:62] — `ExecutableRunReportsMissingDaprWithoutCreatingStateAsync` and `ExecutableDescriptorLoaderTests.PublicRunWithApprovedDescriptorChecksLivePrerequisites` (`ExecutableDescriptorLoaderTests.cs:230`) leave `AspireCommand` at its default `aspire`. With Aspire absent from PATH, both get HXR015 instead of HXR011 and fail; this was reproduced locally with the built Debug assembly (2 of 2 failed). Builds CI installs no Aspire CLI, so AC4 breaks in CI. Fix: set `AspireCommand = CompositionTestFiles.CreateAspire(root)` in both. (acceptance-auditor+edge-case-hunter, high)
- [x] [Review][Patch] The exceptions validator no longer records non-Aspire versioned SDK pins [Tools/validate-package-version-exceptions.ps1:108] — `Get-ProjectSdkVersionPins` returns `@()` unless `Aspire.AppHost.Sdk` is declared. An unlisted `Sdk="Microsoft.Build.NoTargets/3.7.0"` now exits 0 (the prior validator exits 1 with "unlisted version exception"), contrary to the README's closed-allowlist contract. It also drops case-variant Aspire IDs. Fix: keep the prior literal root-attribute/`<Sdk>` collection for non-Aspire IDs alongside the evaluated Aspire path, and add failing scenarios for both forms. (verification-gap+blind-hunter+edge-case-hunter, medium)
- [x] [Review][Patch] Duplicate declarations of conditional-default selections are accepted silently [Tools/write-platform-version-catalog.ps1:93] — the duplicate check counts only declarations without a `Condition`. The real catalog declares `HexalithEventStoreVersion`/`HexalithFrontComposerVersion` with `Condition="'$(X)' == ''"`, so a second default, or a later unconditional redeclaration that wins (reproduced: FrontComposer 4.6.9, exit 0), passes without error. Meanwhile `runtime_toolchain_v2.inventory` dropped its former `len(defaults) <= 1` ambiguity check. Fix: count self-default-conditioned declarations as unconditional in the duplicate check, keeping the Folders `MSBuildProjectName` exception, and add real-form duplicate scenarios. (acceptance-auditor+edge-case-hunter, medium)
- [x] [Review][Patch] No test ties the HXR015 expected version to catalog `HexalithAspireAppHostSdkVersion` [test/Hexalith.Builds.Module.Tests/SupportedPlatformPinsCatalogTests.cs:22] — every probe test reads the expected value back from the facade under test. Passing `aspireHostingVersion` (13.6.1) as the 6th constructor argument would demand the wrong CLI on every run/test with all tests green. Fix: extend `CatalogDefaultsMatchSupportedPlatformPins` to assert `HexalithAspireAppHostSdkVersion`, `HexalithDaprRuntimeVersion` and `HexalithDaprCliVersion` against their facades. (verification-gap, medium)
- [x] [Review][Patch] The `python-tests` CI job runs `dotnet msbuild` without initializing .NET [.github/workflows/ci.yml:183] — `test-runtime-toolchain-evidence-validator.py` now calls `run_evaluated_catalog_controls`, which needs the `global.json` SDK (10.0.401, latestPatch). Unlike the other jobs, this one relies on whichever SDK the runner image ships, and will break when the image moves to another feature band. Fix: add the `./Github/initialize-dotnet` step. B3-5 rejected only current availability. (verification-gap, low)
- [x] [Review][Patch] HXR015 prints `(exit -1)` when the Aspire CLI is missing or timed out [src/libraries/Hexalith.Builds.Tooling/Runtime/CompositionPrerequisiteProbe.cs:120] — include the exit code only when the process started and completed. (blind-hunter, low)
- [x] [Review][Patch] Catalog test cleanup fails on Windows after loading rebuilt assemblies [Tools/test-platform-version-catalog.ps1:236] — `Assembly.LoadFrom` locks the DLLs, so `Remove-Item $temporaryRoot` in `finally` throws after every scenario has passed. Fix: make the cleanup tolerant, or inspect the assemblies in a child process. (edge-case-hunter, low)
- [x] [Review][Patch] The README omits the new build/validation prerequisites [README.md:243] — building Tooling now needs `pwsh` on PATH and, when the selected nuspec is not cached, feed access. `validate-package-version-exceptions.ps1` now needs `python3`. (blind-hunter, low)
- [x] [Review][Defer] Workflow and action CLI pins are not derived from or checked against the catalog's new CLI/runtime fields [Github/workflows/domain-ci.yml:28] — deferred: pre-existing duplication outside this story's Code Map. `domain-ci.yml`/`domain-release.yml`/`Github/dapr-init/action.yml` default Dapr CLI 1.18.0/runtime 1.18.2, and G6 reads Aspire/Dapr CLI versions from the Projects `ci.yml`; runtime HXR012/HXR015 still surface mismatches. (blind-hunter+acceptance-auditor, low)
- [x] [Review][Defer] Python SDK scanners match `Aspire.AppHost.Sdk` case-sensitively [Tools/evaluated_catalog.py:72] — deferred: pre-existing regex behavior in the G6/runtime scanners. The PowerShell side is closed by the non-Aspire SDK-pin patch. (blind-hunter+edge-case-hunter, low)
- [x] [Review][Defer] Aspire SDK declarations supplied only through imported files are not observed [Tools/evaluated_catalog.py:88] — deferred: already recorded as B3-1/E3-1 in `../../../deferred-work.md`, so no new ledger entry. (edge-case-hunter, medium)

Rejected:

- BH1+EH6 (low): Root/`<Sdk>`-form property versions are reported as aligned although real MSBuild resolves them before project properties. No consumer uses those forms, the real build fails loudly, and the fix means restructuring capture order.
- BH3+EH1 (low): An inherited `HexalithAspireAppHostSdkVersion` environment variable reaches the consumer SDK evaluation. Unlikely, and the correct fix is a new fail-closed guard.
- BH4 (low): The evaluators use different contexts. No catalog condition depends on Configuration, TargetFramework or UseHexalithProjectReferences today.
- BH5 (false): Catalog-derived G-6/Dapr targets are spec-mandated, and G6 `direct_pin_issues` still compares catalog packages with the owner-approved tuple.
- BH7 (rejected): The spec change log explicitly retains the duplicate public/engine Aspire probes (B2-10).
- BH8 (low/false): Probing Aspire before Dapr/Docker follows the spec ordering. `AspireProbeTimeout` is not user-configurable, so its throw is a programmer guard.
- BH9 banner/prefix (false/low): A fresh-HOME `aspire --version` writes only the version to stdout, and the probe discards stderr. Prefixed output forms do not occur with the current CLI.
- BH10 (low): The per-build generator costs about 2.6 s (measured). The restore scratch folder sits under the catalog directory on purpose, so it inherits the repository's NuGet.config hierarchy.
- BH11+VG-O2 (false): The scenario passing `PlatformVersionCatalogSource` guards the B3-6 removal against reintroduction. The no-op `Replace` is harmless.
- BH12 (low): The installed-tool probe's NuGet.Versioning load order works today, and a failure would be loud.
- BH13 (false): Tooling is `IsPackable=false` with no consumers outside Builds. Properties and record semantics are spec-mandated.
- BH14 `2>&1` (low): Only Python warnings could corrupt the JSON, and that is unlikely.
- BH15 (low): CI evaluation cost only.
- BH16 (false): Module-loading style issue with no bad outcome.
- BH17 (low): Builds' `Directory.Build.props` overrides no catalog property.
- BH18 hard-coded values (false): The 4.27.4 statement is spec-mandated, and "304 selections" is a historical record.
- VG2 (low): The Builds-owner catalog-selected branch is untested but works (demonstrated). A regression is unlikely, and the fix adds three scenarios.
- AA5+EH9 (low): No workspace consumer uses `$(Hexalith*Version)` in package items, and a fix would need consumer-project evaluation.
- AA6 (low): The 7.9.0 reader re-parses generated snapshots in tests, so a semantics divergence is unlikely.
- EH4 (false): A versionless Aspire SDK fails loudly, and the workspace has no such declaration.
- EH5 (false): Imports using SDK-defined paths were never shown in any consumer, and they fail loudly.
- EH7 (low): A case-variant property name fails loudly as an unlisted exception.
- EH8 (false): Empty evaluated versions fail downstream (writer, tuple comparison, restore).
- EH12 (low): The embedded catalog is always validated at build. A `JsonException` comes only from malformed JSON passed to public `Parse`.
- EH13 (low): A malformed project aborts the run loudly instead of being aggregated.
- EH14 (low): There are no Configuration-conditional selections, and a mismatch would be loud.
- EH18 (low): The commit-message claim is too broad, but the underlying defects are tracked individually and committed history is not rewritten.

Code review 2026-10-09 (loop 5) of Builds `fef0318..578913c`, with the generated `Tools/package-version-audit.json` excluded. Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor; none failed. The acceptance auditor found no AC1–AC4 violations. It also ran the Module suite with every Aspire CLI removed from `PATH`: 475/475 passed. Paths are relative to `references/Hexalith.Builds`.

- [x] [Review][Patch] No test proves the public run/test Aspire probe precedes descriptor discovery [test/Hexalith.Builds.Module.Tests/ModuleCommandApplicationTests.cs:456] — `ModuleCommandExecutionService.cs:273-291` probes before `ExecutableDescriptorLoader.LoadAsync`, but `AspireMismatchStopsPublicStartupAsync` uses a valid descriptor, so the engine's own probe yields the same HXR015. Deleting the service-level probe, or moving it after `LoadAsync`, keeps every test green while invalid descriptors report HXD00x and start descriptor children before the Aspire gate (AC3). Fix: add a public run/test scenario with a fake Aspire printing `0.0.1` and an invalid descriptor; assert `PrerequisiteUnavailable`, HXR015 present and HXD002 absent. (verification-gap, medium)
- [x] [Review][Patch] The Python catalog evaluation lost the duplicate EventStore-default guard [Tools/runtime_toolchain_v2.py:185] — the story deleted `require(len(defaults) <= 1, "Ambiguous controlled EventStore catalog default")`. `evaluated_catalog.evaluate_catalog` reads only evaluated properties, so two self-default `HexalithEventStoreVersion` declarations (3.117.1, then 9.9.9) exit 0 and return 3.117.1 (reproduced). The loop-4 duplicate patch changed only the PowerShell writer. Fix: restore an equivalent raw-declaration duplicate check for `HexalithEventStoreVersion` in the Python evaluation, and add a control for it. (acceptance-auditor, low)
- [x] [Review][Patch] The writer's final validation names the snapshot key instead of the catalog field [Tools/write-platform-version-catalog.ps1:151] — with `HexalithEventStoreVersion` removed, it fails with `Catalog field eventStoreVersion is missing or invalid.` (reproduced). Matrix row 2 requires naming the catalog field. Fix: map `$field` through `$packageFields`/`$propertyFields`, as the next loop already does. (acceptance-auditor, low)
- [x] [Review][Patch] The generic `$(Property)` substitution in `declared_version` is untested [Tools/test_runtime_toolchain_v2.py:108] — the live inventory depends on it for `CommunityToolkit.Aspire.Hosting.Dapr` (`Version="$(HexalithAspireHostingDaprVersion)"`). Removing `runtime_toolchain_v2.py:76`, or dropping `properties` at `:216`, keeps every control green while the real inventory fails. Fix: extend `run_xml_version_controls` with a tracked catalog item using a non-EventStore catalog property and assert the resolved version. (verification-gap, low)
- [x] [Review][Patch] The HXR012/HXR013 install hints are catalog-derived but unasserted [test/Hexalith.Builds.Module.Tests/CompositionPrerequisiteProbeTests.cs:67] — both tests assert only rule IDs, so restoring literal hints or swapping the CLI and runtime values passes. Fix: assert that `Hint` contains `CompositionToolchainPins.DaprCliVersion` and `DaprRuntimeVersion` respectively (also `:93`). (verification-gap, low)
- [x] [Review][Patch] Strict snapshot parsing of unknown fields and `schemaVersion` is untested [test/Hexalith.Builds.Module.Tests/SupportedPlatformPinsCatalogTests.cs:19] — `PlatformVersionCatalog.cs:62-67` and `:88-91` can each be deleted with no test failing, so a renamed-field or v2 snapshot would load as v1. Fix: add `Parse` cases for an extra field and for `schemaVersion` "2", each expecting `InvalidDataException`. (verification-gap, low)
- [x] [Review][Patch] The live-lane skip reason omits the new Aspire CLI prerequisite [test/Hexalith.Builds.Tooling.IntegrationTests/Live/LiveGate.cs:23] — live engines keep the default `aspire` command, so enabling `HEXALITH_G4_LIVE` now also requires an Aspire CLI matching the catalog `Aspire.AppHost.Sdk`, which `SkipReason` does not list. Fix: add that prerequisite to the text. (verification-gap, low)
- [x] [Review][Patch] The README does not state the PowerShell 7.6 requirement [README.md:263] — `test-platform-version-catalog.ps1` (CI) and the G4 contract scripts `Assembly.LoadFrom` the net10.0 Tooling assembly, which needs PowerShell on .NET 10 (7.6+). The common 7.4 LTS fails. The writer itself loads the SDK's net8.0 NuGet.Versioning and works on 7.4. CI is unaffected (runner pwsh 7.6.6). Fix: state the minimum PowerShell version beside the existing `pwsh` prerequisite. (blind-hunter, low)
- [x] [Review][Patch] `$projectText` is now dead in the exceptions validator [Tools/validate-package-version-exceptions.ps1:349] — every project file is read and the result discarded, because `Get-ProjectSdkVersionPins` now parses the file itself. Fix: delete the assignment. (blind-hunter, low)
- [x] [Review][Patch] The G4 contract script ignores the writer's exit code [Tools/test-g4-tool-package-contracts.ps1:951] — a writer failure surfaces as a `ReadAllText` FileNotFound, or reads a stale file from a retained package directory. Fix: throw when `$LASTEXITCODE` is nonzero after the writer call. (edge-case-hunter, low)
- [x] [Review][Patch] The G6/runtime catalog wrappers do not convert `OSError` [Tools/g6_current.py:186] — `evaluate_catalog` can raise `OSError` (temporary-directory or preprocess-file failures), which escapes as a raw traceback instead of `G6Error`/`ValidationError`. The neighbouring SDK wrappers already catch `OSError`. Fix: add `OSError` to both `except` tuples (also `Tools/runtime_toolchain_v2.py:188`). (edge-case-hunter, low)
- [x] [Review][Patch] Valid Redis catalog changes were not checked in the generated snapshot — the catalog fixture suite now asserts each valid image mutation and separate tag/digest mutations reach their corresponding snapshot fields. (verification-gap, medium)
- [x] [Review][Defer] Python SDK scanners match `Aspire.AppHost.Sdk` case-sensitively [Tools/evaluated_catalog.py:72] — deferred: carried; already recorded in `../../../deferred-work.md` (prior BH2+EH2). Its note that the PowerShell path is closed is amended: property-versioned `Import Sdk` declarations whose ID is not exactly `Aspire.AppHost.Sdk` are still skipped there. (blind-hunter+edge-case-hunter)

Rejected (loop 5):

- BH1 (false): Slash-form `<Import Sdk="Aspire.AppHost.Sdk/x">` cannot carry drift. MSBuild rejects the form with MSB4236 (reproduced with `Microsoft.Build.NoTargets/3.7.0`).
- BH3 (false, carried BH11): The `PlatformVersionCatalogSource` scenario guards the B3-6 removal.
- BH4 (rejected, carried B2-10): The spec change log retains the duplicate public/engine Aspire probes.
- BH5+EH9 (false, carried BH9): The real Aspire 13.6.0 CLI with a non-fresh HOME prints exactly one `13.6.0+<hash>` line to stdout. An extra-stdout-line form was never observed.
- BH6 (low, carried BH3+EH1): An inherited SDK environment variable reaching the consumer evaluation.
- BH7 (low, carried BH4/B3-3/BH4-1): Consumer evaluation uses Debug without TargetFramework, and release validation uses Debug. No catalog or SDK selection is configuration-conditional.
- BH8 (low): The temporary-document path walks `/tmp` parents for `Directory.Build.props`. Every production caller passes the real project path; only tests use the temporary document.
- BH9 (low, carried BH10): The per-build generator cost, including design-time builds.
- BH10 (low, carried BH10): The restore scratch folder under `Props/` exists only on a cache miss and is removed in `finally`.
- BH11 (low, carried BH15/B2-9): Python evaluation cost and the twice-run import-group controls.
- BH12+AA4 (false): Each catalog `$count++` follows a distinct assertion. The final two increments cover the pin-mutation and snapshot-parse checks. A failed Folders `msbuild` yields a null pin and throws. The `31 +` control constant is cosmetic, and the no-op `Replace` is carried as harmless.
- BH13 (rejected): The spec mandates the Windows guards for shell-script fakes.
- BH14 (false): `down`/validation tests run with the default `aspire` command, and the suite passes 475/475 with Aspire absent from `PATH`, so a probe added to those paths would fail them.
- BH15 (rejected): The spec mandates the catalog-derived Dapr target. NuGet also accepts leading zeros in release segments.
- BH16 (false): The facade docs still hold, because G6 `direct_pin_issues` binds catalog packages to the owner-approved tuple. The snapshot exception is carried as EH12.
- BH18+EH4 (low, carried EH4): A versionless or `global.json`-pinned Aspire SDK fails loudly, and none exists.
- BH19 (false): A duplicate `PackageVersion` fails first in the neutral evaluation with `Catalog field <package> requires exactly one evaluated PackageVersion; found 2`, before build selections are read.
- BH20-abort+EH6 (low, carried EH13): A malformed project, a missing Python or an MSBuild failure aborts the validator loudly.
- BH21 (false): The installed-tool check compares the whole embedded catalog byte-for-byte with a fresh evaluation, which covers every pin. Builds uses no artifacts output, and a failed gate build throws before any temporary root exists.
- BH22 (low, carried BH16): Module-loading placement and `assert` use.
- BH23 (low, carried BH18): Story-specific README counts are a historical record.
- AA3 (low): `VersionsEqual` follows NuGet `VersionRelease` semantics, which the spec mandates. Case-variant prerelease labels and a fourth `.0` component do not occur in CLI output.
- VG2 (low, carried VG2): The Builds-owner `CatalogSelected` exception branch is untested but was demonstrated to work.
- EH2 (low, carried BH1+EH6): A catalog SDK property resolved before the catalog import fails loudly in real MSBuild.
- EH3 (low, carried B3-2): Aspire import conditions that depend on properties from a stripped SDK.
- EH5+VG-O2 (low): Property-versioned `Import Sdk` declarations whose ID is not exactly `Aspire.AppHost.Sdk` (unrelated or case-variant) are skipped by the exceptions collector. No workspace project declares one. Recording them would reverse B2-5's deliberate `Unrelated.Sdk` fixture contract, so the case-variant part is noted on the carried deferred entry.
- EH7 (low): A Builds checkout scanned under another leaf name fails loudly as unlisted. CI runs inventory-only.
- EH8 (low): A non-Builds owner adopting `$(HexalithAspireAppHostSdkVersion)` fails loudly against `Aspire.Hosting`. None does, and changing that rule is a policy change.
- EH10 (low, carried AA5+EH9): Consumer overrides of self-defaulted catalog properties in package items. No consumer uses them.
- EH11 (low): Relative writer paths after an in-process `Set-Location`. Every caller passes absolute paths.
- EH12 (low, carried BH12): The installed probe's NuGet.Versioning load order.
- EH14 (low, carried EH12): An empty or invalid embedded snapshot. The build always validates it.
- EH16 claim (false): There are no "two SDK authorities". The spec fixes Builds AppHost SDK 13.6.0 (and the matching CLI) apart from Aspire.Hosting 13.6.1, and the consumer AppHost pins are pre-existing allowlisted exceptions.
- EH17 claim (low, carried EH18): Commit-message breadth.

Code review 2026-10-09 (loop 6) of Builds `fef0318..1d62f84`, with the generated `Tools/package-version-audit.json` excluded. Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor; none failed. The acceptance auditor found AC1–AC3 and the I/O matrix implemented. Paths are relative to `references/Hexalith.Builds`.

- [x] [Review][Decision] The runtime inventory reports the neutral Toolkit version for Folders.Aspire — resolved 2026-10-09: option 1, re-evaluate per consumer (patch below). `runtime_toolchain_v2.inventory` evaluates the catalog once under its own project name, so `HexalithAspireHostingDaprVersion`'s `'$(MSBuildProjectName)' == 'Hexalith.Folders.Aspire'` condition never applies. `Hexalith.Folders.Aspire.csproj` references `CommunityToolkit.Aspire.Hosting.Dapr` without a version, and the generic `$(Property)` substitution resolves it to `13.6.0-preview.1.261001-0243` (qualified) instead of the `13.0.0` the build uses. Before the story, the raw-XML inventory failed loudly on this catalog (`Unresolved controlled version: central catalog::CommunityToolkit.Aspire.Hosting.Dapr`), so the story turned a loud failure into a silent misattribution. This contradicts the review-derived requirement to respect property-group conditions while preserving the Folders exception. The retained baseline's Folders exclusion is keyed on `references/Hexalith.Folders/Directory.Packages.props`, and must not be migrated here. Options: (1) re-evaluate the catalog per consumer name that a `$(MSBuildProjectName)` catalog condition mentions, and report true versions even though the current audit would then show Folders drift until a later baseline; (2) fail closed with a clear "project-specific catalog selection" error; (3) defer to a later runtime-baseline story. (verification-gap, medium)
- [x] [Review][Patch] Evaluate project-name-conditioned catalog selections per consumer [Tools/runtime_toolchain_v2.py:185] — from the resolved decision above. Add an optional consumer project name to `evaluated_catalog.evaluate_catalog`, evaluating a temporary `<name>.proj` that imports the catalog so `$(MSBuildProjectName)` conditions apply. In `inventory`, re-evaluate only for consumer stems that a catalog `$(MSBuildProjectName)` condition names, cached per name, and resolve their versionless controlled references from that evaluation. Add a control where a conditioned consumer resolves its project-specific version and an unrelated consumer keeps the neutral value. Do not edit the retained baseline; report any resulting Folders drift honestly. (verification-gap, medium)
- [x] [Review][Patch] `test_evaluated_catalog_imports_conditions_and_nested_properties` asserts 43 controls, but `run_evaluated_catalog_controls` returns 46 [Tools/test_g6_current.py:44] — `1d62f84` raised the base count to 34 (34 + 6 + 6) without updating the test. Reproduced: `AssertionError: 46 != 43`. CI's wrapper ignores the return value, and the broad G6 suite's known environmental failures hid this one. Fix: expect 46. (blind-hunter+acceptance-auditor+verification-gap+edge-case-hunter, medium)
- [x] [Review][Patch] The Python catalog evaluation's environment stripping is never exercised for a self-default property [Tools/test_runtime_toolchain_v2.py:267] — both environment tests inject `HexalithAspireAppHostSdkVersion`, which their fixtures assign unconditionally, so they pass without stripping. With `_controlled_property` disabled, a real-shaped catalog under `HexalithEventStoreVersion=9.9.9` returns `9.9.9`. Fix: add a control that uses an overridable `HexalithEventStoreVersion` default plus an EventStore `PackageVersion`, and asserts under `patch.dict(os.environ, {"HexalithEventStoreVersion": "9.9.9"})` that `evaluate_catalog` and `CURRENT.inventory` report the catalog value. (verification-gap, medium)
- [x] [Review][Patch] The live-lane skip reason still hard-codes Dapr CLI 1.18.0 / runtime 1.18.2 [test/Hexalith.Builds.Tooling.IntegrationTests/Live/LiveGate.cs:23] — after a catalog Dapr change, the hint names stale versions. `SkipReason` is used only by `Assert.Skip`. Fix: make it `static readonly`, interpolating `CompositionToolchainPins.DaprCliVersion`, `DaprRuntimeVersion` and `AspireAppHostSdkVersion`. (blind-hunter+acceptance-auditor+edge-case-hunter, low)
- [x] [Review][Patch] The README's catalog section omits the other places an EventStore change must be co-edited [README.md:258] — `Tools/G4PackageQualification.functions.ps1:233` and `Tools/test-g4-tool-package-contracts.ps1:603` expect EventStore `3.117.1` in run evidence, and 81 bound fixtures under `test/fixtures` carry it. A catalog-only EventStore change therefore fails the installed-tool contracts even though the README names only the v1 schema. Fix: extend the legacy-contract paragraph to say that an EventStore selection change also needs those qualification scripts updated and the bound fixtures requalified. (acceptance-auditor, low)
- [x] [Review][Patch] Installed-tool qualification cleanup fails on Windows after loading the extracted assembly [Tools/test-g4-tool-package-contracts.ps1:1399] — `Assembly.LoadFrom` (`:1004`) locks `catalog-probe/Hexalith.Builds.Tooling.dll` under `$consumerRoot`, so `Remove-Item $consumerRoot -Recurse -Force` in `finally` throws after a passing run. This is the same defect loop 4 fixed in `test-platform-version-catalog.ps1`. Fix: make that removal tolerant (`-ErrorAction SilentlyContinue`). (edge-case-hunter, low)
- [x] [Review][Patch] Non-timeout Aspire probe scenarios share the 200 ms timeout [test/Hexalith.Builds.Module.Tests/CompositionPrerequisiteProbeTests.cs:205] — on a loaded host, `/bin/sh` startup over 200 ms turns `malformed`/`different`/`empty`/`failed` into a timeout, and the `(exit ` assertion fails intermittently. Fix: use 200 ms only for `timeout` mode and a few seconds otherwise. (edge-case-hunter, low)
- [x] [Review][Defer] Python SDK scanners match `Aspire.AppHost.Sdk` case-sensitively [Tools/evaluated_catalog.py:72] — deferred: carried, already recorded in `../../../deferred-work.md`, no new ledger entry. (blind-hunter)
- [x] [Review][Defer] G6 `effective_tuple` reads Aspire/Dapr CLI versions from the Projects `ci.yml`, with no catalog comparison [Tools/g6_current.py] — deferred: carried with the workflow/action CLI-pin entry already in `../../../deferred-work.md`, no new ledger entry. (blind-hunter)

Rejected (loop 6):

- BH2+VG-O2 (low, carried B2-10): The duplicate public/engine Aspire probe is retained by the spec change log.
- BH3+EH11 (low, carried BH9/BH5+EH9): Extra stdout lines around the version were never observed from the real CLI.
- BH4 (rejected, carried BH13): The spec mandates the Windows guards for shell-script fakes.
- BH5+VG-O3+EH15 (false, carried BH11/BH3): The alternate-catalog scenario fails if `PlatformVersionCatalogSource` is honored again, because the alternate catalog and the override would then agree and the build would succeed. It guards the B3-6 removal.
- BH6 (low, carried BH10/BH9): Per-build generator cost and restore scratch placement. Missing `FileWrites` only leaves a regenerated `obj` file after `clean`.
- BH7 (false, carried loop-5 BH1): MSBuild rejects slash-form `Import Sdk` with MSB4236.
- BH9+EH2+EH21 (low, carried BH1+EH6/BH5-8/EH2/EH4): Root/`<Sdk>`-form or declaration-point-undefined SDK properties, and `global.json`-resolved versionless SDKs, fail loudly in real builds, and no consumer uses them.
- BH10+EH7 (low, carried EH13/BH20): A malformed project aborts the exceptions validator loudly.
- BH11 (low, carried BH12/BH21): The installed probe's NuGet.Versioning load order works, and the byte-for-byte catalog comparison covers every pin.
- BH12 (false, carried BH15/EH16): The spec mandates the catalog-derived Dapr target and the distinct Aspire.Hosting 13.6.1 / SDK 13.6.0 selections.
- BH14 (low): The build-time writer, run on every Tooling build including CI, rejects duplicates of every controlled property. Mirroring that in Python adds guards for an authoring error that is already caught.
- BH15 (low, carried BH3+EH1/BH7/BH4): Inherited SDK environment values and Debug-only consumer evaluation.
- BH16 (low, carried BH16/BH22): Module-loading placement.
- BH17 (false): The spec requires `SupportedPlatformPins` to keep feeding `ModuleManifestLoader` and `G4P0AcceptanceValidator` from catalog properties. Bound fixtures pass at current selections.
- BH18 (low, carried BH18/BH23): Story-specific README counts are a historical record.
- BH19a (false): The `CaseVariant` fixture is the last scenario on its workspace, and the temporary root is removed in `finally`.
- BH19b (low, carried BH21): A failed gate build throws before any temporary root exists, and Builds uses no artifacts output.
- VG2 (low, carried VG2): The Builds-owner `CatalogSelected` exception branch is untested. It only runs under `-WorkspaceRoot`, which CI does not use (carried BH4-5), and it was demonstrated to work.
- EH4 (low, carried EH8): Changing the non-Builds owner rule is a policy change.
- EH5 (low, carried BH5-3/EH5+VG-O2): Property-versioned non-Aspire `Import Sdk` declarations.
- EH6 (low): Overwriting the duplicate SDK-ID key predates the story (prior validator, same key), and two versions of one SDK in a project are not used.
- EH8 (low, carried BH14): Only stderr warnings could corrupt the evaluator JSON.
- EH9 (false): NuGet treats a floating `13.*` dependency as a minimum without an upper bound. The spec mandates NuGet range semantics and acceptance of wildcard ranges.
- EH10 (low, carried EH12/EH14): An empty or invalid embedded snapshot is always validated at build.
- EH12 (low, carried BH4-10): An invalid `AspireProbeTimeout` is a programmer guard.
- EH13 (low, carried EH14/BH7): No catalog selection is configuration-conditional.
- EH16 (low): A registry-with-port Redis image is not selected, and fails loudly. Expanding the strict grammar is more than a direct correction.
- EH19 (low, carried BH10): Restore timeout and scratch placement.
- EH20 (false, carried BH13): Tooling is `IsPackable=false` with no external compile-time consumers.

Code review 2026-10-09 (loop 8) of Builds `fef0318..f9f8da0`, with the generated `Tools/package-version-audit.json` excluded. Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor; none failed. The acceptance auditor found no AC1–AC4 violations and confirmed the seven matrix rows, including real-CLI HXR015 runs and the Module suite passing 479/479 with no Aspire CLI on `PATH`. Paths are relative to `references/Hexalith.Builds`.

- [x] [Review][Patch] The duplicate-key test does not cover the equal-value case it documents [test/Hexalith.Builds.Module.Tests/SupportedPlatformPinsCatalogTests.cs:75] — `DuplicateSelectionNamesField` claims duplicate keys "fail even when their values agree", but injects `daprSdkVersion` `0.0.1` while the snapshot holds `1.18.10`. `PlatformVersionCatalog.Parse` rejects every duplicate through `TryAdd`, yet a regression that rejected only conflicting duplicates would keep the test green. Fix: inject the snapshot's own `daprSdkVersion` value. (blind-hunter, low)
- [x] [Review][Patch] The README misstates which commands probe Aspire [README.md:277] — it says "`run` and live `test`", but `ModuleCommandExecutionService.cs:270-273` probes for `run` and `test` whenever the manifest is executable (descriptor assemblies), for any profile, so `test --profile full` also yields HXR015. The README never defines "live `test`", and `live` is also a profile name. Fix: say "`run` and `test` of executable manifests". (acceptance-auditor, low)
- [x] [Review][Patch] Per-consumer catalog evaluation bypasses the repository SDK selection [Tools/evaluated_catalog.py:58] — with `consumer_project_name`, both `_run` calls (`:58`, `:82`) evaluate the temporary `<name>.proj` from the temporary directory, so the repository `global.json` no longer selects the SDK. The neutral evaluation and the SDK observer (`:279`) run from the repository, which B3-4 required for that reason. Fix: pass `working_directory=path.parent` to both calls. (edge-case-hunter, low)

Rejected (loop 8):

- BH1+EH26 (false, carried BH5+VG-O3+EH15): The `PlatformVersionCatalogSource` scenario guards the B3-6 removal; honoring the property again would make the alternate catalog agree with the override and the build succeed.
- BH2+EH18 (false, carried BH12): A package without NuGet.Versioning.dll cannot pass. The installed `down` on the positive v1 manifest reaches `ModuleManifestLoader` → `SupportedPlatformPins` → `PlatformVersionCatalog.Parse` and must return HXI001. The in-process probe resolves the SDK 10.0.401 copy, whose assembly version is exactly 7.9.0.0.
- BH3+EH1 (low, carried BH3+EH1/BH6/BH15): Inherited SDK environment values and Debug-only consumer observation.
- BH4+EH4 (low): The observer imports `Directory.Build.props` before the project body, but the catalog assigns `HexalithAspireAppHostSdkVersion` unconditionally after that import and Builds' `Directory.Build.props` sets no catalog property (carried BH17), so the observed SDK matches the real build. Mirroring SDK-internal import placement means restructuring the observer.
- BH5 (rejected, carried B2-10/BH8): The spec change log retains the duplicate public/engine probe, and probing Aspire before Dapr/Docker follows the spec ordering.
- BH6+EH21 (false, carried BH9/BH5+EH9): The real CLI prints one `13.6.0+<hash>` line; extra stdout lines were never observed.
- BH7 (rejected, carried BH13): The spec mandates the Windows guards for shell-script fakes.
- BH8 (low, carried BH10/BH6): Per-build generator cost and missing `FileWrites`.
- BH9+EH15 (low, carried BH10): The restore scratch sits under `Props/` deliberately to inherit the repository NuGet.config hierarchy, exists only on a cache miss and is removed in `finally`.
- BH10 (false, carried EH9): NuGet treats `13.*` as a floating minimum; the spec mandates NuGet range semantics and acceptance of wildcard ranges.
- BH11+EH16 (low, carried BH4/EH14/BH7): No catalog selection is configuration- or framework-conditional.
- BH12+EH17 (false): The writer starts `dotnet` through `ProcessStartInfo`, so it never sets `$LASTEXITCODE`. The value checked at `test-g4-tool-package-contracts.ps1:952` comes from the package build script, which throws on any nonzero `dotnet` exit, and the gate resets it to 0. A failing writer reaches `exit 1`.
- BH13 (false/low, carried BH12+AA4): A failed Folders `msbuild` yields a null pin and throws; the double increment and no-op `Replace` are cosmetic.
- BH14 (maybe-false; low if true): The `/tmp` rebuild copies no `global.json`, so it uses the host's newest SDK. No scenario result was shown to depend on the SDK band, and here the newest SDK is the pinned 10.0.401. Settling it needs a host whose newest SDK differs from the pin.
- BH15+EH25 (false): `run_evaluated_catalog_controls` returns `34 + …` constants, so asserting its value in the CI wrapper cannot detect dropped scenarios; each scenario asserts itself. The twice-run controls are carried evaluation cost (BH15/B2-9).
- BH16 (false, carried BH5/BH15): The spec mandates the catalog-derived Dapr target; G6 `direct_pin_issues` compares catalog packages with the owner-approved tuple.
- BH17 (low, carried loop-5 BH15/AA3): NuGet accepts leading zeros in release segments, and the validators follow the spec's NuGet semantics.
- BH18 (false, carried BH13/EH20): Tooling is `IsPackable=false` with no external compile-time consumers.
- BH19+EH10 (low, carried EH13/BH20/BH10+EH7): A malformed project, a missing Python or an MSBuild failure aborts the validator loudly.
- BH20 (low): `CatalogSelected` uses literal equality, but no project aliases or pads the catalog property, and a mismatch fails loudly as an unlisted exception.
- BH21 (low, carried BH16/BH22/B2-9): Module-loading placement, duplicated loader blocks and per-function evaluation cost.
- BH23 (false): The live lane is opt-in through `HEXALITH_G4_LIVE`, and its skip reason names the catalog Aspire CLI prerequisite; CI deliberately runs no live lane.
- BH24+AA1 (false, carried BH18/BH23): The paragraph says publication grants no acceptance and Story 1.9 owns the first acceptance, so tags `v4.27.5`–`v4.30.1` are not implied accepted. The `4.27.4` bound is spec-mandated and the story counts are a historical record.
- BH25 (false): `.editorconfig` sets `insert_final_newline = false` for `*.cs`, and `CompositionToolchainPins.cs` already lacked a final newline at `fef0318`.
- VG1 (low, carried VG2): The Builds-owner `CatalogSelected` branch remains untested. It runs only under `-WorkspaceRoot`, which CI does not use (carried BH4-5), it was demonstrated to work, and the AppHost selects its SDK through the catalog property directly. The fix needs a fixture workspace and two scenarios.
- VG-O1+EH2 (low, carried EH4/BH18+EH4): A versionless, `global.json`-pinned Aspire SDK fails loudly, and no workspace project declares one.
- AA3 (low): The offline reader names all three Redis fields in one message. The build-time writer names the exact property, and every embedded snapshot is validated at build; splitting the check adds branches.
- EH3 (low, carried EH5/B3-2): Imports using SDK-defined paths fail loudly and occur in no consumer.
- EH5 (low): Per-consumer re-evaluation recognizes only `==` `MSBuildProjectName` conditions with case-sensitive stems. The catalog's only such condition is the Folders `==` form with an exact-case project; arbitrary condition forms need general per-consumer evaluation.
- EH6 (low, carried AA5+EH9/EH10/BH5-9/EH7-2): Consumer overrides of catalog properties in package items; none exist.
- EH7 (low, carried BH7-10): Namespaced package elements; no controlled declaration uses one.
- EH8 (low, carried EH13): A malformed Projects AppHost aborts loudly.
- EH11 (low, carried BH5-3/EH7-3): Property-versioned non-Aspire `Import Sdk` declarations.
- EH12 (low, carried loop-5 EH7): A Builds checkout under another leaf name fails loudly as unlisted.
- EH13 (low, carried BH14/EH8): Only stderr warnings could corrupt the evaluator JSON.
- EH14 (false): The writer's own `msbuild -preprocess`/`-getItem` calls (`:89`, `:106`) run before `nuget locals` (`:169`) and would absorb any first-run banner; extra `nuget locals` output lines were never observed.
- EH19 (false): Production runs one qualification per `pwsh` process. Only the gate runs several in-process, and all its synthetic packages embed the same Tooling.dll, so a reused assembly carries the identical catalog.
- EH20 (low): The gate deliberately packs a real catalog-bearing assembly so the installed catalog check stays mandatory, and its writer reuses the nuspec cached by the gate's own Tooling build. Mocking the writer adds parameters.
- EH22 (low, carried EH12/EH14/EH10): An invalid embedded snapshot is always rejected at build.
- EH23 (low, carried EH4-3): An inherited `HexalithVersionsLoaded` marker.
- EH24 (false): Every invocation the repository uses (`python3 Tools/<script>.py`) puts `Tools` on `sys.path`; the import fails loudly only under an unused invocation.
- EH27 (low, carried loop-6 EH16): A registry-with-port Redis image is not selected and fails loudly.
- EH28 (low): Tolerant cleanup is the loop-6 fix for the locked probe DLL and leaves only a temporary directory on Windows. Unloading through a collectible load context is more than a direct correction.

Code review 2026-10-09 (loop 9) of Builds `fef0318..6c78378`, with the generated `Tools/package-version-audit.json` excluded. Layers: blind-hunter, edge-case-hunter, verification-gap and acceptance-auditor; none failed. The acceptance auditor found no AC1–AC4 or matrix-row violations; it reran the Python CI wrapper (103/3/47 controls) and the real 3.117.1 pair validation, both passing. Paths are relative to `references/Hexalith.Builds`.

- [x] [Review][Patch] The README's co-edit paragraph requires bound-fixture requalification only for EventStore changes [README.md:258] — `G4P0AcceptanceValidator.cs:98-102` checks bound evidence `platformPins` against the catalog-backed `SupportedPlatformPins` for all four v1 pins, and each of `"3.117.1"`, `"1.18.2"`, `"1.18.10"` and `"4.6.0"` appears in 15 files under `test/fixtures/evidence/acceptance/bound`. A catalog-only Dapr runtime, Dapr SDK or FrontComposer change therefore fails the Evidence suite (HXE202), which the README does not warn about. Fix: say that any change to the four v1 pins requires requalifying the bound fixtures under `test/fixtures`, and that an EventStore change additionally needs the two qualification scripts updated. (acceptance-auditor, low)
- [x] [Review][Patch] Fake Dapr homes in toolchain tests hard-code the selected CLI/runtime versions [test/Hexalith.Builds.Module.Tests/CompositionEngineTests.cs:79] — `CompositionEngineTests.cs:79` and `:318`, and `CompositionPrerequisiteProbeTests.cs:102` and `:132`, pass `CreateDaprHome(root, "1.18.0", "1.18.2")` where they need the selected toolchain. The Dapr CLI is not a v1 pin, so a catalog-only `HexalithDaprCliVersion` change is meant to need no other edits, yet all four tests would then get HXR012 instead of their asserted HXR014, topology, HXR013 or available outcome. `CompositionTestFiles.CreateAspire` already reads `CompositionToolchainPins`. Fix: pass `CompositionToolchainPins.DaprCliVersion` and `CompositionToolchainPins.DaprRuntimeVersion` in those four calls. (acceptance-auditor, low)
- [x] [Review][Patch] Scripts that load the net10.0 Tooling assembly do not declare their PowerShell 7.6 minimum [Tools/test-platform-version-catalog.ps1:1] — the README states the 7.6 requirement, but neither `test-platform-version-catalog.ps1` nor `test-g4-tool-package-contracts.ps1` (also called by `verify-g4-tool-release.ps1`) declares it. On the common 7.4 LTS they fail with an opaque assembly-load error instead of naming the version. Fix: add `#Requires -Version 7.6` to both scripts. (blind-hunter, low)
- [x] [Review][Defer] Python SDK scanners match `Aspire.AppHost.Sdk` case-sensitively [Tools/evaluated_catalog.py:112] — deferred: carried, already recorded in `../../../deferred-work.md`, no new ledger entry. (blind-hunter+edge-case-hunter)
- [x] [Review][Defer] Aspire SDK declarations supplied only through imported files are not observed [Tools/evaluated_catalog.py:110] — deferred: carried B3-1/E3-1, already recorded in `../../../deferred-work.md`, no new ledger entry. (edge-case-hunter)
- [x] [Review][Defer] Workflow/action Dapr CLI and runtime defaults and G6 `effective_tuple` CLI versions are not checked against the catalog [Github/workflows/domain-ci.yml:28] — deferred: carried, already recorded in `../../../deferred-work.md`, no new ledger entry. (blind-hunter)

Rejected (loop 9):

- BH1 (false, carried EH16/BH12): The spec fixes Builds AppHost SDK 13.6.0 and Aspire.Hosting 13.6.1 as distinct selections; module AppHost pins are pre-existing allowlisted exceptions.
- BH2 (false, carried BH8-1): The spec requires the Aspire CLI to match the Builds AppHost SDK, which is what HXR015 checks.
- BH3+EH9 (low, carried BH9/BH6+EH21): The real CLI prints one `13.6.0+<hash>` line; extra stdout lines were never observed.
- BH4 (rejected, carried B2-10/BH8): The spec change log retains the duplicate public/engine probe, and the Aspire-first ordering follows the spec.
- BH5 (low, carried BH10/BH6/BH8): Per-build and design-time generator cost and the missing `FileWrites`.
- BH6 (false, carried BH11/BH5+VG-O3+EH15): The `PlatformVersionCatalogSource` scenario guards the B3-6 removal.
- BH7+EH16 (false, carried BH12/BH2+EH18): A package without NuGet.Versioning.dll fails the installed `down` HXI001 check, and production preloads the SDK 7.9.0 copy.
- BH8+VG1+VG-O1 (false, carried loop-5 BH1/BH7-3): Reproduced again in this loop. `<Import Project="Sdk.props" Sdk="Aspire.AppHost.Sdk/13.4.2" />` fails evaluation with MSB4236, so a slash-form import cannot carry SDK drift in any project that builds. No workspace project declares one.
- BH10a+VG2+EH2 (low, carried EH4/VG-O1+EH2): The verification layer showed the previous validator accepted a versionless `Sdk="Aspire.AppHost.Sdk"` with a `global.json` `msbuild-sdks` pin, and that the new one aborts. No workspace project declares a versionless Aspire SDK (Works pairs its `global.json` pin with an explicit `/13.5.4`). The failure is loud and names the project, and skipping versionless declarations in the shared helper would weaken the fail-closed G6/runtime path, so a fix needs a validator-only branch.
- BH10b+EH17 (low, carried EH13/BH20/BH10+EH7): A malformed project aborts the exceptions validator loudly.
- BH11 (low, carried BH4-1/B3-3/BH7): The scanner observes Debug/source declarations by design; no controlled SDK selection is configuration- or framework-conditional.
- BH12 (low, carried BH15/B2-9/BH11): Python evaluation cost and the twice-run import-group controls.
- BH13 (false, carried BH15+EH25): Each scenario asserts itself; the return-value constants cannot detect a dropped scenario.
- BH14+EH19 (rejected, carried BH13): The spec mandates Windows guards for the shell-script fakes.
- BH16a (false): The pre-change Dapr validator never compared the SDK with the runtime major.minor; it hard-coded `1.18.10`. The catalog-derived target is spec-mandated.
- BH16b (low, carried BH17/loop-5 BH15): NuGet accepts leading zeros in release segments.
- BH17a (low, carried EH28): Tolerant cleanup of the locked probe DLL.
- BH17b (low): The incremental-rebuild scenario compares `LastWriteTimeUtc`; a missed rewrite needs a coarse-timestamp filesystem, which neither CI nor development hosts use, and a content-hash check adds test plumbing.
- BH17c (false, carried BH12+AA4/BH13): A failed Folders `msbuild` yields a null pin and throws.
- BH18 (low/false, carried BH18/BH23/BH16/BH25/BH22/BH10): Story-specific README counts are a historical record; the facade docs still hold; `.editorconfig` disables final newlines for `*.cs`; module-loading placement and scratch-folder placement are carried.
- VG3 (low, carried VG2/VG1): The Builds-owner `CatalogSelected` branch remains untested and runs only under `-WorkspaceRoot`. Covering it needs a submodule fixture workspace and two scenarios.
- VG-O2 (low, carried BH7-10/EH7): Namespaced package elements; no controlled declaration uses one.
- AA3 (low): The real 3.109.0 nuspec declares the minimum range `13.5.1-beta.767`, while the historical scenarios use exact and bounded forms. These are the spec-mandated fixed synthetic fixtures, chosen to exercise exact and bounded semantics. Real minimum-range metadata is already covered through the current 3.117.1 pair, and matching history would mean adding scenarios.
- EH1+EH21 (low, carried BH1+EH6/BH5-8/EH2): Property-versioned root `Sdk` forms are reported as catalog-aligned. When `global.json` pins the SDK, MSBuild silently uses that pin rather than failing loudly, but no consumer declares a root-form property version, and the fix restructures capture order.
- EH5 (low, carried loop-8 EH5/EH8-3): Only literal `MSBuildProjectName ==` conditions are re-evaluated; the catalog's only such condition is the Folders form.
- EH6+EH20 (false, carried EH8): An empty evaluated version reaches `inventory`, which fails with "Consumer pin drift" against the baseline tuple. The Tooling build writer also rejects empty selections.
- EH7 (low, carried BH5-9/EH7-2): Consumer overrides of catalog properties; none exist.
- EH8 (false, carried EH9/BH10): NuGet treats `13.*` as a floating minimum; the spec mandates NuGet range semantics including wildcard ranges.
- EH10 (low, carried BH4-10/EH12): An invalid `AspireProbeTimeout` is a programmer guard.
- EH11 (low, carried EH12/EH14/EH22): The embedded snapshot is always validated at build; a `JsonException` needs malformed JSON passed to public `Parse`.
- EH12 (low, carried EH16/EH27): A registry-with-port Redis image is not selected and fails loudly.
- EH13 (false, carried loop-8 EH14): Earlier MSBuild calls absorb any first-run banner; extra `nuget locals` lines were never observed.
- EH14 (low, carried BH10/BH9+EH15): The restore scratch folder exists only on a cache miss and is removed in `finally`.
- EH15 (false, carried BH12+EH17): The checked `$LASTEXITCODE` comes from the package build script, which throws on a nonzero `dotnet` exit.
- EH18 (low, carried BH5-3/EH7-3/EH11): Property-versioned non-Aspire `Import Sdk` declarations; none exist.
- EH22 (low, carried loop-5 AA3): `VersionsEqual` follows the spec-mandated NuGet `VersionRelease` semantics.

## Implementation Notes

- Catalog generation reads evaluated CPM items and non-NuGet properties, resolves the selected EventStore.Aspire nuspec through the NuGet cache/configured sources, and uses NuGet range semantics before embedding the deterministic snapshot.
- Both the composition engine and public executable run/test path probe Aspire before descriptor discovery. Version/build metadata handling and unavailable outcomes are covered with injected executable paths and finite bounds.
- AppHost SDK imports and their scanners consume the catalog property. Existing selections, Folders exception, catalog BOM/CRLF and bound evidence bytes are preserved.
- Implementation began at Builds revision `fef031806321793c9effb17235c2465118984432`; the preserved spec baseline is `fc2e186fcd9dc29434e9e3448a8c775eb83ac9ff`. The intervening CI shard change predates this implementation. Concurrent Platform custody edits and commits are outside this story.

## Spec Change Log

- 2026-10-08, review loop 1: BH1/BH3/BH7/BH8/EH6 exposed missing technical requirements outside the frozen intent. Added the review-derived implementation rules above to prevent neutral/build evaluation drift, ambiguous declarations, wrong framework metadata and tests tied to live pins. KEEP: deterministic embedded snapshot and pin facades; bounded Aspire probing in both engine/public paths before descriptors; all passing lifecycle/no-artifact tests; Folders exception; existing pins, BOM/CRLF, bound fixtures and evidence; catalog/Dapr/SDK CI gates, README acceptance status, and installed-tool probe behavior. Re-derive from the archived implementation at `/tmp/bmad-build-1-2-implementation-87qjkoql.diff`, preserving these successful parts while correcting every confirmed review defect. The lower patch entries remain applicable during re-derivation.

- 2026-10-08, review loop 2: B2-1/B2-2/B2-3/B2-4/B2-6/E2-2/E2-4 exposed missing effective-project SDK evaluation, environment isolation, build context and revision-bound audit requirements. Added technical rules above to avoid false SDK drift, hidden overrides, environment-selected pins and a broken preexisting CI gate. KEEP: all review-loop-1 catalog/resource/metadata fixes, NuGet semantics, strict images, historical controls, positive startup/no-artifact coverage, fixed synthetic catalogs and Windows skip diagnostics; all original selections, Folders exception, BOM/CRLF, 515 bound evidence/fixture files and unrelated user changes. Re-derive the passing implementation from `/tmp/bmad-build-1-2-review2-msm246wm.diff`; apply all surviving loop-2 patches. Retain duplicate public/engine prerequisite checks. The package audit remains unchanged pending separately authorized local commit; no audit or acceptance claim may be fabricated to make this gate green.

## Review Triage Log

| Finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| BH1 | medium | bad_spec | Tooling.csproj invokes a neutral evaluation without the build globals; the catalog defaults explicitly permit controlled property overrides, so the AppHost graph can select values unlike the embedded snapshot. Align or consistently reject effective build selections. |
| BH2 | medium | patch | The Exec output concatenates MSBuildProjectDirectory with IntermediateOutputPath while EmbeddedResource uses IntermediateOutputPath alone; absolute intermediate paths therefore diverge. |
| BH3 | medium | bad_spec | The duplicate-property reproduction generated a successful snapshot because MSBuild collapsed duplicate unconditional SDK declarations. The matrix requires ambiguous required selections to fail. |
| BH4 | medium | patch | The parent reran the wildcard-range reproduction: NuGet generation succeeds but Parse rejects it. The range regex also accepts nonnumeric and inverted bounds, unlike NuGet validation. |
| BH5 | medium | patch | The parent reran the uppercase-image snapshot: generation accepts Docker.io/library/redis through case-insensitive matching while Parse rejects it. |
| BH6 | medium | patch | The parent reran the bad-image snapshot: docker.io//library/redis is accepted; empty repository path components cause the composed image to be unusable. |
| BH7 | medium | bad_spec | The writer aggregates all matching dependencies across framework groups, so compatible net10.0 metadata is rejected when another framework legitimately selects a different range. |
| BH8 | medium | bad_spec | Both new Python property maps read raw XML and expand once; imports, group conditions and nested references can resolve correctly through MSBuild yet remain unresolved or incorrect in SDK audits. |
| BH9 | medium | patch | The parent reran the scanner reproduction: active single-quoted imports yield zero pins, while a commented import yields one. XML parsing is required for the newly added import path. |
| BH10 | medium | patch | CreateAspire writes a POSIX script. MissingPrerequisitesStopBeforeAnyResourceAsync and RunWithInvalidExecutableDescriptorFailsBeforeRuntimeAsync have no Windows guard, so the new probe preempts their asserted diagnostics on Windows. |
| EH1 | medium | patch | Duplicate root cause of BH4: the generated wildcard NuGet range is rejected by the offline parser. |
| EH2 | medium | patch | The writer XPath selects matching dependency elements anywhere in the nuspec; a dependency under description is consequently accepted despite missing actual metadata/dependencies requirements. |
| EH3 | medium | patch | Duplicate root cause of BH2: generator and resource paths diverge for absolute intermediate paths. |
| EH4 | medium | bad_spec | Duplicate root cause of BH1: effective build overrides are absent from the separate snapshot evaluation. |
| EH5 | low | patch | CreateAspire appends +test-build to the full selected SDK string; a selected version containing metadata emits two plus separators. Strip existing metadata before appending test metadata. |
| EH6 | medium | bad_spec | Contract scenarios use the live catalog plus replacements keyed to 3.117.1 and the current Toolkit value; future catalog-only changes leave synthetic nuspec identities inconsistent. Separate fixed historical/current regression inputs from the actual catalog probe. |
| EH7 | medium | patch | The snapshot regex accepts inverted bounds and numeric prerelease identifiers with leading zeros. NuGet parsing rejects those values, so generated and parsed strictness diverge. |
| VG1 | medium | patch | Pre-verified: normal CI invokes the historical wrapper, which calls only run_controls()==103; mutation evidence confirms explicit import recognition can regress while all 103 controls pass. Call the three new controls separately without changing retained counts. |
| VG2 | medium | patch | Verified by parent wildcard reproduction and parser inspection: valid NuGet ranges can be rejected by the offline reader; same cause as BH4/EH1/EH7. |
| B2-1 | medium | bad_spec | The unchanged revision-bound package audit rejects the new catalog dependency and changed AppHost/Tooling declarations (11 failures); both CI workflows run this gate. The plan omitted the commit-bound audit refresh, which requires a real committed declaration revision and cannot be replaced with fabricated hashes. |
| B2-2 | medium | bad_spec | The generator inherits MSBuild selection properties from its environment; setting HexalithFrontComposerVersion changes the embedded version while the catalog bytes remain unchanged. Matching inherited build/evaluation values does not establish catalog authority. |
| B2-3 | medium | bad_spec | Python SDK scanners expand version expressions against neutral catalog properties; a consuming project override before its SDK import is ignored, concealing actual SDK drift from direct_pin_issues and runtime inventory. |
| B2-4 | medium | bad_spec | Python and PowerShell SDK import scans do not evaluate Import conditions. A false-condition import is reported as an active selection, creating false drift and spurious runtime required packages. |
| B2-5 | medium | patch | PowerShell scans unrelated SDK imports but resolves only the Aspire property; an unrelated property-based SDK version throws and prevents the controlled Aspire audit. Restrict controlled validation to Aspire declarations. |
| B2-6 | medium | bad_spec | The generator's MSBuild evaluation omits Configuration and TargetFramework; a legitimate conditional catalog selection in the consuming build disagrees with neutral generation. Pass the defined build evaluation context while retaining rejection of selection overrides outside catalog authority. |
| B2-7 | medium | patch | PlatformVersionCatalog.Parse validates range grammar but never checks that the selected Toolkit version satisfies it; an incompatible serialized snapshot is accepted by the advertised strict offline parser. |
| B2-8 | medium | patch | The newly imported evaluated_catalog.py is outside G6 policy materialFiles and the existing Builds/src prefix. Changing current selection evaluation leaves the material fingerprint unchanged; include the helper without altering approval or retained captures. |
| B2-9 | low | patch | direct_pin_issues independently runs the same two-process catalog evaluation for every resolved project, yielding 24 launches for the current project list. Reuse one properties/items result within that call. |
| B2-10 | low | rejected | Public execution and direct engine execution both probe Aspire, adding a second short version call. Both protect supported entry points; eliminating duplication requires coordination state/branches for an uncommon changing-executable case, beyond a direct correction. |
| E2-1 | medium | patch | Python matches raw XML tags for SDK imports, so MSBuild's supported XML namespace hides active Aspire imports and drift. Normalize local tag names. |
| E2-2 | medium | bad_spec | Same demonstrated inactive-import defect as B2-4: runtime required_packages includes a false-condition SDK import and demands a package that the project does not use. |
| E2-3 | medium | patch | PowerShell expands the catalog SDK property only on element/import declarations; a root Project Sdk expression is returned unresolved and incorrectly treated as a literal exception. Apply the same controlled resolution/catalog-selection handling to the root form. |
| E2-4 | medium | bad_spec | Same demonstrated inherited-environment authority bypass as B2-2: a FrontComposer environment variable changes the generated snapshot without editing the catalog. |
| V2-1 | medium | patch | Pre-verified: positive fake Aspire scripts ignore arguments, so omitting or misspelling --version survives the passing version tests. Make the fakes require exactly --version and retain positive assertions. |
| V2-2 | medium | patch | Pre-verified: normal evaluated-catalog controls exercise runtime inventory but do not cover the G6 direct_pin_issues consumer. Add aligned and changed-SDK scenarios through that actual consumer in the registered controls. |
| P2-1 | medium | patch | Parent reproduction: HexalithAspireAppHostSdkVersion=99.0.0 followed by validate-package-version-exceptions.ps1 exits 0 and validates 15 exceptions. Its direct neutral catalog evaluation still inherits the same injected SDK value as the consumer. Compare against environment-free authority or reject this demonstrated inherited selection. |
| P2-2 | medium | patch | Parent reproduction sets SDK property 99.0.0 before an Aspire SDK import and 13.6.0 after it; project_sdk_selections returns 13.6.0. SDK imports resolve during the property/import pass, while the transformed items see final properties, so actual SDK drift is hidden. Capture the value/activation at the declaration point before emitting observation items. |
| P2-3 | medium | patch | Parent reproduction of a false-condition ImportGroup containing an Aspire SDK import raises MSB4018 during transformed XML evaluation. The helper inserts PropertyGroup/ItemGroup children beneath ImportGroup, where MSBuild permits only Import nodes. Flatten transformed groups into valid siblings while preserving declaration-point group/child activation; cover active and inactive groups. |


| B3-1 | medium | defer | Parent reproduced an imported-only SDK returning no pins. The source-start G6/runtime/exception scanners read only the project's XML, so the same transitive-import gap predates this story; no existing consumer was changed to declare its SDK indirectly. Record one shared deferred import-closure issue with E3-1. |
| B3-2 | low | rejected | Parent reproduced a second SDK import conditioned on SDK-provided IsAspireHost being omitted. Current Builds/Folders declarations do not depend on SDK side effects to choose another SDK; this requires uncommon mixed SDK declarations, and preserving arbitrary SDK effects requires resolver/property simulation beyond a direct correction. Keep the SDK-free observation contract. |
| B3-3 | low | rejected | Parent reproduced an inactive Release-only SDK import producing no Debug observation. Runtime inventory expressly captures minimum Debug/source declarations; no current controlled consumer has a Release-specific SDK selection. Extending the exception scanner to multiple configurations needs configuration APIs and consumer routing, beyond a direct correction for an uncommon alternate-SDK declaration. |
| B3-4 | medium | patch | Parent put an unavailable 111.0.100 global.json beside the consumer: its actual dotnet selection exits 155, while the helper succeeds from its temporary runner directory. Keep the temporary runner but launch it from the consumer directory so the repository's SDK selection applies. |
| B3-5 | false | rejected | The registered Python controls use temporary SDK-free fixture projects. The official [Ubuntu 24.04 runner inventory](https://raw.githubusercontent.com/actions/runner-images/main/images/ubuntu/Ubuntu2404-Readme.md) includes .NET SDK 10.0.401 and other MSBuild/Roslyn-capable SDKs; neither an unavailable toolchain nor a required feature-band mismatch occurs in this job. The verification reviewer independently withdrew this candidate. |
| B3-6 | medium | patch | Parent ran GeneratePlatformVersionCatalog with an alternate catalog and matching global Dapr runtime override: it succeeded and emitted 2.3.4 while the owning catalog selects 1.18.2. Remove the unnecessary overridable production catalog-source property and pass the owning path directly; retain standalone fixture CatalogPath support. |
| B3-7 | medium | patch | Parent passed TargetFramework=net8.0 with distinct net8/net10 metadata ranges: the writer selected net10 [13,14) and succeeded despite net8 [12,13) rejecting the Toolkit. Use the already-supplied TargetFramework for restore/group selection/diagnostics; default net10 remains unchanged. |
| B3-8 | medium | patch | Parent generated a snapshot for docker.io/library/redis..bad, which both existing image regexes accept. The [Docker reference component grammar](https://raw.githubusercontent.com/distribution/reference/main/regexp.go) permits a single dot separator between alphanumeric components, so this name is malformed. Correct both build/offline regexes and cover the demonstrated components. |
| B3-9 | medium | patch | Parent supplied selected and Wrong.Package ID nodes in one metadata element; generation accepted the ambiguous identity. Require one metadata element and exactly one ID/version before existing identity and dependency checks. |
| B3-10 | medium | patch | Parent set all six Dapr packages to 1.18.10-beta.01; the newly catalog-derived validator succeeded. Correct its existing version predicate to reject numeric prerelease leading zeros and retain valid release/prerelease/build forms. |
| E3-1 | medium | defer | Parent reproduced the same imported-only SDK omission as B3-1 and confirmed it in the source-start scanners. Shared pre-existing import-closure cause; append only one deferred entry for the group. |
| E3-2 | medium | patch | Parent reproduced the same non-net10 dependency-group selection as B3-7. One shared literal-framework correction preserves the selected net10 matrix and fixes the supplied-framework path. |
| BH4-1 | low | rejected | An SDK import conditioned on a command-line TargetFramework can be omitted by the source-start Debug observation, which does not supply that global property. The current controlled AppHost import is unconditional; extending the scanner to arbitrary build dimensions adds a configuration matrix for an uncommon alternate declaration. |
| BH4-2 | low | rejected (carried B3-3) | The scanner intentionally observes the minimum Debug/source declarations; Release-only declarations were previously triaged as an uncommon alternate configuration. |
| BH4-3 | low | rejected | A custom DirectoryBuildPropsPath or ImportDirectoryBuildProps setting could change the manual props import. No current controlled consumer uses either override, and reproducing all MSBuild import-customization behavior would add substantial scanner complexity. |
| BH4-4 | medium | patch | The literal SDK collector lost versioned non-Aspire `Import Sdk` declarations. A direct import of Microsoft.Build.NoTargets/3.7.0 bypasses the closed allowlist; collect that form and add a failing fixture. |
| BH4-5 | medium | defer | Builds CI and release call the inventory-only exception mode without WorkspaceRoot; this invocation predates Story 1.2, and the workspace scan cannot run in a standalone Builds checkout containing an inventory for other module owners. The new fixture suite covers scanner behavior, while workspace-wide enforcement needs a separate integration gate. |
| BH4-6 | low | rejected | Two active conditional PropertyGroups can assign a required property and leave a deterministic final value. The explicit authoring guard covers unconditional and self-default declarations while allowing intentional conditional exceptions; evaluating arbitrary conditional alternatives to reject only overlapping ones is more complex than this uncommon authoring error warrants. |
| BH4-7 | medium | defer (carried B3-1/E3-1) | Imported-only Aspire SDK declarations remain outside the source-start scanner and are already recorded as the shared import-closure deferred work. |
| BH4-8 | low | defer (carried prior review) | Case-variant Aspire IDs remain outside the Python source scanner; this was previously deferred and the PowerShell exception allowlist now fails closed for the case variant. |
| BH4-9 | low | defer (carried prior review) | Domain workflow and Dapr action default pins predate this story and were already deferred outside its Builds catalog consumer map. |
| BH4-10 | low | rejected | An invalid AspireProbeTimeout throws from a public developer-supplied options record before run creation; no supported invocation supplies an invalid value. Converting programming-error options to diagnostics requires extra command-path branches. |
| BH4-11 | medium | rejected (out of scope) | The cited deletion receipt checks are in Platform Custody, an unrelated module explicitly excluded by the frozen Builds-only intent; no Story 1.2 code uses that path. |
| BH4-12 | false | rejected | The broad baseline diff contains concurrent Platform work, but review provenance in this spec separately identifies the Builds implementation diff and preserves that work; this is not a defect in the catalog implementation. |
| EH4-1 | medium | defer (carried B3-1/E3-1) | The imported-only Aspire SDK omission matches the previously reproduced import-closure issue. |
| EH4-2 | low | defer (carried prior review) | The case-variant Aspire SDK ID omission matches the previously deferred Python scanner issue. |
| EH4-3 | low | rejected | An inherited HexalithVersionsLoaded=true skips the root wrapper import, but the catalog generator removes that inherited marker and a consuming restore without central PackageVersion items fails loudly. This unusual environment override does not create an alternate selected version authority; changing the marker contract adds complexity. |
| VG4-1 | medium | patch | The verification reviewer executed a valid fixture with an unlisted non-Aspire `Import Sdk` pin and observed exit 0. The actual allowlist collector and fixture suite omit that form; the same direct correction as BH4-4 applies. |
| BH5-1 | medium | defer (carried B3-1/E3-1) | An active ordinary import containing the only Aspire SDK still bypasses the source-start scanner; the prior shared import-closure defect and deferred entry remain applicable. |
| BH5-2 | low | defer (carried BH4-8) | Python's exact `Aspire.AppHost.Sdk` ID comparison still misses case variants; the earlier case-variant scanner disposition remains applicable. |
| BH5-3 | low | rejected | A property-versioned non-Aspire `Import Sdk` is skipped by the literal collector, but no controlled consumer uses one; resolving unrelated SDK properties would reverse the deliberate unrelated-SDK boundary and require a broader evaluator. |
| BH5-4 | low | rejected | A literal non-Aspire `Import Sdk` with `Condition="false"` is collected before condition evaluation and could cause a false exception failure; no workspace consumer uses it, and evaluating arbitrary import conditions requires more than a direct correction. |
| BH5-5 | low | rejected (carried B3-3) | Release-only SDK declarations remain outside the intentional minimum Debug/source inventory, with no current controlled consumer using one. |
| BH5-6 | low | rejected (carried BH4-1) | A command-line TargetFramework-conditioned SDK can be omitted, but the current controlled AppHost import is unconditional and the earlier configuration-matrix decision still applies. |
| BH5-7 | low | rejected (carried B3-2) | SDK-provided properties can alter synthetic evaluation, but current controlled declarations do not depend on SDK side effects; reproducing arbitrary SDK behavior remains a complex alternate case. |
| BH5-8 | low | rejected (carried BH1/EH6) | Early root and `<Sdk>` resolution can differ from the synthetic default, but current consumers use a later import and real builds fail loudly; the earlier build-order disposition still applies. |
| BH5-9 | low | rejected (carried EH10) | Neutral package-item evaluation can miss a consumer override of a self-defaulted catalog property; no consumer uses such an override, and the earlier low-impact disposition remains applicable. |
| BH5-10 | low | defer (carried BH4-9) | Project and domain workflow CLI/runtime selections predate this story and remain outside the Builds catalog consumer map already recorded for later work. |
| BH5-11 | medium | defer (carried BH4-5) | Builds CI still uses inventory-only exception validation; standalone Builds lacks all other owners, so the previously recorded separate workspace integration gate remains needed. |
| EH5-1 | medium | defer (carried B3-1/E3-1) | The imported-only Aspire SDK omission is the same reproduced source-start import-closure issue. |
| EH5-2 | low | rejected (carried EH5/VG-O2) | A lowercase, property-versioned Aspire import is skipped by the exact-ID PowerShell collector; no workspace project declares it, and expanding unrelated property-version resolution would change the established collector boundary. |
| EH5-3 | maybe-false | rejected (out of scope) | The Platform Custody buffer-mutation race is not demonstrated by a real storage reader; the cited code is unrelated Platform work explicitly excluded by this Builds-only intent. |
| VG5-1 | medium | patch | Valid Redis image variants only prove generator success and determinism; no test asserts that changed catalog image, tag, and digest selections reach the generated snapshot consumed by run planning. |

| EH7-1 | medium | defer (carried B3-1/E3-1) | carried: An active ordinary import can contain the sole Aspire SDK declaration; the source-start scanner returns no pins, as reproduced again by the verification reviewer. The existing deferred import-closure entry applies. |
| EH7-2 | low | rejected (carried BH5-9) | carried: A consumer property override can make raw PackageReference substitution differ from the real project evaluation, but no current controlled consumer uses one; the previously rejected uncommon-override disposition still applies. |
| EH7-3 | low | rejected (carried BH5-3) | carried: Property-versioned non-Aspire SDK imports are skipped by the literal collector. No controlled consumer uses this form, and broad unrelated-SDK property evaluation would reverse the existing collector boundary. |
| BH7-1 | medium | defer (carried B3-1/E3-1) | carried: The imported-only Aspire SDK omission is the reproduced pre-existing import-closure defect in the deferred ledger. |
| BH7-2 | low | defer (carried BH4-8/BH5-2) | carried: Exact Aspire SDK ID comparison misses case variants; the pre-existing Python scanner issue is already deferred. |
| BH7-3 | false | rejected (carried loop-6 BH7) | carried: MSBuild rejects slash-version Import Sdk syntax with MSB4236, so the cited form cannot be an active resolved SDK declaration. |
| BH7-4 | low | rejected (carried B3-3/BH5-5) | carried: The inventory intentionally observes Debug/source selections; no current controlled consumer has a Release-only SDK declaration. A configuration matrix would add complexity for an uncommon alternate declaration. |
| BH7-5 | low | rejected (carried loop-6 BH14) | carried: The writer already rejects duplicate controlled property declarations on Tooling builds. Python evaluation accepts the last SDK value only in an authoring-error path, with no current duplicate selection. |
| BH7-6 | low | rejected (carried BH5-3) | carried: The property-versioned non-Aspire import gap and deliberate unrelated-SDK evaluator boundary were already reviewed. |
| BH7-7 | low | rejected (carried BH5-4) | carried: An inactive literal non-Aspire SDK import can be reported as an exception, but no workspace consumer uses it; evaluating arbitrary conditions is beyond a direct correction. |
| BH7-8 | low | rejected (carried BH5-9) | carried: The neutral-property substitution can miss a consuming override, but none is used by current controlled consumers. |
| BH7-9 | medium | defer | The runtime inventory iterates raw PackageReference/PackageVersion XML and ignores item and parent conditions, so an inactive changed controlled pin can be reported as drift. The same loop predates this story in the recorded Builds baseline; evaluate package items in a later inventory change. |
| BH7-10 | low | rejected | The raw XML tag comparison omits legacy namespaced package elements, but the only discovered namespaced targets file has no controlled package declaration. Supporting this unused form would add parser paths without a current bad outcome. |
| BH7-11 | low | defer (carried BH4-9/BH5-10) | carried: Workflow and Dapr action CLI/runtime literals predate this story and already have a deferred catalog-alignment entry. |
| BH7-12 | medium | defer | In the VSTest shard, a zero exit sets PASS without checking for the expected TRX file; only the nonzero path checks it. The shard logic entered before this story's source-start revision and does not implement catalog authority; record a separate CI evidence follow-up. |
| BH7-13 | medium | defer (carried BH4-5/BH5-11) | carried: Standalone Builds CI invokes inventory-only exception validation, while a workspace-wide owner scan needs a separate integration gate already recorded in deferred work. |
| BH8-1 | false | rejected | The catalog has one Aspire CLI expectation: `CompositionToolchainPins.AspireAppHostSdkVersion` reads the selected AppHost SDK from the embedded snapshot. `Aspire.Hosting` is a deliberately distinct package selection, not a second CLI version. No independent Aspire CLI field exists to compare. |
| BH8-2 | medium | defer (carried B3-1/E3-1) | carried: An active ordinary import containing the sole Aspire SDK declaration is omitted by the source-start scanner; the existing deferred import-closure entry applies. |
| BH8-3 | low | defer (carried BH7-2) | carried: Exact-case Aspire SDK ID matching misses case variants in the Python scanner; the existing deferred entry applies. |
| BH8-4 | low | rejected (carried B3-2/BH5-7) | carried: A stripped unrelated SDK could supply a later Aspire condition, but current controlled declarations do not use SDK-supplied properties; reproducing arbitrary SDK effects requires a broader evaluator. |
| BH8-5 | low | rejected (carried B3-3/BH4-1) | carried: The source-start inventory intentionally observes Debug, and the current controlled AppHost SDK declaration is unconditional; a release/framework configuration matrix is an uncommon alternate path. |
| BH8-6 | medium | defer (carried BH7-9) | carried: Runtime inventory reads raw package items without their conditions. The loop predates this story and its follow-up is already in deferred work. |
| BH8-7 | low | rejected (carried BH7-7) | carried: The literal non-Aspire SDK collector can report an inactive import, but no workspace consumer uses one; evaluating arbitrary conditions is beyond a direct correction. |
| BH8-8 | low | rejected (carried loop-6 EH6) | carried: The collector's duplicate SDK-ID overwrite predates this story, and two conflicting SDK versions in one project are not used. |
| BH8-9 | medium | defer (carried BH4-5/BH7-13) | carried: Standalone Builds CI runs inventory-only validation; workspace-wide owner scanning has an existing deferred integration-gate entry. |
| BH8-10 | low | defer (carried BH4-9/BH7-11) | carried: Domain workflow and Dapr action CLI/runtime defaults predate this story and have an existing catalog-alignment deferred entry. |
| BH8-11 | medium | defer (carried BH7-12) | carried: A successful VSTest shard need not produce its expected TRX. This pre-existing shard issue is already deferred. |
| BH8-12 | low | rejected (carried BH7-5) | carried: The writer rejects duplicate controlled defaults during every Tooling build; the Python-only ambiguity is an authoring-error path without a current duplicate selection. |
| EH8-1 | medium | defer (carried B3-1/E3-1) | carried: An active ordinary import containing the sole Aspire SDK declaration is omitted by the source-start scanner; the existing deferred import-closure entry applies. |
| EH8-2 | low | rejected (carried BH7-7) | carried: An inactive literal non-Aspire SDK import can be reported as active, but no workspace consumer uses this form; arbitrary condition evaluation would add complexity. |
| EH8-3 | low | rejected (carried loop-6 EH5) | carried: Per-consumer re-evaluation recognizes literal `MSBuildProjectName ==` forms; the current catalog's only such condition is the exact-case Folders exception. Other forms need general per-consumer evaluation. |

## Verification

From Builds: `dotnet build test/Hexalith.Builds.Module.Tests -c Debug -m:1` and `dotnet build test/Hexalith.Builds.Evidence.Tests -c Debug -m:1`; run both built xUnit assemblies directly. Run catalog, Dapr, SDK-exception and affected Python fixture suites. Run fresh local `Tools/test-g4-tool-package-contracts.ps1 -SkipSourceValidation -RetainPackageDirectory` probes; retain commands/results. Check diffs and evidence hashes. Probes grant no acceptance.


Verification after review loop 1: both Debug builds succeeded without warnings/errors; module xUnit ran 466 tests and evidence xUnit ran 107, with no failures, skips or unrun tests on Linux. Final Windows skip diagnostics were then rebuilt and both affected tests passed. Catalog (64), Dapr (30), SDK exceptions (13), package artifacts (34), historical controls, retained 103 current controls and the separate SDK-import/evaluated-catalog controls passed. Two fresh installed-tool probes passed, including required controls; both remain release-ineligible. All 515 tracked evidence/fixture files match their baseline bytes under tracked checkout filters, and catalog BOM/CRLF are preserved.

Commands, logs, package inventories and matrix coverage are retained in [review1-verification.json](../../../../../references/Hexalith.Builds/artifacts/story-1-2-verification-20261008/review1-verification.json). The implementation review diff is `/tmp/bmad-build-1-2-review2-msm246wm.diff`.

Environmental limitation: `python3 Tools/test_g6_current.py` retains the three pre-existing missing-path errors because the suite assumes a Projects workspace and retained attempt-16 logs absent here. Both focused changed tests and the normal CI wrapper's self-contained current/historical controls pass. Its failure log is retained without weakening the broad gate.


Verification after review loop 2: both Debug builds pass with zero warnings/errors; Module tests pass 467/467 and Evidence tests 107/107 without failures or skips. Catalog (70), Dapr (30), SDK exceptions (25), artifact (34), retained 103 current controls, 3 SDK-import controls and 37 evaluated-project controls pass, including all six active/inactive ImportGroup scenarios. Both fresh installed-tool probes pass, one including required qualification controls; both remain release-ineligible. Every frozen matrix row remains covered by its passing full-assembly/script/installed-tool tests. All 515 tracked evidence/fixture files remain identical under checkout filters, and catalog BOM/CRLF and G6 approval/tuple are preserved. Parent verified all final log/inventory hashes and actual AppHost SDK/CPM evaluation, and whitespace checks pass with CRLF handling.

Final commands, precise audit failures, intermediate logs, package inventories and preservation proofs are retained in [verification.json](../../../../../references/Hexalith.Builds/artifacts/story-1-2-verification-20261008-v3/verification.json); the final review diff is `/tmp/bmad-build-1-2-review3-audit-b0klw2fn.diff`. The final independent review and all six direct corrections are complete.

Audit prerequisite resolved after the user's authorization: source commit `9566bafbc93118bd717cc610e11fc6584362ad18` passed pinned commitlint 21.2.3. Complete real-feed refresh records that exact revision for 305 packages and 147 families; the deterministic gate passes, generator fixtures pass 115 scenarios, and validator fixtures pass 103 scenarios. All 304 prior selections, 2,135 existing family-history entries and 4,960 existing package-history entries are preserved; only NuGet.Versioning 7.9.0 is newly selected. The same seven prior unresolved feed results remain explicitly unresolved. The completed refresh and updated [procedure](../../../../../references/Hexalith.Builds/Tools/README.md#revision-bound-audit-refresh) are included in the final audit commit recorded below. The broad G6 command retains its three pre-existing missing Projects-workspace/attempt-16 paths; focused changed tests and the normal CI wrapper pass.

Parent final verification: the normal CI wrapper passed after P2-3 with 37 evaluated-project controls and retained historical/103 current controls. The SDK exception suite passed 25 scenarios. Parent verified the complete final command/log inventory, both package inventory hashes, all 515 fixture/evidence files, whitespace handling and matrix coverage before the separate commit authorization; no remote operation was performed. The final implementation diff and SHA-256 are recorded in the current verification manifest.

Authorization recorded: on 2026-10-08 the user approved the two local Builds commits and real package audit refresh needed to finish this story. This authorization covers the prepared source/audit sequence and necessary review corrections. Preserve unrelated Platform work and existing selections; no push, package publication or Platform acceptance is authorized.

Final-review provenance: `/tmp/bmad-build-1-2-all-audit-hwri47av.diff` captures all changes since the preserved root/Builds baselines, including unrelated concurrent Platform work. The reviewers receive `/tmp/bmad-build-1-2-review3-audit-b0klw2fn.diff`, containing this story’s complete Builds implementation and audit against its actual source-start revision, so unrelated Platform custody edits and the preceding CI shard fix remain outside the story review.

Final independent review: all three layers completed. Verification-gap reviewer reported no gaps. Each blind/edge finding was verified and recorded individually above before grouping; six direct corrections were applied and verified, with one shared pre-existing import-closure limitation deferred and two uncommon low-impact boundaries rejected under the workflow’s complexity rule.

Final verification after review corrections (2026-10-09): correction commit `200a01334b97bc1f254be0be22575b52960abac5` passed pinned commitlint. Both Debug builds have zero warnings/errors; Module tests pass 475/475 and Evidence tests 107/107 with no failures/skips. Catalog (89), Dapr (36), SDK exceptions (25), artifact (34), 43 evaluated-project controls, 3 SDK-import controls and all retained current/historical controls pass. Audit fixtures pass 115 generator and 103 validator scenarios again. The incremental real-feed audit refreshes the four families bound to the corrected Tooling declaration and preserves the other 143 records exactly; its deterministic validator passes for all 305 packages/147 families. All 305 selections and every existing historical entry are preserved.

Both fresh installed-tool probes pass, including one with required qualification controls; neither is release-eligible or grants Platform acceptance. The second probe initially failed during its Release build without retaining underlying builder output. Serial and exact-command diagnostic builds both passed without source changes, and a fresh second probe then passed; the original failure, diagnostics and successful retry are retained separately. Parent verified all final log/inventory hashes, all seven frozen matrix rows, all 515 unchanged evidence/fixture files, catalog BOM/CRLF and the unchanged G6 approval/tuple/exceptions. The only deferred review group is the pre-existing imported-only SDK declaration scanner gap (B3-1/E3-1). The broad G6 suite's previously documented missing Projects-workspace/attempt-16 paths remain an environmental limitation; focused tests and the normal CI wrapper pass.

The final patched diff is `/tmp/bmad-build-1-2-review3-audit-b0klw2fn.diff`; the pre-patch reviewed bytes and final/full-baseline hashes are retained in the verification manifest. Preserve all unrelated Platform work and leave root tracking/gitlink changes uncommitted under the user's local Builds-only authorization.

Local completion commits: implementation `9566bafbc93118bd717cc610e11fc6584362ad18`, review corrections `200a01334b97bc1f254be0be22575b52960abac5`, and final audit/documentation `560fbaaa8547d8467f19173279f36887361712e4`. The extra correction commit preserves ancestry for the first complete refresh's observed provenance; the subsequent four-family refresh binds the corrected declaration. Every message passed pinned commitlint 21.2.3. Builds is clean; no remote operation, publication or Platform acceptance occurred. Workflow spec status is done and sprint status is review. Root spec/sprint/deferred-work and the Builds gitlink remain uncommitted under the Builds-only authorization; unrelated Platform custody work is preserved.

Final committed result: the deterministic audit validator passes again against `560fbaaa8547d8467f19173279f36887361712e4` (305 packages, 147 families, one source). The completed verification manifest records every successful final command, both installed inventories, the retained initial probe failure/retry, all review dispositions and preservation proofs.

Review loop 4 (2026-10-09): all nine remaining review patches were applied. The independent review found a versioned non-Aspire SDK import bypass; root, element, separate-attribute import and slash-form import fixtures now fail closed. The two linked findings are triaged above. Post-patch Debug Module/Evidence builds have zero warnings/errors; xUnit passes 475/475 and 107/107 with no skips. Catalog fixtures pass 83/83 with `-SkipRebuild`, Dapr fixtures 36/36, exception fixtures 30/30, and the normal Python CI wrapper passes retained 103, SDK-import 3 and evaluated-catalog 43 controls. The deterministic package audit passes for 305 packages, 147 families and one source without refresh because no package declaration changed. Fresh installed-tool qualification with required controls passes for local version `4.29.1-story.1.2.v5`; it grants no release or Platform acceptance. Builds diff and the changed root artifact diff pass whitespace checks. A voluntary full Platform workspace exception scan reports 17 existing cross-module/version inventory drifts, including older Aspire SDK pins and unlisted Works/fixture entries; the standard inventory-only Builds gate and hermetic exception fixtures pass, and this story does not edit other modules.

The review-loop correction is recorded in local Builds commit `578913c0af014cf1bb69971de2a62d5c3348f2a4`. Its exact message passed pinned commitlint 21.2.3, Builds is clean, and the deterministic package audit passed again after that commit. No remote operation or Platform acceptance occurred. Root story/sprint/deferred-work and the Builds gitlink remain uncommitted under the existing Builds-only authorization; concurrent Platform Custody edits are preserved.

Review loop 5 continuation (2026-10-09): all 11 previously open patches were implemented. Independent blind, edge-case and verification-gap review found one further direct test gap in Redis catalog propagation; the new image/tag/digest snapshot assertions passed in all 86 catalog fixtures. Remaining findings were individually triaged above as previously recorded gaps, uncommon alternate declarations, or unrelated Platform work. Post-patch Module and Evidence Debug builds had zero warnings/errors; their xUnit assemblies passed 479/479 and 107/107 with no skips. Dapr fixtures passed 36/36, SDK exception fixtures 30/30, and the normal Python CI wrapper passed retained G6 103, SDK-import 3 and evaluated-catalog 46 controls. The deterministic package audit passed for 305 packages and 147 families. A fresh installed-tool probe with required controls passed for local version `4.29.1-story.1.2.review5`; its inventory SHA-256 is `3d082a65a147775e252430908492726e2b5ff1dd6a8e4298ec06975ff20ab102`, and it remains release-ineligible. No fixtures, package selections, audit records or remote state were changed by this continuation. The 13 Builds changes were committed locally as `1d62f84ccdae1e82dfae0a9255438e6cca33d1ef` after the exact message `fix(tooling): close remaining catalog review gaps` passed pinned commitlint 21.2.3. Builds is clean; root spec, sprint status and gitlink remain uncommitted under the existing Builds-only authorization, and no push occurred.

Review loop 6 implementation (2026-10-09): all seven patches above are implemented in eight Builds files. Both affected Debug builds pass with zero warnings/errors; the Module suite passes 479/479 and the Aspire probe class 15/15. The normal Python CI wrapper passes retained G6 103, SDK-import 3 and evaluated-catalog 46 controls. The G6 evaluated-catalog unittest passes independently (1 test, 46 controls). The deterministic package audit passes for 305 packages and 147 families. The catalog fixture suite passes all 86 scenarios with `-SkipRebuild`, covering every catalog row of the matrix. A fresh installed-tool probe with required controls passes for local version `4.29.1-story.1.2.review6`; its package inventory SHA-256 is `afcde5f612d1930cfae7e56427b82dcfce2bce05f1499db94374efe362007bbd`. The probe remains release-ineligible because source validation was skipped and the checkout is dirty. The actual Folders inventory first reports the existing Aspire.Hosting 13.6.1 versus baseline 13.6.0 drift; hermetic controls verify its Toolkit 13.0.0 selection and the unrelated neutral selection. Windows cleanup was not executed on this Linux host. No catalog, audit, fixture, evidence, package selection or remote state changed in this loop.

Review loop 7 completion (2026-10-09): the three independent layers returned no new patch or intent gap. Every finding is triaged above; two pre-existing issues were added to deferred work, with repeated findings carried from prior decisions. Local Builds correction commit `f9f8da0a17286be36ebb1d8db20cba35f6ada549` contains the eight-file review patch and passed pinned commitlint 21.2.3. The deterministic package audit passed after that commit for 305 packages, 147 families and one source. Builds is clean and ahead of its remote; no push, package publication or Platform acceptance occurred. The root spec, sprint entry, deferred-work ledger and Builds gitlink remain uncommitted under the previously recorded Builds-only commit authorization.

Review loop 8 implementation (2026-10-09): the three open patches above are applied in Builds. The duplicate snapshot test now repeats the selected value, the README names `run` and `test` of executable manifests, and both per-consumer MSBuild calls run from the catalog directory. A hermetic `global.json` regression raises evaluated-catalog controls to 47. The Debug Module build has zero warnings/errors and its xUnit suite passes 479/479. The normal Python CI wrapper passes retained G6 103, SDK-import 3 and evaluated-catalog 47 controls. The deterministic package audit passes for 305 packages and 147 families. The full catalog fixture suite passes 86/86, including the current/historical hosting pairs, malformed selections, Redis fields, framework groups and build-context cases. Both root and Builds diffs pass whitespace checks. The earlier installed-tool qualification and Evidence suite remain applicable because this patch does not change packaged tooling or evidence behavior. No selection, bound fixture, audit record or remote state was changed in this loop.

Review loop 8 completion (2026-10-09): the blind, edge-case and verification-gap layers completed. The verification-gap layer found no new gaps. All blind and edge-case findings were triaged individually above; one asserted second Aspire CLI version authority was false, and the remaining findings match prior deferred or rejected boundaries. No new patch or deferred item resulted. The five-file Builds correction was committed locally as `6c78378db9b98de1e739264f059f48da82e6807a` with message `fix(tooling): close catalog review findings`. Builds is clean; its deterministic package audit passes after the commit for 305 packages, 147 families and one source. The root spec, sprint entry and Builds gitlink remain uncommitted under the existing Builds-only authorization; concurrent Platform Custody edits are preserved. No push, package publication or Platform acceptance occurred.

Review loop 9 (2026-10-09): the four layers completed with no AC or matrix violation. The three low-severity patches above are applied in five Builds files. The README now requires bound-fixture requalification for any of the four v1 pins, four fake Dapr homes read `CompositionToolchainPins`, and both net10.0-loading scripts declare `#Requires -Version 7.6`. The Debug Module build has zero warnings/errors and its xUnit suite passes 479/479. The catalog fixture suite passes 86/86 with `-SkipRebuild`, both scripts parse with a 7.6 requirement, and `git diff --check` passes. No selection, bound fixture, audit record, evidence or remote state changed. The five-file correction was committed locally in Builds as `aa26744e62356e923a573aa84eb687901aea8a89` (`fix(tooling): close catalog review loop-9 findings`); the exact message passed pinned commitlint 21.2.3. The deterministic package audit passes after that commit for 305 packages, 147 families and one source, and Builds is clean. No push, package publication or Platform acceptance occurred. The root spec, sprint entry and Builds gitlink remain uncommitted.

## v6 story contract

As a Platform maintainer,
I want every platform component version to come from the Builds catalog,
So that no hard-coded constant can silently disagree with what a composition runs.

**Repo:** Hexalith.Builds · **Covers:** AR-1, AR-53 (version constants, README)

**Acceptance Criteria:**

**Given** `SupportedPlatformPins.cs` and `CompositionToolchainPins.cs`
**When** this story lands
**Then** the hard-coded EventStore, Dapr runtime, Dapr SDK and FrontComposer versions are gone, and every consumer reads the catalog
**And** a search of the tooling source finds none of those version literals

**Given** the catalog's EventStore.Aspire and CommunityToolkit Aspire Dapr hosting pins
**When** either changes
**Then** the two move together, and a mismatched pair fails validation naming both (EventStore.Aspire 3.109.0 needs toolkit beta.767 or later)

**Given** the Aspire CLI and AppHost SDK versions
**When** the tool starts
**Then** it fails if they differ, naming both versions

**Given** the Builds README
**When** updated
**Then** it no longer says the tools are unpublished, and states that versions up to and including 4.27.4 are not Platform-accepted
