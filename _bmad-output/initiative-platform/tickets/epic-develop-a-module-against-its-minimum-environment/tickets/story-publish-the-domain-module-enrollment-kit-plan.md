---
ticket: 13
status: "done"
type: "feature"
v6_key: "1-13-publish-the-domain-module-enrollment-kit"
v6_source: "_bmad-output/implementation-artifacts/spec-1-13-publish-the-domain-module-enrollment-kit.md"
baseline_revision: "3d51fed1f3d99acf36ef690f150136593298bd95"
v6_record_status: "done"
title: '1.13 Publish the domain-module enrollment kit'
epic: 1
story: 13
created: '2026-10-20'
baseline_commit: '3d51fed1f3d99acf36ef690f150136593298bd95'
builds_baseline_commit: '5d03f1db9c38db34ecac7fe6048937478ffb82cc'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '{project-root}/_bmad-output/initiative-platform/archive-v6/epic-1-context.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** Module owners lack an enrollment kit; the accepted tool validates declarations without an adoption report.

**Approach:** Publish a guide and declaration, hosting-inventory and SM-2 templates. Extend Builds with opt-in `validate --adoption`, release it through the existing gated pipeline, then pin and verify it in Platform.

## Boundaries & Constraints

**Always:** Preserve concurrent changes and ordinary `validate --manifest` behavior. Adoption validation is read-only in the current module Git workspace, emitting human/JSON pass/fail rows with requirement, file and reason. Require direct Platform, Builds, McpCli and distinct EventStore/Tenants/Memories references plus declared server dependencies, excluding self. Check recorded gitlinks; reject initialized nested references without initialization.

Match the tool pin to the direct Platform checkout. Audit tracked module-owned files for known sibling/nested/package-fallback helpers, file-based dependency/mode selection, literal Dapr component names and programmatic subscriptions. Permit legitimate `Exists` guards and tool-mapped project/package pairs. Label scans as bounded static checks; require human review for unsupported constructs. Exclude only exact frozen hosting-project directories, never root build files.

**Never:** Adopt or retire another module here, fabricate SM-2 evidence, claim static checks prove runtime behavior, add another manifest major, upgrade runtime dependencies, or bypass release gates. Completion requires Builds owner review, upstream publication, the actual published tool pin/release-tag gitlink, and Platform verification.

## I/O & Edge-Case Matrix

| Input/state | Expected behavior |
| --- | --- |
| Complete fixture workspace, `validate --manifest module/hexalith.module-manifest.v2.json --adoption` | All static requirements reported PASS; explicitly state SM-2 remains separately unverified |
| Missing/malformed input, wrong pin, missing direct reference, initialized nested checkout, or forbidden source pattern | FAIL row naming file and reason; nonzero exit; report independent requirements too |
| Harmless `Exists`, generated mapping selectors, external sibling present | No false failure or sibling selection |
| Missing hosting inventory or arbitrary exclusion | FAIL; inventory cannot bypass root/dependency checks |
| Existing command without `--adoption` | Existing output and exits preserved |

</frozen-after-approval>

## Code Map

- Builds paths below are relative to `references/Hexalith.Builds/`.
- `src/libraries/Hexalith.Builds.Module.Cli/ModuleCommandApplication.cs`: `CreateValidateCommand` / `ExecuteValidationAsync`; no extension hook exists in accepted 4.34.0.
- `src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformManifestValidator.cs`: reuse schema/Dapr validation.
- `src/libraries/Hexalith.Builds.Tooling/Workspace/`: reuse `ReadDirectReferencesAsync`, `ValidateRecordedGitlinksAsync`, `CheckNestedReferencesAsync`, `GitWorkspaceProcess`; avoid mutating `ResolveAsync`.
- `src/libraries/Hexalith.Builds.Tooling/Diagnostics/`: extend `ToolCommandResult` and `ToolDiagnosticFormatter` with optional adoption rows; omit absent JSON fields.
- `test/Hexalith.Builds.Module.Tests/`: reuse manifest/workspace Git fixtures.
- Platform `README.md`, `.config/dotnet-tools.json`: accepted 4.34.0; Story 1.11 evidence documents release/pin verification.

## Tasks & Acceptance

**Execution:**
- [x] `docs/domain-module-enrollment.md`, `README.md` — guide direct-only initialization, template customization, exact accepted-tool restore, mapping-only source selection, configured Dapr names/declarative subscriptions, required human source audit, and validation/run/debug/down recipes.
- [x] `templates/domain-module-enrollment/hexalith.module-manifest.v2.json` — valid domain example: all five groups, minimum dependencies, readiness, logical Dapr roles/keys, declarative dead-letter subscription. Explain owner customization.
- [x] `templates/domain-module-enrollment/hosting-inventory.json` — per-project path/kind/owner/consumers, frozen state and replacement/retirement plan. Require producer adoption, owner-reviewed source/package/deployed parity and applicable EventStore AD-22 exact-subject removal authority before retirement. Defaults remain pending.
- [x] `templates/domain-module-enrollment/sm-2-checklist.md` — human source audit and pending demonstration: module/revision, Platform/tool identity, environment/run/mapping, command, breakpoint/hit, edit/runtime effect, direct-only/nested check, result, diagnostics, verifier/date. Feed Story 3.11.
- [x] Builds `src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs` and sibling result types — implement the matrix and fixed requirements: references/gitlinks, nested check, declaration, pin, dependency selectors, Dapr/subscriptions, hosting-record completeness. Keep one C# type per file.
- [x] Builds CLI/Diagnostics files above — wire `--adoption`, all requirement rows and failing exit behavior; require manifests inside the active workspace.
- [x] Builds `test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs` and `PlatformManifestCommandTests.cs` — positive workspace and one failure per requirement, malformed/missing files, valid guards, frozen-directory confinement, read-only behavior, human/JSON rows and legacy compatibility.
- [x] `tests/Hexalith.Platform.Composition.Tests/DomainEnrollmentKitTests.cs` — validate starter with real technical declarations, inventory defaults and candidate-tool commands in a disposable workspace.
- [x] `.config/dotnet-tools.json`, `hexalith-platform.json`, Builds gitlink, `README.md`, `_bmad-output/implementation-artifacts/evidence/1-13/README.md` — after review/release, pin actual published version, raise the floor to it, retain upper bound `5.0.0-0`, and record canonical revisions, owner review, release and fresh acceptance evidence.

**Acceptance Criteria:**
- Given the kit, when followed, then all six Story 1.13 enrollment topics have commands and identified human verification.
- Given a workspace, when adoption validation runs, then every static requirement reports pass/fail, file and reason without modifying the workspace.
- Given completed adoption, when Platform verifies it, then the checklist records active-checkout breakpoint/edit and direct-only evidence suitable for Story 3.11.
- Given hosting projects, when inventoried, then each is frozen with an explicit gated retirement plan; inventory completeness grants no retirement authority.

### Review Findings

Code review 2026-10-20 of released `v4.35.0` (Builds `5d03f1d..fff4a21`, story paths) plus Platform story paths `3d51fed..HEAD`. Layers: Blind Hunter, Edge Case Hunter, Verification Gap, Acceptance Auditor; none failed. Headline: released `validate --adoption` run read-only on the real `references/Hexalith.Parties` checkout fails `workspace` ("Cannot enumerate tracked module-owned files"), so the kit cannot pass on any target module today.

- [x] [Review][Patch] Scan JSON/YAML only as .NET configuration files (decision 1a, 2026-10-20) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:49] — Oversized evidence JSON (Parties/Tenants 10, Projects 17) and Folders' 1.1 MB OpenAPI YAML fail both audits with no passing route. Route JSON/YAML only to the Dapr configuration-default check and only for `appsettings*.json|yaml|yml`; drop them from `dependency-selectors`; apply the 1 MiB bound after filtering. Regressions: oversized evidence JSON passes; literal default in `appsettings.Development.json` fails. Unusual config files fall to the required human review. [blind-hunter+verification-gap+edge-case-hunter; high]
- [x] [Review][Patch] Permit only the exact `HexalithBuildsRoot` bootstrap default (decision 2a, 2026-10-20) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:121] — The tool injects its mapping via `CustomBeforeDirectoryBuildProps`, so a `Condition="'$(HexalithBuildsRoot)' == ''"` default to `$(MSBuildThisFileDirectory)references/Hexalith.Builds` (either separator, whitespace-insensitive) is inert under the tool and only bootstraps non-tool builds. Skip exactly that element; other roots, `*FromSource`, mode properties, `Exists` conditions and siblings still fail. Add pass/fail regressions and one guide §4 sentence. Unblocks Parties `Directory.Build.props`/`Directory.Packages.props`. [acceptance-auditor; medium]
- [x] [Review][Patch] Reject pending owner and consumers in hosting records (decision 3a′, 2026-10-20) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformHostingInventory.cs:39] — Fail `owner` and `consumers` values starting with "pending" (case-insensitive); accept `["none"]` as explicit no-consumers and document it in the guide/template; plans and gates may stay pending. Customize owner/consumers in the Platform kit-test fixture; add one failing regression. Template stays pending, so an unedited copy fails until the owner fills it in. [blind-hunter+acceptance-auditor; medium]
- [x] [Review][Patch] Tracked-file enumeration is capped at 65,536 characters, so real modules fail `workspace` and both source audits never run [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:48] — `ls-files -z` is 236 kB (Timesheets) to 4.2 MB (EventStore); reproduced on Parties with released 4.35.0, Git state unchanged. Read with an explicit large bound and add a regression with more than 65,536 characters of tracked paths. [edge-case-hunter+verification-gap+acceptance-auditor; high]
- [x] [Review][Patch] Intra-repository `ProjectReference`s are reported as sibling fallback [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:115] — `..\Hexalith.Parties.Contracts\…csproj` matches the textual `(?:\.\.[/\\])+Hexalith\.` test; Parties, Tenants, Folders and Projects all use this layout. Resolve the include against the build file's directory and fail only when it leaves the module root or enters a nested `references/*/references`. [acceptance-auditor; high]
- [x] [Review][Patch] C#/script `dependency-selectors` patterns flag ordinary code [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:64] — Raw, unmasked content: any `File.Exists`/`Directory.Exists` line containing `root` (any case) fails, e.g. Tenants `File.Exists(Path.Combine(repoRoot, "Hexalith.Tenants.sln"))`; helper names `FindRepositoryRoot`, `GetSourcePath`, `packageRoot` fail; comments are not masked. Require the probe to target `references/Hexalith.*`, `../Hexalith.*` or tool mode properties, mask comments, and add regressions for these real forms. [blind-hunter+edge-case-hunter+acceptance-auditor; high]
- [x] [Review][Patch] Commented JSON fails the Dapr audit as malformed [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:214] — default `JsonDocument.Parse` rejects comments/trailing commas; Tenants' tracked `.vscode/launch.json` fails `dapr-subscriptions`. Use `CommentHandling = Skip`, `AllowTrailingCommas = true`; add a JSONC regression. Templated (Helm) YAML parse failure is unverified for current modules. [blind-hunter+verification-gap+edge-case-hunter; medium]
- [x] [Review][Patch] Platform kit test never exercises the pinned released tool [tests/Hexalith.Platform.Composition.Tests/DomainEnrollmentKitTests.cs:87] — It copies one pin file everywhere (pin compared with itself), runs a hand-built `bin/Release` DLL (absent on a clean checkout, stale DLL silently passes) via an undocumented `HEXALITH_ENROLLMENT_CANDIDATE`; a pin of 4.34.0 or a floor mismatch would still pass. Add a fact asserting the exact pin is inside `toolVersionRange`, equals its floor and disables roll-forward; run or document the released tool for the CLI case and rename "Candidate". [verification-gap+blind-hunter+edge-case-hunter; medium]
- [x] [Review][Patch] Guide copy commands overwrite existing module files [docs/domain-module-enrollment.md:72] — `cp …/.config/dotnet-tools.json .config/dotnet-tools.json` deletes other pinned tools (Parties pins `aspirate` 9.1.0); step 2 `cp` (line 46) overwrites an existing `module/hexalith.module-manifest.v2.json`. Instruct merging only the `hexalith.builds.module.cli` entry and copying templates only when absent. [blind-hunter; medium]
- [x] [Review][Patch] Frozen-inventory exemption rules are untested [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs:147] — No case covers non-`frozen` state, a host directly in `src/`, or another `.csproj` under the frozen directory; deleting any rule widens the `dapr-subscriptions` exemption silently. Add cases asserting failing `hosting-inventory` and `dapr-subscriptions` rows. [verification-gap; medium]
- [x] [Review][Patch] Declared-but-uninitialized required reference is untested [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs:69] — The `IsInitialized` guard in `gitlinks` is the only protection; add an `uninitialized-reference` mutation (deinit Tenants, expect `gitlinks`). [verification-gap; medium]
- [x] [Review][Patch] No acceptance run against a real module workspace [_bmad-output/implementation-artifacts/evidence/1-13/README.md] — Every candidate/packaged/released run and kit test uses tiny disposable fixtures, which is why the four defects above escaped. After fixes, record a read-only run on a real module checkout (e.g. a Parties clone) in evidence. [blind-hunter; medium]
- [x] [Review][Patch] README Parties section contradicts the raised floor and is stale [README.md:67] — It says Parties uses tool 4.34.0 right after declaring 4.34.0 not Platform-accepted, without saying this is valid only against Parties' Platform gitlink `17179e5` (range `[4.34.0, 5.0.0-0)`), and still says owner review/upstream integration are required although Story 1.12 is complete. [blind-hunter+edge-case-hunter+acceptance-auditor; low]
- [x] [Review][Patch] Adoption rows expose absolute paths and drop remediation hints [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:174] — `WorkspaceMappingException` diagnostics put `Path.Combine(root, reference)` in `Field`, used as the row `File`; the nested-check `Hint` (exact `git -C … submodule deinit` command) is discarded. Make the file workspace-relative and append the hint. [blind-hunter+edge-case-hunter+acceptance-auditor; low]
- [x] [Review][Patch] Hosting project in a top-level directory can never pass [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformHostingInventory.cs:53] — `directory.Contains('/')` rejects `Hexalith.X.AppHost/Hexalith.X.AppHost.csproj`, while omission fails completeness. Drop that clause; keep the `src`/`test`/`tests` refusal. [blind-hunter+edge-case-hunter+acceptance-auditor; low]
- [x] [Review][Patch] Dapr subscription/literal-name patterns miss common forms [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:75] — Missed: `[HttpPost("orders"), Topic(...)]` attribute lists, controller `[HttpGet("dapr/subscribe")]`, and `TrySaveStateAsync`/`QueryStateAsync`/`PublishBulkEventAsync`/`InvokeBindingAsync` with literal names. Extend the expressions with regressions. [blind-hunter; low]
- [x] [Review][Patch] Guide step 1 conflicts with the `gitlinks` check and omits the naming rule [docs/domain-module-enrollment.md:18] — "Initialize only these root paths" lists six fixed paths, but every additional declared dependency's reference must also be initialized; the `Hexalith.<id>` (case-insensitive) folder rule is not stated. [blind-hunter; low]
- [x] [Review][Patch] Guide has no command for adding direct references (AC1 topic 1) [docs/domain-module-enrollment.md:11] — Only initialization is shown; add the `git submodule add <url> references/Hexalith.<Id>` recipe. [acceptance-auditor; low]
- [x] [Review][Patch] Kit test parses stdout+stderr as JSON [tests/Hexalith.Platform.Composition.Tests/DomainEnrollmentKitTests.cs:134] — any stderr line breaks the JSON case; return and parse stdout separately. [blind-hunter+edge-case-hunter; low]
- [x] [Review][Patch] Running outside Git leaves a relative root and raw `basePath` exceptions in rows [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:37] — `root` stays `"."`, so `Path.GetFullPath(path, ".")` throws `ArgumentException` in declaration/tool-pin/inventory rows. Initialize `root` with `Path.GetFullPath`. [edge-case-hunter; low]
- [x] [Review][Patch] Command test ignores `TimedOut` under its 30-second bound [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformManifestCommandTests.cs:801] — a slow start surfaces as a misleading exit-code mismatch; assert `TimedOut` is false first. [edge-case-hunter; low]
- [x] [Review][Patch] README lost the Platform-root restore and `--version` check [README.md:30] — the old Module tool recipe now appears only as a Parties-checkout debug command; re-add `dotnet tool restore` / `dotnet tool run hexalith-module --version` under Module tool. [edge-case-hunter; low]
- [x] [Review][Patch] JSON report fields and `adoptionScope` are never asserted [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformManifestCommandTests.cs:795] — tests check only row count 9 and text already present in diagnostics; assert row `requirement/passed/file/reason`, `adoptionScope == Scope` and the human trailer. [verification-gap; low]

Rejected:
- `low` tool-pin does not compare the executing binary or `toolVersionRange` — spec requires matching the direct Platform checkout, which is implemented; the guide mandates `dotnet tool run`; adding a binary-version guard is new logic.
- `low` kit test does not re-check Git after its failing run — failing-path read-only behaviour is covered by Builds `InitializedNestedReferenceFailsReadOnlyAsync`.
- `low` report contract undocumented, exit code shared with usage errors, failures printed twice, literal names under `dapr-subscriptions` — exit 1 matches the existing `validate` manifest-failure convention; the rest is cosmetic and changes public output.
- `low` full `v4.34.0..v4.35.0` delta and legacy v1 pin constants unreviewed — runtime catalog and run/debug topology are unchanged; no Parties/Tenants/Folders/Projects ships a v1 manifest; process-only.
- `low` skipped CI context-dependent tests lack an in-place compensating run — process-only; the local stable suite ran with the same three context skips.
- `low` YAML alias fan-out is unbounded — input is the owner's own tracked files; the fix adds guards for a self-inflicted case.
- `false` evidence README contradicts its completed status — the cited `fbd5abd`/BLOCKED lines sit in sections titled "(historical)", and `MinVerVersionOverride=4.34.0` is documented as local-only (README line 34).
- `false` Diagnostics namespace depends on Manifest — same assembly; no caller or rule named that breaks.
- `low` module-owned Dapr `kind: Component`/`Subscription` YAML not recognized — current module component YAML sits in frozen AppHost directories; needs a new detection branch.
- `low` hosting kind detected by file name only (`AppHost.csproj`, `IsAspireHost`) — all target modules use `*.AppHost/.Aspire/.ServiceDefaults.csproj`; SDK detection is new logic.
- `low` C# masker mis-tracks `@$"…\"`, `@""""` and apostrophes in `#region` — rare constructs, false negatives backstopped by mandatory human review; the fix adds branches.
- `low` `gitlinks` stops at the first bad reference — each reference is not an independent requirement; the fix adds collection logic.
- `false` hyphenated dependency ids never match a reference — matching equals the run tool's `CompositionDeclarationClosure.Repository` mapping (`"Hexalith." + id`, compared case-insensitively).
- `low` `references/Hexalith.Platform` without `.git` lets `tool-pin` pass — `gitlinks` still fails for an uninitialized Platform, so the report fails; the fix adds a guard.
- `low` sibling paths in custom-named properties escape the build audit — target modules use `Hexalith*Root` names, which are caught; a fix needs the path-resolution redesign above.
- `low` NuGet.config/.slnx/.fsproj/.cmd not scanned — no target module has a relative NuGet feed; the guide declares the bounded scope with human review.
- `low` kit test `WaitForExitAsync` is unbounded — the xUnit cancellation token applies; adding a bounded kill path is new logic for an unlikely hang.
- `low` evidence records the owner-account branch-rule bypass — owner-authorized, and CI, qualification and production gates all ran; process-only.

Code review 2026-10-21 (pass 3) of released `v4.35.1`: Builds `5d03f1d..f859922` story paths plus Platform story paths `3d51fed..HEAD`. Layers: Blind Hunter, Edge Case Hunter, Verification Gap, Acceptance Auditor; none failed. Triage re-ran the published `4.35.1` binary read-only on real Folders `34f25c47` and Projects `8f4de04` checkouts; Git status was unchanged.

- [x] [Review][Patch] Treat an immediately asserted existence probe as verification (decision D1a, 2026-10-21) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:162] — Parties `tests/Hexalith.Parties.Tests/FitnessTests/PlatformApiPrerequisitesTests.cs:899,936` `Directory.Exists(Path.Combine(partiesRoot, "references/Hexalith.McpCli")).ShouldBeFalse()` fails `dependency-selectors`, violating the I/O row "Harmless `Exists` → no false failure". In `HasDependencyProbe`, skip a probe whose result is immediately asserted (`).ShouldBeTrue/False(` or wrapped in `Assert.True/False(`); keep every other probe strict. Add a pass regression from this real form and a fail regression for the same probe used in a condition. [acceptance-auditor; medium]
- [x] [Review][Patch] Document that `Hexalith*Root`/`*FromSource` names are tool-reserved (decision D2a, 2026-10-21) [docs/domain-module-enrollment.md:119] — Projects `src/Hexalith.Projects.Client/Hexalith.Projects.Client.csproj:43` `HexalithProjectsRepositoryRoot` (its own repository root) fails "assign a tool-owned dependency root" under the `generated` rule (`PlatformAdoptionSourceAudit.cs:125-128`). Keep the rule; state in guide §4 that every `Hexalith*Root` and `Hexalith*FromSource` property name is reserved for the tool, so owners rename module-local properties (e.g. to `…RepositoryDirectory`). The Projects rename belongs to its owner-led enrollment. [triage verification; medium]
- [x] [Review][Patch] Custom-named build properties hide sibling/ancestor fallbacks [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:129] — `InspectBuild` checks only tool-owned names, mode properties, `ProjectReference`/`Import` includes and packages. Released `4.35.1` passes Folders/Projects `Directory.Packages.props` (`Hexalith2/3BuildPackageProps` = `$(MSBuildThisFileDirectory)../Hexalith.Builds/…` with an `Exists` import) and Projects `Module.Directory.Build.props` (`../references/Hexalith.Builds`, `GetPathOfFileAbove(…, '$(MSBuildThisFileDirectory)../')`). Tenants' `HexalithFrontComposerSourceAvailable` `Exists('$(HexalithFrontComposerRoot)…')` is likewise unflagged. The earlier "target modules use `Hexalith*Root` names" rejection premise is disproven. Fix: apply `IsCrossModulePath` to leaf property values; flag `Exists(` conditions targeting mapped roots, `references/Hexalith.*` or `../Hexalith.*`; flag `GetPathOfFileAbove`/`GetDirectoryNameOfFileAbove` whose start directory resolves outside the module root. Parties (only the exempt bootstrap default) stays passing. Add regressions from these real forms. [edge-case-hunter+blind-hunter+triage verification; medium]
- [x] [Review][Patch] Script audits mask the rest of a line or file after `//` or `/*` [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:240] — `MaskNonExecutable` applies C comment rules to `.sh/.ps1/.py`. A glob such as `cp src/* out/` hides the rest of the file, and a URL such as `https://…` hides the rest of the line. Reproduced with released `4.35.1`: a `test -d ../Hexalith.Other` probe fails alone and passes after either. Apply the `//` and `/* */` branches only when `hashComments` is false, and add glob/URL regressions. [verification-gap+edge-case-hunter; medium]
- [x] [Review][Patch] Guide misstates the audit scope [docs/domain-module-enrollment.md:138] — "evidence and OpenAPI documents do not enter either audit" is false. Real Parties fails `dapr-subscriptions` on tracked `_bmad-output/**/Program.cs` and `appsettings.json` snapshots (43 `.cs` files under `_bmad-output/` are scanned). About 20 test files fail on literal component names, yet the guide never says tests are in scope or lists the scanned extensions. State that every tracked supported file (`.cs`, `.csproj`, `.props`, `.targets`, `.ps1`, `.sh`, `.py`, `appsettings*.json|yaml|yml`), including tests and tracked evidence copies, is audited; that only exact frozen hosting directories are excluded from the Dapr audit; and that other JSON/YAML (evidence, OpenAPI) is not read. [blind-hunter+acceptance-auditor; medium]
- [x] [Review][Patch] Kit test discards the tool's source commit, so pin ↔ Builds gitlink ↔ release tag is unchecked [tests/Hexalith.Platform.Composition.Tests/DomainEnrollmentKitTests.cs:110] — `--version` prints `4.35.1+f8599224…`, but the test keeps only `Split('+')[0]`. Assert the metadata equals `git -C <root> rev-parse HEAD:references/Hexalith.Builds`. This also covers the open Story 1.11 deferral P5-VG3. [verification-gap+blind-hunter; medium]
- [x] [Review][Patch] Hosting-record completeness rules have no failing cases [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs:602] — No case covers removed `retirementPlan`, `gates: {}`, a missing or blank gate, a kind mismatch, `consumers: []`, or a duplicate record. Deleting those rules would silently grant the `dapr-subscriptions` exemption. Add the mutations to `InvalidHostingRecordsGrantNoExemptionAsync`, asserting failing `hosting-inventory` and `dapr-subscriptions` rows. [verification-gap; medium]
- [x] [Review][Patch] README/evidence present Parties as accepted without saying it fails the kit [README.md:89] — The released validator fails Parties' live `src/Hexalith.Parties/Program.cs:75` (`MapSubscribeHandler`), literal component names in `src/` and `appsettings*.json`, plus a missing inventory and the old pin. `evidence/1-13/README.md:63` calls this exit "correct" while it includes the false failure above. State that the Story 1.12 qualification predates the kit and Parties is not enrolled under `validate --adoption`; classify expected legacy rows apart from the false failure. [blind-hunter+acceptance-auditor; low]
- [x] [Review][Patch] `tool-pin` failure names neither the missing manifest nor its file [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:222] — On real Parties (Platform uninitialized) the row reads `file=.config/dotnet-tools.json: A readable tool manifest inside the module and direct Platform checkout is required.`, but the module's own file exists. Name the missing workspace-relative manifest, e.g. `references/Hexalith.Platform/.config/dotnet-tools.json`. [blind-hunter+acceptance-auditor; low]
- [x] [Review][Patch] `declaration` row reports a bare file name [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:52] — `Path.GetFileName` yields `hexalith.module-manifest.v2.json`, contradicting `PlatformAdoptionRow`'s workspace-relative contract. Use the path relative to the resolved root. [acceptance-auditor; low]
- [x] [Review][Patch] `dapr-subscriptions` can fail on file types it never inspects [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:35] — `.csproj/.props/.targets/.ps1/.sh/.py` count as supported for both requirements. A missing, oversized or escaping file of these types therefore adds `dapr-subscriptions` FAIL rows. Limit the Dapr pass to `.cs` and `appsettings*` configuration. [acceptance-auditor+edge-case-hunter; low]
- [x] [Review][Patch] A self-reference failure suppresses the `gitlinks` initialization check [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionValidator.cs:99] — The self-reference `Require` throws before `requiredReferences` is assigned (line 101), so `gitlinks` passes uninitialized required references. Assign before the refusal. [edge-case-hunter; low]
- [x] [Review][Patch] Common existence-probe spellings escape `dependency-selectors` [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:164] — Missed: `Path.Exists(…)`, PowerShell `[System.IO.Directory]::Exists(…)`/`[IO.File]::Exists(…)`, Python `os.path.isfile`/`lexists`. Extend the existing alternation and add regressions. [blind-hunter+edge-case-hunter; low]
- [x] [Review][Patch] Dapr API and subscribe-route forms are missed [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:88] — Add `GetStateAndETagAsync`, `SaveBulkStateAsync`, `TryDeleteStateAsync`, `DeleteBulkStateAsync` and `PublishByteEventAsync` to the literal-name expression. Add `Map("/dapr/subscribe")` and `[Route("dapr/subscribe")]` to the subscription expression (line 83). [blind-hunter; low]
- [x] [Review][Patch] A frozen directory need not be the project's own directory [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformHostingInventory.cs:53] — The case-sensitive `src`/`test`/`tests` deny-list lets `eng/X.AppHost.csproj` freeze `eng/`, and `Src/` passes. Require the directory's last segment to equal the project file stem (OrdinalIgnoreCase). The template and every real module already comply. [blind-hunter+edge-case-hunter; low]
- [x] [Review][Patch] YAML `Null`/`NULL` component defaults count as literal names [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:347] — Compare `null` case-insensitively. [edge-case-hunter; low]
- [x] [Review][Patch] Self-dependency refusal is never exercised [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs:77] — Deleting `PlatformAdoptionValidator.cs:75` lets a self-dependent declaration pass all nine rows (released `validate --manifest` accepts it). Add a `self-dependency` case expecting a failing `declaration` row. [verification-gap; low]
- [x] [Review][Patch] Guide gives no accepted component-name injection form [docs/domain-module-enrollment.md:129] — `Physical()` accepts only empty, `null`/`~`, `${VAR}`, `$(VAR)` or `{{ key }}`. Real Parties fails three `appsettings*.json` defaults with no stated alternative. Add one example: leave the declared key (e.g. `Sample:Dapr:EventsComponent`) empty or a placeholder, and read it from `IConfiguration`. [blind-hunter+acceptance-auditor; low]
- [x] [Review][Defer] Parties production code still maps programmatic subscription discovery and literal component names [references/Hexalith.Parties/src/Hexalith.Parties/Program.cs:75] — deferred: pre-existing Story 1.12/Parties-owned code, not caused by this change. This story must not adopt another module. Feed it into the Story 1.12 review and Parties' kit enrollment.

Rejected (pass 3):
- `false` unstaged/untracked files are never scanned — the spec mandates auditing tracked files, and the guide states the tracked scope (lines 113-115).
- `low` `tool-pin` ignores the executing binary and `toolVersionRange` — previously rejected; the spec requires matching the direct Platform checkout.
- `low` `gitlinks` stops at the first uninitialized reference — previously rejected; not an independent requirement.
- `low` `$(MSBuildProjectDirectory)`/`$(SolutionDir)`/cross-drive includes escape `IsCrossModulePath` — no target module uses them in includes; the fix adds substitution branches.
- `low` linked `Compile`/`Content`/`None` items from siblings — Parties' only such items are intra-module; widening detection risks false failures.
- `low` semicolon-list `Include` resolves one level high — unlikely; the fix adds a split loop.
- `low` masker escape rules for PS/bash single quotes, Python `'''`, PS here-strings, C# `@$"…"`, bash `${#…}` — rare; previously rejected for C#; the fix needs per-language masking.
- `low` `, Topic(` matches non-attribute calls — a method named `Topic` is unlikely; the fix needs attribute-context tracking.
- `low` YAML alias expansion and recursion are unbounded — previously rejected twice; owner-authored configuration.
- `low` stray `.config/dotnet-tools.json` in an uninitialized Platform folder — previously rejected; `gitlinks` still fails.
- `false` dotted repository names never match — mirrors `CompositionDeclarationClosure.Repository`; previously rejected.
- `low` sparse-checkout/skip-worktree absent files — unlikely; the fix adds a branch.
- `low` unprefixed `AppHost.csproj` / SDK-marked hosts — previously rejected; every target module uses prefixed names.
- `low` `consumers: ["none", "x"]` passes — unlikely; adds a guard for an undemonstrated state.
- `low` real-module acceptance records only an exit code and a temp DLL path — process-only; stdout/stderr files are retained beside it.
- `false` no link between approved candidate and released source — `4841778` is an ancestor of `f859922`, and only evidence/`_bmad-output`/`.gitattributes` changed (Implementation Notes record this).
- `low` adoption output contract undocumented, shared `HXA001`, failures printed twice — previously rejected.
- `low` kit test inherits global Git config, has no timeout, uses Windows read-only delete, misses `[X]`, gives an NRE for a missing root, and passes `src` with an empty inventory — `commit.gpgsign`/`core.hooksPath` are unset here, the timeout was previously rejected, Windows is undemonstrated, and the rest are cosmetic or fail loudly.
- `low` `4.35.1` repeated in prose — the fix adds new verification for doc text.
- `false` README hunk carries Story 1.12/2.1 paragraphs — an artifact of reviewing a shared file across the range, not a defect of this change.
- `false` §4 topics lack commands (AC1) — §3's `validate --adoption` commands verify the source-mapping and Dapr topics, and the checklist carries human verification; the missing injection example is kept as a patch above.
- `low` release push again used the owner-account branch-rule bypass — owner-authorized and previously rejected; CI, qualification and production gates ran.

Code review 2026-10-21 (pass 4) of the full story product diff: Platform `3d51fed..70cae9d` story paths plus `../../../../implementation-artifacts/evidence/1-13/README.md`, and Builds `5d03f1d..1ae50de` story paths (byte-identical to the reviewed candidate `af4bf9f`). Layers: Blind Hunter, Edge Case Hunter, Verification Gap, Acceptance Auditor; none failed. Triage confirmed with `git ls-remote` that no remote ref holds `1ae50de`, while Platform `origin/main` records it as the Builds gitlink. It also confirmed the sibling-path and nested-generic forms in real Tenants, Folders, EventStore and Parties sources.

- [x] [Review][Patch] Restore Platform's Builds gitlink and checkout to the pinned `v4.35.1` release tag (decision P4-D1A, 2026-10-21) [references/Hexalith.Builds] — Keep `af4bf9f`/`1ae50de` on a Builds scratch branch. Concurrent `/pushall` `0523573` moved `references/Hexalith.Builds` to `1ae50de`. No remote branch or tag holds it (Builds `main`=`2744d54`, `v4.35.1`=`f8599224`), so a fresh `git submodule update --init` cannot reliably fetch it. The pin stays `4.35.1`, which is built from `f8599224`. Consequences: `DomainEnrollmentKitTests.cs:113` (gitlink == tool source metadata) fails deterministically at HEAD in both formats. Its in-process `staticReport` (line 103) compiles the unpublished validator, while the CLI half runs the published one. `README.md:45-50` ("catalog commit is `f8599224…`"; "the Builds gitlink moves to that version's release-tag commit") is false at HEAD. Platform's catalog identity also picks up the unreleased `HexalithPartiesVersion` 1.5.0 → 1.5.1 bump from `Props/Directory.Packages.props`. This violates the frozen completion constraint ("actual published tool pin/release-tag gitlink"). Options: (A) restore the gitlink to `v4.35.1`/`f8599224`, keeping `af4bf9f`/`1ae50de` on a Builds scratch branch per the retained rollback; (B) obtain new owner approval, release the pass-3 candidate and pin it. [blind-hunter+edge-case-hunter+verification-gap+acceptance-auditor; high]
- [x] [Review][Patch] Make the enrollment guide describe the accepted `4.35.1` tool and list the pass-3 checks as pending the next release (decision P4-D1A, 2026-10-21) [docs/domain-module-enrollment.md:78] — `665c5e3` added three statements to `docs/domain-module-enrollment.md` that only hold in the unpublished `af4bf9f`. Line 78: a frozen directory's final segment must match its project stem. Line 157: the Dapr audit reads only `.cs`/`appsettings*`. Line 160: immediately asserted existence probes are accepted. Published `f8599224` has no `ShouldBe`/`Assert` exemption, denies only `src`/`test`/`tests`, and audits `.csproj`/`.props`/`.ps1`/… for Dapr too. Owners who follow the guide with the pinned tool therefore still get the Parties asserted-probe false failure. The fix depends on the gitlink decision: under (A), describe 4.35.1 behaviour and list these checks as pending the next release; under (B), the text becomes correct once the new pin lands. [blind-hunter+edge-case-hunter+verification-gap+acceptance-auditor; medium]
- [x] [Review][Patch] Flag segment-built sibling paths in `dependency-selectors` (decision P4-D2a, 2026-10-21) [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:212] — `HasDependencyProbe` (`PlatformAdoptionSourceAudit.cs:212`) matches only joined `../Hexalith.*`/`references/Hexalith.*` text inside a probe's own argument. The sibling fallbacks below all report PASS:
  - Tenants `PackageGovernanceTests.cs:2121-2122`: `.Where(File.Exists)` over `Path.Combine(repoRoot, "..", "Hexalith.Builds", …)`.
  - Folders `ClientGenerationTests.cs:1600`: `if (!File.Exists(source))`, then `Path.Combine(RepositoryRoot, "..", "Hexalith.Builds")`.
  - EventStore `RuntimeIdentityValidator.cs:730-731`.

  These are known sibling/package-fallback helpers that the spec says to audit. Options:
  - (a) Flag any executable `Path.Combine`/`os.path.join`/`Join-Path` whose `".."` (or `"..", "references"`) segment is directly followed by a `"Hexalith.*"` segment. Tenants and Folders owners then remove those fallbacks during enrollment.
  - (b) Normalize segments only inside existing probe arguments. This catches neither real case.
  - (c) State in guide §4 that split-segment path construction is outside the bounded check and left to human review.

  [edge-case-hunter; medium]
- [x] [Review][Patch] No offline pin ↔ gitlink identity assertion; the only check needs a restored tool and runs by hand [tests/Hexalith.Platform.Composition.Tests/DomainEnrollmentKitTests.cs:46] — `/pushall` moved the gitlink with no failure. In `AcceptedToolPinEqualsSupportedRangeFloor`, assert that `git rev-parse HEAD:references/Hexalith.Builds` equals `git -C references/Hexalith.Builds rev-parse v<pin>^{commit}`. [verification-gap; medium]
- [x] [Review][Patch] Nested generic Dapr calls escape the literal component-name audit [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:19] — `(?:<[^>\r\n]+>)?` cannot span `GetStateAsync<List<Order>>("statestore", key)`. Parties production `KeyOperationAuditService.cs:59` and its tests use this form. Allow one nested level, e.g. `(?:<(?:[^<>\r\n]|<[^<>\r\n]*>)+>)?`, and add a failing literal regression plus a passing configured-name control. [edge-case-hunter; medium]
- [x] [Review][Patch] The `Exists`-guarded dependency-item rule is never the only rule a test trips [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:145] — Every failing fixture also trips a generated/mapped/cross-module rule, so deleting `(dependency && Match(condition, "Exists("))` leaves the suite green. A marker-file selector such as `<PackageReference Include="Hexalith.EventStore.Contracts" Condition="!Exists('use-source.marker')" />` would then pass. Add that row and the mapped `ProjectReference … Condition="Exists('use-source.marker')"` row as failures in `BuildReferencesDistinguishLocalAndMappedDependenciesAsync`. [verification-gap; medium]
- [x] [Review][Patch] The asserted-probe exemption has no negative tests for non-adjacent assertions [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:221] — The only negative row is rejected by `&&`, so dropping either the `^` or `$` anchor would silently exempt real probes. Add failing rows to `DependencyProbesRequireDependencyTargetsAsync`:
  - `Assert.True(ready);` followed by `if (Directory.Exists("../Hexalith.EventStore")) return Select();`
  - `var found = Directory.Exists("../Hexalith.EventStore");` followed by `found.ShouldBeTrue();`

  [verification-gap; medium]
- [x] [Review][Patch] Evidence README presents stale identities and step completion as current [_bmad-output/implementation-artifacts/evidence/1-13/README.md:227] — "Canonical identities" (not marked historical) still names pin `4.35.0`, range `[4.35.0, 5.0.0-0)` and gitlink `fff4a21`, and links the v4.35.0 identity file. "Release acceptance procedure (steps 1–5 completed)" (line 280) contradicts the file's own status: step 4's gitlink no longer holds. Mark the section historical or update it to 4.35.1/`f8599224` with `post-release-patch/release/accepted-identities.json`, and record the gitlink state and the chosen next action. [blind-hunter+acceptance-auditor; low]
- [x] [Review][Patch] Parent-directory lookups in `Import Project` are not checked [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:146] — Pass-3 patch "flag `GetPathOfFileAbove`/`GetDirectoryNameOfFileAbove` whose start directory resolves outside the module root" applies only to `PropertyGroup` leaf values. A root-level `<Import Project="$([MSBuild]::GetPathOfFileAbove('Directory.Build.props', '$(MSBuildThisFileDirectory)../'))" />` passes: `IsCrossModulePath` returns false on `$(`, which imports the enclosing workspace's props. Also run `HasExternalAncestorLookup` on `pathReference` includes. The `../../../../implementation-artifacts/tests/` forms in Tenants/EventStore/Memories/Agents resolve inside the module and must keep passing. [edge-case-hunter+acceptance-auditor; low]
- [x] [Review][Patch] Documented `$(…)` and `{{ … }}` component placeholders are untested [references/Hexalith.Builds/test/Hexalith.Builds.Module.Tests/PlatformAdoptionValidationTests.cs:431] — The guide advertises `$(Sample:Dapr:EventsComponent)` and `{{ Sample.Dapr.EventsComponent }}`, but only `${…}`, empty and null are exercised. Add passing JSON/YAML rows for both. [blind-hunter; low]
- [x] [Review][Patch] Equivalent script existence probes are missed [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:234] — `test -L/-r/-s/-x ../Hexalith.X` and PowerShell `[IO.Path]::Exists('../Hexalith.X')` pass. Broaden `-[def]` to the file-test operators and add `Path` to the `::Exists` type alternation (line 212), with regressions. [edge-case-hunter; low]

Rejected (pass 4):
- `low` kit test `RunAsync` has no timeout (blind-hunter, edge-case-hunter) — previously rejected twice; the xUnit token applies and a kill path is new logic.
- `low` `tool-pin` ignores the executing binary/range — previously rejected three times; the spec requires matching the direct Platform checkout.
- `low` the guide does not say which revision the module's own Builds reference must use — unverified that any tool path requires it (it would need a check that `run`/`debug` compares that checkout with the catalog); if true, it is a doc-only low gap, so it is rejected.
- `low` hash-comment masking of `$#`/`${#…}`, PowerShell `<# #>`, Python `'''`, heredocs and here-strings — previously rejected; per-language lexing.
- `low` quadratic slicing/rescans in `HasDependencyProbe`/`HasGenericComponentBinding` (blind-hunter, edge-case-hunter) — needs a file with hundreds of probes; each call stays bounded and the fix is a restructure.
- `low` `gitlinks` and inventory report only the first failure (blind-hunter, edge-case-hunter) — previously rejected; not independent requirements.
- `low` C# masker `#region` apostrophe and `@$` verbatim — previously rejected.
- `low` YAML alias fan-out/recursion and merge keys — previously rejected three times; owner-authored configuration.
- `low` `$(MSBuildProjectDirectory)`/`$(SolutionDir)` prefixes, Windows cross-drive includes and semicolon `Include` lists — previously rejected.
- `low` `CreateProperty`/`Exec -p:` reserved-property overrides in targets — no module uses them; new branches.
- `low` unsupported script/project extensions get no owner-review row — previously rejected; the guide declares the bounded scope.
- `low` Windows symlink `FileInfo.Length` — undemonstrated on target platforms; needs a resolved-target guard.
- `low` `.fsproj`/`.vbproj` hosting projects — previously rejected; every target module uses C#.
- `low` untracked pin in an uninitialized Platform folder — previously rejected; `gitlinks` still fails.
- `false` null or empty `manifestPaths` on the public `ValidateAsync` — a null element throws `ArgumentNullException` loudly (correct for an invalid argument); an empty list yields a FAIL `declaration` row with its reason.
- `low` Windows read-only cleanup in the kit test — previously rejected.
- `low` `hosting-inventory` passes `"projects": []` when `workspace` already failed — the report still fails on `workspace`; the fix adds a guard for a rare state.
- `false` README's "The floor includes corrected Story 1.13 adoption checks for real workspaces" overclaims — 4.35.1 does include the pass-2 real-workspace corrections (large `ls-files`, intra-repository references, JSONC).

Code review of the resumed pass-4 implementation — 2026-10-21:

- [x] [Review][Patch] Builds `PlatformAdoptionSourceAudit.cs` / `PlatformAdoptionValidationTests.cs` — reject split direct-reference targets inside probes while preserving immediate assertions and normal path access (P4BH2).
- [x] [Review][Patch] Same Builds files — recognize negated shell file-test probes (P4BH3/P4EH3).
- [x] [Review][Patch] Same Builds files — recognize quoted reserved property overrides in executable dotnet commands, keeping displayed examples/comments valid (P4BH4).
- [x] [Review][Patch] Same Builds files — inspect named Dapr component arguments after nested earlier argument expressions (P4BH9).
- [x] [Review][Patch] Builds `PlatformManifestCommandTests.cs` and Platform `DomainEnrollmentKitTests.cs` — assert failed JSON requirement rows, independent passes and scope structurally (P4VG1).

Code review 2026-10-21 (pass 5) of the full story product diff: Platform `3d51fed..c65d87a` story paths plus `../../../../implementation-artifacts/evidence/1-13/README.md`, and Builds `5d03f1d..359fee2` story paths. Platform HEAD then moved to `1144e30` with Works-only changes; story paths are unchanged. Layers: Blind Hunter, Edge Case Hunter, Verification Gap, Acceptance Auditor; none failed. Triage confirmed the following:
- `/pushall` merged local `fix/domain-enrollment-pass-4` into Builds `main` and pushed it, giving `origin/main` = `359fee2`. CI `39641234924` passed.
- Platform `/pushall` commit `37715f3` moved the Builds gitlink from the `f97065c` restoration to `359fee2`.
- The `/pushall` skill checks out the default branch in every submodule and merges every local branch (`.github/skills/pushall/SKILL.md:74-86`).
- Grepping real modules found argv-built `-property:` routing-evaluation tests in Tenants, EventStore and Conversations, and no `Path.Join` sibling form.

- [x] [Review][Decision] Platform's Builds gitlink and Builds `main` hold the unreleased `359fee2` again (resolved P5-D1B, 2026-10-21: release `main`), while the pin stays `4.35.1` — the frozen completion constraint ("actual published tool pin/release-tag gitlink") and decision P4-D1A are violated again. Platform HEAD and `origin/main` record `references/Hexalith.Builds` = `359fee2` ≠ `v4.35.1^{commit}` `f8599224`.
  - `AcceptedToolPinEqualsSupportedRangeFloorAsync` (`DomainEnrollmentKitTests.cs:59-61`) fails at HEAD, as verified with the built DLL. `ReleasedPinnedToolValidatesDisposableWorkspaceWithoutWrites` (line 116) also fails.
  - `README.md:44-50` ("catalog commit is `f8599224…`"; "the Builds gitlink moves to that version's release-tag commit") is false.
  - Platform picks up the unreleased Parties 1.5.1 bump in `Props/Directory.Packages.props` and a changed `Tools/package-version-audit.json`.
  - Builds `origin/main` now contains integration `1ae50de`, which the owner had rolled back ("Intentional — retain the rollback"), plus the pass-4 commits `26317ab`/`750b1a0`. No owner decision supersedes that rollback.
  - Restoring the gitlink alone recurs: `/pushall` returns every submodule to its default branch and commits the pointers.

  Options:
  - (A) Restore the gitlink and checkout to `f8599224` again and record that the owner's push supersedes the rollback. The story stays open, and the next `/pushall` undoes the restoration.
  - (B) Treat the owner's `/pushall` push as accepting `359fee2` on `main`. Apply this pass's patches, then dispatch the gated release (next patch version, e.g. `4.35.2`) on the owner's "I approve". Pin it, raise the floor, and move the gitlink to its tag. Run fresh acceptance, then close the final task.
  - (C) Force-push Builds `main` back to `2744d54`, honoring the rollback, and restore the gitlink. This is destructive and discards the owner's own push.

  [acceptance-auditor+blind-hunter+edge-case-hunter+verification-gap; high]
- [x] [Review][Patch] Release Builds `main`, including this pass's patches, then pin its tag (decision P5-D1B, 2026-10-21) [.config/dotnet-tools.json:6] — The owner's `/pushall` push accepts `359fee2` on Builds `main`, which supersedes the earlier "retain the rollback". Steps:
  1. Land the Builds patches below on `main`.
  2. Run the full Builds suite.
  3. Get the owner's "I approve" before dispatch. NuGet publication cannot be undone.
  4. Dispatch the existing gated release for the next patch version (e.g. `4.35.2`).
  5. Pin that version with roll-forward disabled and raise the floor to `[<version>, 5.0.0-0)`.
  6. Move the Builds gitlink and checkout to its release-tag commit, and update `README.md:39-50`.
  7. Rerun all kit tests and the fresh NuGet-only human/JSON commands, then record the canonical identities.
  This closes the final Tasks item. [acceptance-auditor+blind-hunter+edge-case-hunter+verification-gap; high]
- [x] [Review][Patch] Bring the evidence README to the current state [_bmad-output/implementation-artifacts/evidence/1-13/README.md:3] — The status line ("accepted 4.35.1 gitlink restored; owner retained remote rollback") and lines 24-33 are false at HEAD and remote. They also name superseded candidate `26317ab` with 1,459 cases instead of final `750b1a0` (1,483/1,486). The v4.35.0 release section is not labeled historical, and no current-state table or next-step procedure for the open publication/pin task exists. Rewrite the head as one current-state table: accepted pin/range/tool source, Platform gitlink, Builds remote `main`, latest candidate, and open gates with exit criteria per the D1 outcome. Label the superseded sections historical. [blind-hunter+edge-case-hunter+verification-gap+acceptance-auditor; medium]
- [x] [Review][Patch] Make guide §4 match the audit it describes [docs/domain-module-enrollment.md:163] — Under 4.35.1 it discloses only the asserted-probe false failure. Published `f8599224` also fails any `StoreName`/`ComponentName`/`storeName`/`pubsubName` string assignment with no Dapr context (for example `const string StoreName = "BusinessStore";`), and YAML `Null`/`NULL` defaults (case-sensitive `"null"`). The pending list also overstates: nested generic Dapr calls are matched only one level deep, and split-segment detection covers only `Path.Combine`/`os.path.join`/`Join-Path` with an exact `".."` segment. Under D1 (A), list every known 4.35.1 false failure and state the candidate bounds exactly. Under (B), describe the released tool's behavior and drop the 4.35.1/pending paragraphs. [acceptance-auditor+edge-case-hunter; medium]
- [x] [Review][Patch] Padded or multi-line cross-module property values are untested [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:252] — Dropping `include.Trim()` lets a newline-prefixed `<BuildPackageProps>` sibling path resolve under the module and pass, and no test fails. Add padded and multi-line failing `InlineData` to `CustomBuildPropertiesCannotSelectDependencyPathsAsync` (test line 1015). [verification-gap; medium]
- [x] [Review][Patch] Pass-4 syntax forms have no regression rows [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:96] — No test exercises the `@$` literal alternative (line 96), the `(?!=)` comparison guard (line 79), the `then|do|exec` prefixes (line 173) or the `/p:` switch (line 177); narrowing any of them keeps the suite green. Add these rows:
  - `PublishEventAsync(@$"pubsub", …)` → fail
  - `[[ $UseNuGetDeps == true ]]` and `if UseHexalithProjectReferences == False:` → pass
  - `if x; then dotnet build "-p:UseNuGetDeps=false"; fi` → fail
  - `dotnet build "/p:UseNuGetDeps=false"` → fail

  [verification-gap; medium]
- [x] [Review][Patch] Quoted `-property:`/`/property:` and `;`-list reserved overrides escape `HasDotnetPropertyOverride` [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:177] — The switch alternation lists only `-p:`, `/p:` and `--property`. As a result, `dotnet build "-property:UseNuGetDeps=false"` and `dotnet build "-p:A=1;UseNuGetDeps=false"` pass, because string masking hides them from the assignment check. MSBuild accepts `-property:`, and real modules use that spelling. Add `-property:`/`/property:` and allow a `[^\s'";]*;` prefix, with failing rows. [verification-gap+edge-case-hunter; low]
- [x] [Review][Patch] `Path.Join` and joined `"../Hexalith.*"` segments escape the segment-built sibling check [references/Hexalith.Builds/src/libraries/Hexalith.Builds.Tooling/Manifest/PlatformAdoptionSourceAudit.cs:265] — Only `Path.Combine`, `os.path.join` and `Join-Path` with a standalone `".."` segment match. `Path.Join(root, "..", "Hexalith.Builds")` and `Path.Combine(root, "../Hexalith.Builds")` outside a probe therefore pass, although decision P4-D2a flags the equivalent split form. Add `Path\s*\.\s*Join` and a joined `@?['"](?:\.\.[/\\])+(?:references[/\\])?Hexalith\.` segment, with failing rows and an in-module control. [edge-case-hunter; low]
- [x] [Review][Patch] The Builds README does not mention `validate --adoption` [references/Hexalith.Builds/README.md:402] — "Platform Declaration v2 Enrollment" documents only manifest validation. Add the opt-in flag, its read-only bounded scope and the requirement rows, and link the Platform enrollment guide. [blind-hunter; low]
- [x] [Review][Defer] No automatic pin ↔ gitlink gate runs before a Platform push [.github/skills/pushall/SKILL.md:74] — deferred: the fix edits the `/pushall` skill (it should skip advancing a submodule whose gitlink is a pinned release tag) or adds a Platform CI workflow running `AcceptedToolPinEqualsSupportedRangeFloorAsync`. Both are agent-context or infrastructure changes outside this story. `37715f3` showed the drift passes unnoticed.

Rejected (pass 5):
- `low` A segment-built sibling probe that is immediately asserted still fails (acceptance-auditor): this is consistent with decision P4-D2a ("flag any"), and asserted sibling-absence probes appear in no target module; the fix adds an exemption branch.
- `false` An asserted sibling-existence probe passes (blind-hunter): an assertion has no alternative branch, so it selects no dependency. The D1a exemption covers exactly this case.
- `low` The guide does not list the nine requirement IDs, the JSON shape or exit codes: rejected previously in passes 2 and 3. Each row's reason text names the fix.
- `false` The guide lacks a `git add` step: untracked declaration, inventory or pin files cause no false failure, and the guide already says scans see the tracked workspace (lines 115-117).
- `low` The SM-2 checklist has no static-report row: the checklist matches the spec's field list, and the result/diagnostics fields hold the report. This is process only.
- `low` Masker forms (shell/PowerShell single-quote backslash, `$#`, `<# #>`, Python `'''`, C# `@$`/`@""""`/`#region`, nested interpolation quotes; blind-hunter, edge-case-hunter): rejected previously in passes 2-4. Fixing them needs per-language lexing.
- `low` Quadratic prefix rescans (blind-hunter, edge-case-hunter): rejected previously.
- `low` The kit test has no process timeout and depends on a local tag (blind-hunter, edge-case-hunter): the timeout was rejected three times before, and a missing tag fails loudly in `rev-parse`.
- `low` Symlinked absolute manifest paths fail the declaration check: macOS was not shown to be a target, the documented relative paths are unaffected, and the fix adds canonicalization.
- `false` The diff includes other stories' README and submodule-log hunks: an artifact of the review range, rejected previously.
- `low` Generic arguments nested more than one level: matches the earlier P4BH8 rejection.
- `low` A named component literal after an argument containing braces: the named-argument order is uncommon, and the fix changes the shared `ProbeArgumentEnd`.
- `low` Reserved switches in C# `ArgumentList`/script argv strings: the only real occurrences (Tenants `PackageGovernanceTests.cs:779-782`, EventStore `DomainModuleAuthoringGuardrailTests.cs:1424`, Conversations) are `-getProperty` routing-evaluation tests. Flagging them would be a false failure, so they are left to human review.
- `low` `.rsp`/`.proj`/`.psm1`/`.cmd` files are not scanned: rejected previously. Tenants' only `MSBuild.rsp` sets no reserved property.
- `low` `$(MSBuildProjectDirectory)`/`$(SolutionDir)`, cross-drive and UNC includes: rejected four times before.
- `low` Unquoted or absent-target ancestor lookups: matches the P4EH1 rejection.
- `low` The reserved-name assignment check flags ordinary variables such as `hexalithRoot`: grepping the real modules found none, and the fix adds a context branch.
- `low` YAML alias amplification, cycles and depth: rejected five times before.
- `low` An untracked inventory or manifest still grants exclusions: validating the working tree before commit is the guide's flow, and a tracking requirement adds a guard.
- `low` `consumers: ["none", "x"]`: rejected previously.
- `false` A NUL manifest path or empty `manifestPaths`: rejected previously in pass 4.
- `low` `[method: Topic]`, generic `WithTopic<T>`, and constant or interpolated `/dapr/subscribe`: uncommon, and the Dapr SDK has no generic `WithTopic`.
- `low` `DirectoryInfo(...).Exists`, the pathlib `/` operator, `Get-Item`/`Resolve-Path` probes: none appears in target modules, and the fix adds a suffix-check branch.
- `low` Kit test: missing root NRE, Windows read-only cleanup, uppercase `[X]`: rejected previously.

## Implementation Notes

Post-release patch implementation, 2026-10-21: preserve the original story baselines above. Concurrent `/pushall` operations captured in-progress source in Builds `1e87f193d7d8450233faa1e46a7a646edfaf5c79`, `32af59cdaa2ae4786ab80c59433e17adccbba62b` and `17d0c6ffec5fb3c8d8058e67cb85644460cb5256`, and Platform `bc36d21d4b049911253beffaf45deb9bb806024e` and `7b5548f0d308d27af9d5fda5b68c6b959c053185`. These observations grant no owner approval or release acceptance. Review original baseline through final worktree, including the captured changes. The published pin remains `4.35.0`; the final release/pinning task is reopened for the corrected candidate. Source-only fixes and local evidence do not complete it. See `../../../../implementation-artifacts/evidence/1-13/post-release-patch/`.

Owner approved reviewed Builds candidate `fff4a212180d8cd1c5c0759655a9bc4fb6963c45` and the gated release on 2026-10-20 at 12:57:36 UTC (reply: “Approve candidate and release”). Recorded in evidence/1-13/owner-approval.json. Upstream source push is authorized; exact-source CI and the existing release pipeline remain required before pinning.

Planning assessment: no unresolved intent choices. Footprint: kit, Builds validator/CLI/results/tests, Platform tests/pins/evidence. NuGet publication is irreversible and requires the existing release approval gate; no publication during planning.

Implementation baseline: Builds `5d03f1db9c38db34ecac7fe6048937478ffb82cc`. A concurrent `/pushall` commit captured in-progress local files at `1c560aa3ad0407717ef0e2ce5fb5e48f0ffd32a1`; review from the original Builds baseline through the final worktree, not HEAD-only. This does not establish owner approval, publication or Platform release acceptance.

Implementation handoff: execute sequentially. Step 3 permits local work only: no pushes or remote operations. Prepare and verify the local release candidate; leave publication/pinning for the orchestrator after review. Preserve concurrent work and stage only story-owned paths. Read owning repository guidance before edits. Work in the owning repository for Git operations.

## Spec Change Log

## Review Triage Log

### Pass 1 — 2026-10-20

Every finding was classified before grouping. All surviving entries are local corrections to demonstrated inputs, with no new public surface; route: patch.

| ID | Verdict | Evidence and route |
| --- | --- | --- |
| BH1 | medium | `tracked` removes every references/ path, although ordinary tracked helpers may live there. Git ls-files already represents real submodules as gitlinks. Patch the overbroad filter and test a tracked helper. |
| BH2 | medium | Dependency names become title-cased repository paths and membership uses ordinal case; actual ChatBot naming is rejected. Match existing direct repository identities without inventing casing. |
| BH3 | medium | Scan skips frozen directories before selecting audit type, so an inventoried host's mode assignment bypasses dependency checks. Preserve dependency inspection inside frozen hosts; limit the legacy exclusion to Dapr hosting patterns. |
| BH4 | medium | Inventory checks index membership but not physical project existence, then excludes the directory. Add existing-file confinement before exclusion. |
| BH5 | medium | The unconditional selector check covers only exact-case mode names and *Root, missing generated *FromSource and case-insensitive MSBuild names. Normalize property matching and cover assignments. |
| BH6 | medium | Imports are absent from selector kinds, allowing a dependency import guarded by Exists while unrelated optional imports correctly pass. Include dependency-selecting imports without rejecting optional imports. |
| BH7 | medium | The discovery regex contains bare Path followed by Hexalith/Root; ordinary Path.Combine calls fail. Require a real filesystem existence/discovery probe. |
| BH8 | medium | Raw C# text is scanned as executable code, so a removed invocation in a comment fails enrollment. Ignore comments/string-only invocation text with focused regressions. |
| BH9 | medium | Configuration scanning recognizes generic names, not the declaration's Sample:Dapr:EventsComponent key; the shipped example can retain a physical default. Check declared keys in supported configuration formats. |
| BH10 | low | The Topic expression omits global:: and normal qualified syntax. A directly corrected attribute matcher covers this demonstrated standard syntax without a new policy. |
| EH1 | medium | The references check excludes self only from the required set; it never rejects an existing self gitlink. Add the demonstrated self-reference refusal before source mapping. |
| EH2 | medium | Same missing physical-existence check as BH4; verified the inventory path is used to exclude scanning without opening the project. Patch with BH4. |
| EH3 | medium | Pin checks ignore commands, so an empty command array passes though documented dotnet tool run cannot resolve hexalith-module. Require the declared command and test malformed/missing arrays. |
| EH4 | medium | Same demonstrated comment false failure as BH8. Patch with BH8; the review's snippet is a suggested correction, not an existing guard. |
| VG1 | medium | Pre-verified regression gap: no test exercises the existing JSON/YAML/YML configuration-default branch. Add format-specific failures and legitimate inputs alongside BH9. |
| VG2 | medium | Pre-verified regression gap: matching dirty working-tree pins never diverge from committed Platform in current tests. Add a regression preserving committed HEAD while changing both local versions. |
| VG3 | medium | The compiled reproduction rejects Path.Combine(environment.ContentRootPath, ...); the bare-Path alternative directly explains it. Patch with BH7. |

Grouping: BH1; BH2; BH3; BH4/EH2; BH5; BH6; BH7/VG3; BH8/EH4; BH9/VG1; BH10; EH1; EH3; VG2. All route to patch. Publication and broad-gate failures remain unresolved acceptance work, not fabricated completion evidence.

All 17 findings are fixed and their targeted regressions passed (65 cases plus 3 final generic-configuration format cases). No finding was deferred. The earlier broad failures were superseded by a restored normal Platform build and stable full Builds verification; owner approval, gated publication and fresh released-pin acceptance are complete (see final verification below).

### Post-release correction review — 2026-10-21

All three required layers completed against the original-baseline story product diff. Each finding was classified individually before grouping. The reviewer floor arithmetic is metadata, not a defect.

| ID | Verdict | Evidence and route |
| --- | --- | --- |
| BH21-1 | medium | `InspectBuild` resolves project paths only to test module escape and does not reject a direct hard-coded references/Hexalith dependency path or import. Such paths bypass the mapped root and break package/source selection. Patch the demonstrated dependency-path classification; keep intra-module paths and mapped roots valid. |
| BH21-2 | medium | `generated` covers only Root/FromSource, while SourceMappingMaterializer writes HexalithSourceMappingMode and HexalithTenantsBasePath. Their demonstrated assignments evade the audit. Patch those known tool-owned properties and aliases without widening public policy. |
| BH21-3 | medium | Any Include/Project containing Hexalith triggers the Exists refusal, including optional local project/targets files that stay within the active module. Patch dependency classification before the Exists check and retain direct/nested/sibling refusals. |
| BH21-4 | low | Matching raw content requires the invocation name to meet `(` through whitespace only, so a block comment between them hides MapSubscribeHandler. Patch the direct matcher to use comment-masked text with executable positions. |
| BH21-5 | medium | The probe and target expressions use line-bounded spans, so a supported Python/C# probe split across lines evades the known-pattern audit. Patch argument-span matching for the demonstrated multiline calls while stopping at statement boundaries. |
| BH21-6 | medium | The shell probe alternation contains `[ -d` but omits equivalent `test -d`, permitting the demonstrated sibling-directory selector. Patch this existing supported-language expression. |
| BH21-7 | low | Physical() exempts literal strings null/~ as well as actual null. Rejected: these unusual component-name values are unlikely in ordinary use, and distinguishing quoted YAML scalar values requires additional parsing branches; mandatory human source review covers unsupported configurations. |
| BH21-8 | low | The C# literal matcher starts at a double quote, so @"literal" is missed. Patch the direct literal expression to include the ordinary verbatim prefix. |
| BH21-9 | low | Pin() validates the tool entry but not an outer manifest version 99, which dotnet rejects. Rejected: this is an unusual malformed .NET manifest and adding a new enclosing-structure guard exceeds a direct correction; the documented dotnet tool restore fails before use. |
| BH21-10 | medium | The references requirement accepts case-insensitive Platform identity, while tool-pin opens a fixed-casing path on Linux. Patch pin lookup to consume the actual resolved direct-reference path. |
| EH21-1 | medium | Same demonstrated case-sensitive Platform lookup defect as BH21-10. Group with BH21-10 only after this individual classification. |
| EH21-2 | low | The second-project confinement check uses ordinal `.csproj` while hosting Kind() is case-insensitive, so Other.CSPROJ evades confinement and gains the hosting exclusion. Patch the comparison directly. |
| EH21-3 | low | A self-referential YAML alias can recurse in InspectYaml. Rejected under the previously recorded bounded YAML-alias decision: malformed owner-authored configuration is unlikely in ordinary use and a cycle guard adds parsing state/branches; human review remains required. |
| VG21-1 | medium | Pre-verified gap: no adoption regression supplies true/malformed rollForward, so deleting its existing rejection would leave current tests passing. Patch test coverage of the current rule. |
| VG21-2 | medium | Pre-verified gap: no adoption source-scan caller test tracks an external source symlink; manifest/resolver tests do not cover this call path. Patch coverage of the existing physical-confinement rule. |

Survivor grouping: BH21-1; BH21-2; BH21-3; BH21-4; BH21-5; BH21-6; BH21-8; BH21-10/EH21-1; EH21-2; VG21-1; VG21-2. Every survivor is a direct correction or regression for a demonstrated existing state, adds no public surface, and routes to patch. No intent-gap, bad-spec or deferred entry.

### Resumed build review — 2026-10-21 (pass-3 corrections)

All three required independent layers completed against the original-baseline story product diff, including the local pass-3 corrections. Each finding was classified before grouping. The blind review's floor arithmetic is metadata, not a defect.

| ID | Verdict | Evidence and route |
| --- | --- | --- |
| RBH1 | false | The candidate is explicitly local: the final publication/pin task is unchecked, the evidence marks the next release pending, and the accepted 4.35.1 identity is retained. No new released-support claim is made. Owner review and publication remain required acceptance work, not a source patch. |
| RBH2 | low | Carried from EH21-3: InspectYaml still recursively follows aliases. The same owner-authored cyclic YAML case remains unlikely in ordinary module enrollment; cycle/depth tracking adds parser state. Retain the recorded rejection and mandatory human review. |
| RBH3 | medium | Supported scripts with direct reserved-mode assignments or dotnet build property overrides pass the existing helper/probe-only audit. These demonstrated overrides bypass tool selection. Patch the known assignment/argument forms with focused valid-script controls. |
| RBH4 | medium | ProjectReference AdditionalProperties and MSBuild task Properties carry reserved assignments in values, while InspectBuild checks element names and reference paths. The demonstrated override passes. Patch those existing metadata/task forms directly. |
| RBH5 | low | Carried from pass-3 MSBuildProjectDirectory/SolutionDir rejection: unresolved built-in directory properties still return false in IsCrossModulePath. No target-module occurrence was demonstrated; substitution adds branches. Retain rejection and human review for unsupported indirection. |
| RBH6 | low | Carried from pass-3 semicolon Include rejection: a list is still treated as one path. This uncommon target-module form needs a new split loop. Retain the recorded rejection. |
| RBH7 | low | Named pattern arguments and the ordinary trailing slash evade the fixed subscription-route regex. Both are demonstrated supported C# forms; a direct matcher correction routes to patch. |
| RBH8 | low | Raw and constant interpolated C# strings evade the literal first-argument matcher, despite being executable literals. Extend the existing literal matcher for the demonstrated ordinary forms; route patch. |
| RBH9 | low | A named bindingName literal is absent from the known component-argument alternatives. Add this demonstrated supported parameter directly; route patch. |
| RBH10 | medium | The generic StoreName/ComponentName assignment matcher has no Dapr context, so an unrelated business constant fails enrollment. Restrict generic assignment matching to demonstrated Dapr binding context, retaining direct API and Dapr-specific property checks; route patch. |
| RBH11 | medium | Leaf properties resolving outside the module are all treated as dependency selectors, so BaseOutputPath pointing to ../artifacts fails. This is a demonstrated standard output setting. Restrict leaf-value dependency classification to known dependency targets while keeping project/import confinement and known fallback checks; route patch. |
| REH1 | low | Carried from BH21-7: Physical still accepts literal strings null/~ alongside typed null. Such component names remain unlikely; preserving scalar typing requires parsing branches. Retain the recorded rejection. |
| REH2 | low | The hash-comment masker can hide a probe following a shell parameter expansion such as ${value#refs}. This is the previously rejected rare shell-masker class; per-language expansion/comment parsing adds branches. Retain rejection and human review. |
| REH3 | low | An executable Dapr call inside a C# interpolation expression can be hidden by the string masker. This uncommon call placement requires nested expression parsing rather than a direct literal correction. Reject under the existing bounded-masker decision; human review remains required. |
| REH4 | low | Carried from EH21-3 and RBH2: the same cyclic YAML alias can abort traversal. Retain the earlier low rejection; do not patch or defer it again. |
| RVG1 | medium | Pre-verified regression gap: only a baseline dependency is deinitialized in current tests; the additional ChatBot case is initialized. Add a recorded-but-uninitialized additional declared dependency case and verify gitlinks fails without initialization; route patch. |

Survivor groups: RBH3; RBH4; RBH7; RBH8; RBH9; RBH10; RBH11; RVG1. All are direct corrections/regressions for demonstrated inputs, add no public surface, and route to patch. No intent gap, bad-spec loopback or new deferral. The existing Parties owner-led enrollment deferral remains unchanged.

### Pass-4 build review — 2026-10-21

All three required independent layers completed against the original-baseline story product diff and final pass-4 candidate `26317ab0060fc53dc842193729a503e144d142be`. All 16 findings are classified individually before grouping; reviewer floor arithmetic is metadata. The published checkout and retained upstream rollback remain unchanged.

| ID | Verdict | Evidence and route |
| --- | --- | --- |
| P4BH1 | low | Carried from RBH2/REH4: owner-authored cyclic YAML aliases can overflow recursive traversal. Prior rejection remains: cycle/depth tracking adds parser state for an unlikely configuration; human review is required. Reject again, no patch or new deferral. |
| P4BH2 | medium | `HasDependencyProbe` recognizes only joined dependency-target text, while the split-constructor helper requires a parent segment. A direct `Directory.Exists(Path.Combine(root, "references", "Hexalith.Other"))` therefore passes. Extend split direct-reference recognition inside probe arguments, preserving ordinary path access and immediate assertions; patch. |
| P4BH3 | medium | The shell test alternation requires the file operator immediately after `test` or `[`, so ordinary `! -d` sibling selectors pass. Permit optional negation in that existing matcher and regress both forms; patch. |
| P4BH4 | medium | String masking hides a reserved property argument in executable `dotnet build "-p:UseNuGetDeps=false"`. The invocation still overrides tool selection. Recognize quoted property overrides within executable dotnet commands, preserving displayed examples/comments; patch. |
| P4BH5 | low | Carried from pass-4 masking rejection: PowerShell block comments remain outside the hash-line masker. Per-language block/here-string parsing adds branches for an uncommon enrollment input; retain the rejection and mandatory human audit. |
| P4BH6 | low | Carried from RBH5 and the recorded MSBuildProjectDirectory/SolutionDir rejection: unresolved built-in property prefixes remain outside known path normalization. No target-module occurrence is established; substitution adds branches. Reject again. |
| P4BH7 | low | Carried from RBH6: semicolon Include lists are still one path. This uncommon target-module form needs a split loop; retain the existing rejection. |
| P4BH8 | low | The accepted pass-4 correction explicitly bounds nested generics to one nested level. A deeper List/Dictionary shape is a real unsupported form, backstopped by human review; balancing arbitrary generics adds parsing logic for an undemonstrated target-module state. Reject. |
| P4BH9 | medium | A Dapr named component argument after an earlier `GetKey()` call passes because the prefix matcher forbids parentheses. Inspect named arguments in the bounded enclosing Dapr call, preserving unrelated business arguments; patch. |
| P4BH10 | low | Carried from REH1/BH21-7: strings "null"/"~" remain accepted as unset alongside typed null. These physical-name values are unlikely; scalar typing adds parser branches. Retain the earlier rejection. |
| P4EH1 | low | A literal ancestor search starting inside the module can find a custom props file only outside it; default-start overloads are also unrecognized. Pass-4 deliberately guards explicit outside start directories and preserves in-module starts. Evaluating actual ancestor results/default overloads adds filesystem-search state for an uncommon absent-local/custom-external input; retain bounded checks and required human review, reject. |
| P4EH2 | low | Carried from REH1/BH21-7: quoted null/tilde scalar names repeat the same known typing limitation; retain the prior rejection. |
| P4EH3 | medium | The independently reproduced negated shell forms have the same direct matcher omission as P4BH3; patch after individual classification. |
| P4EH4 | low | Carried from RBH2/REH4: independently reproduced YAML cycle repeats the same already-rejected owner-authored input; retain rejection. |
| P4VG1 | medium | Pre-verified public-contract coverage gap: failed JSON tests assert only exit/substrings also available in diagnostics. Assert all adoption rows, the failing inventory row/file/reason, independent passing rows and scope in both Builds and Platform CLI tests; patch. |
| P4VG2 | low | Carried from REH1/BH21-7: the public-CLI null-string reproduction confirms the previously rejected scalar-typing edge; retain that verdict and rejection. |

Survivor groups: P4BH2; P4BH3/P4EH3; P4BH4; P4BH9; P4VG1. Each corrects a demonstrated existing syntax or contract assertion without new public surface; all route to patch. No intent gap, bad-spec loopback or new deferral.

## Verification

- Build and execute focused Builds test classes directly with xUnit v3; run the owning test project checks required for release.
- Run `DomainEnrollmentKitTests` and both output modes of released pinned `validate --adoption` on disposable passing/failing workspaces; confirm nonzero failure exits and unchanged Git state.
- Verify published version, release tag/gitlink equality and supported range; retain exact commands/results in story evidence.

Historical initial implementation verification (superseded by the final checks below): Builds focused Release build (zero warnings/errors), 97 focused adoption/manifest-command tests passed; Platform disposable focused lane ran the actual `DomainEnrollmentKitTests` against the same validator (4 passed); four direct candidate CLI human/JSON pass/fail commands preserved every workspace file hash and Git state. Normal Platform Release build and full Builds test suite remain blocked/failing amid existing/concurrent non-story dependency and legacy-fixture changes. See `../../../../implementation-artifacts/evidence/1-13/README.md` and retained raw outputs. At that initial checkpoint, release acceptance was pending. The final checks below supersede that state; human SM-2 remains a later module-owner responsibility.

Coordinator matrix audit: read the complete story-scoped combined Platform/Builds diff at `/tmp/story-1-13-review-zwttdunt.diff`. CompleteWorkspacePassesAndRemainsUnchangedAsync covers happy/read-only/sibling/legitimate guards; EveryRequirementFailureIsReportedAsync covers missing/malformed inputs, pins, direct references, gitlinks and forbidden patterns; InitializedNestedReferenceFailsReadOnlyAsync covers nested initialization; FrozenInventoryIsConfinedToExactHostingDirectoryAsync and arbitrary-exclusion cover inventory confinement; ReportsRenderRowsAndLeaveLegacyJsonUnchangedAsync plus PlatformManifestCommandTests cover legacy compatibility and output modes. All ran in the 97-pass output. Platform tests and four direct commands cover shipped templates and candidate behavior. Local implementation tasks are verified; the explicitly post-review publication/acceptance task remains open.

Final coordinator verification: stable full Builds suite ran 1,185 cases, 1,182 passed, zero failed, three enclosing-Platform-dependent skips. Three final generic configuration regressions also passed independently. Freshly restored normal Platform composition test project builds with zero warnings/errors and passes all four DomainEnrollmentKitTests. Four commands through a locally packaged tool and actual dotnet tool run pass in human/JSON success/failure modes, preserving all file hashes and Git state. All review findings are fixed, with none deferred. Builds local commits: `b6642fecff8617e1765d835e71ebde316e3f71a5` and `fff4a212180d8cd1c5c0759655a9bc4fb6963c45`. Complete product diff, source hashes and raw outputs are retained in evidence/1-13. The spec remained in-review at that local checkpoint; public release and fresh acceptance were completed afterward as recorded below.


Released acceptance — 2026-10-20: owner-approved source `fff4a212180d8cd1c5c0759655a9bc4fb6963c45` passed exact-source CI `39426403061` (Module 1,188 total, 1,185 passed, 0 failed, 3 context skips) and official release `39431435493`. Published `v4.35.0` points to that exact commit. Platform pins published tool `4.35.0` with roll-forward disabled, range `[4.35.0, 5.0.0-0)` and the matching Builds gitlink. Fresh NuGet-only restoration into an empty CLI home/package cache passed all four human/JSON success/failure commands with unchanged Git state and every file hash. All four Platform kit tests passed against the official released CLI. The fresh signed-package hash matches the publisher-verified remote package and its source-bound qualified inventory. Runtime catalog and AppHost topology are unchanged from v4.34.0. No review finding was deferred. All story execution tasks are complete; module-owner live SM-2 and retirement gates remain explicitly pending in their templates for later adoption. Canonical records, approval, workflow/release links and reproducible outputs are in `../../../../implementation-artifacts/evidence/1-13/README.md`.


Post-release local correction verification — 2026-10-21: all 23 accepted patch findings are implemented. The Builds Release test project builds with zero warnings/errors, and the final adoption/manifest-command classes pass 188/188 with no skips. A first full serial run passed 1,234 of 1,235 cases and exposed a new regression in the helper-argument bound; that expression was corrected, and all 188 affected cases passed afterward. The final complete serial rerun passes all 1,235 cases with zero errors, failures or skips (441.130 seconds). A fresh Release restore using only the existing local NuGet cache repairs the stale assets seen in the initial Platform build; the normal Platform composition test project then builds with zero warnings/errors and all five kit cases pass against the actual published pinned `4.35.0` tool. The guide copy/merge commands preserve an existing declaration and the unrelated `aspirate` `9.1.0` pin.

The final local CLI runs read-only in the real Parties checkout `6d9e3417f7abcd03e66a04de5084909c4b6c6115` in human and JSON modes. The workspace row passes with 474,480 tracked-path bytes; Git status and all 6,035 tracked-file hashes remain unchanged. Overall exit `1` records this nested checkout's uninitialized required direct references, absent inventory and bounded source findings; it is not a completed adoption or human SM-2 demonstration. Exact outputs, source/artifact hashes, concurrent commit identities, full original-baseline review diffs and narrower post-release correction diffs are under `../../../../implementation-artifacts/evidence/1-13/post-release-patch/`. All source changes are local corrections; no new owner approval, publication, accepted pin, support floor or retirement authority is claimed. The release/pinning task remains unchecked for the orchestrator.

Coordinator acceptance and matrix audit — 2026-10-21: read the complete story product diff from original Platform/Builds baselines, retaining the full repository diff separately at `/tmp/story-1-13-coordinator-ryh45yyb.diff` because it also contains concurrent stories. Reviewed story product snapshot: `/tmp/story-1-13-coordinator-ryh45yyb.story.diff`. Verified final outputs: 188 affected Builds cases, 1,235 full Builds cases and five released-pin Platform kit cases passed with zero failures/skips. CompleteWorkspacePassesAndRemainsUnchangedAsync and both AdoptionFlagReportsAllRequirementsAndFailuresAsync formats cover complete fixtures and SM-2 scope. EveryRequirementFailureIsReportedAsync plus InitializedNestedReferenceFailsReadOnlyAsync, DependencyProbesRequireDependencyTargetsAsync and DaprAuditUsesExecutableSyntaxAsync cover independent failures. OrdinaryPathAccessPassesAsync, ExactBuildsBootstrapDefaultIsPermittedAsync and IntraRepositoryProjectReferencesPassAsync cover legitimate guards/mapping/paths. FrozenInventoryIsConfinedToExactHostingDirectoryAsync and InvalidHostingRecordsGrantNoExemptionAsync cover missing inventory/arbitrary exclusion and root/dependency confinement. ReportsRenderRowsAndLeaveLegacyJsonUnchangedAsync plus the full manifest-command class cover ordinary validation compatibility. The full serial output executed all these tests without skips. Both real-Parties formats preserved status and 6,035 tracked-file hashes, with workspace PASS and expected enrollment failures. All local accepted patches are complete. The explicitly post-review owner-review/publication/pin task remains open and prevents story completion; review proceeds to prepare the exact candidate for that gate.

Post-review patch completion — 2026-10-21: all 11 surviving root-cause groups from the three required reviewers are corrected. The three rejected low findings and individual evidence remain in the triage table; none were deferred. Added regression methods BuildReferencesDistinguishLocalAndMappedDependenciesAsync, AlternateCasePlatformReferenceUsesItsActualPathAsync, ToolPinRejectsEnabledOrMalformedRollForwardAsync and ExternalTrackedSourceSymlinkFailsBothAuditsReadOnlyAsync, plus focused syntax/probe/inventory cases, all executed and passed. Final coordinator full Builds run: 1,293/1,293 passed, zero errors/failures/skips, 486.110 seconds. Final normal Platform build: zero warnings/errors; final released-pin kit tests: 5/5 passed. Repeated both real-Parties formats on final code, preserving Git status and all 6,035 tracked-file hashes.

Exact local Builds candidate is `4841778b0b018ff017cd31805aafea5f4ae3c011`; its working tree is clean. The candidate commit passed the pinned commitlint check. Owner approval of this corrected source, upstream exact-source CI, existing gated publication and fresh published-pin/range/release-tag acceptance remain pending. Preserve `in-review` rather than marking the story done while that explicit completion constraint is unmet. No push or remote mutation was performed.

Owner approved the reviewed correction candidate and its release/pinning on 2026-10-21 (verbatim reply: “I approve”). Approved Builds source `4841778b0b018ff017cd31805aafea5f4ae3c011` is preserved as a parent of integration source `f8599224457dda99e7c0ae4870147dd51b464feb`. Remote `92fd7a37b632f713833705c91ff35a373af997cc` contained only documentation/evidence/attribute changes; approved product/test/workflow/catalog bytes are unchanged. Pushed integrated main under the existing owner authorization; exact-source CI `39566514011` is pending. No release or pin acceptance is claimed yet.

Completed released correction acceptance — 2026-10-21: owner-approved correction `4841778b0b018ff017cd31805aafea5f4ae3c011` is preserved in exact integrated source `f8599224457dda99e7c0ae4870147dd51b464feb`. Exact-source CI `39566514011` passed (Module: 1,293 total, 1,290 passed, 3 documented context skips; Evidence: 107/107; integration: 1 passed, 12 context skips). Official release `39571131558` passed both current-source guards, configured production approval, source/package qualification, version-specific qualification and publication. Published `v4.35.1` at 2026-10-21T09:28:21Z resolves to that exact source. Platform pins `4.35.1`, disables roll-forward, raises the floor to `[4.35.1, 5.0.0-0)` and records the exact release-tag Builds gitlink.

Fresh NuGet.org-only restoration into empty CLI-home/package caches passed four human/JSON success/failure commands with every Git state/file hash unchanged. The passing fixture includes more than 65,536 bytes of tracked paths, oversized evidence JSON, JSONC and legitimate local project/import guards. The fresh signed Module package SHA-256 matches the official publisher's remote verification and source-bound qualified payload. The same fresh published binary passed two read-only real-Parties checks: workspace enumeration PASS across 474,480 tracked-path bytes, all 6,035 tracked-file hashes/status unchanged, expected exit 1 for incomplete enrollment. Normal Platform Release build has zero warnings/errors and all five released-pin kit tests pass. Runtime/SDK/hosting/dependency inputs are unchanged from v4.35.0. All story tasks and release gates are complete, with no review finding deferred. Human SM-2 and retirement gates remain pending for future module adoption. See [final release and acceptance evidence](../../../../implementation-artifacts/evidence/1-13/README.md) and [canonical accepted identities](../../../../implementation-artifacts/evidence/1-13/post-release-patch/release/accepted-identities.json).


Pass-3 local patch handoff — 2026-10-21: all 18 accepted unchecked patch findings are corrected, with focused regressions; the previously deferred Parties production-code finding remains owner-led enrollment work. Builds Release build has zero warnings/errors. The adoption/manifest-command classes passed 325/325; after narrowing the new condition check to known dependency paths so an unrelated `Exists('../Optional.props')` remains valid, the final custom-property group passed 15/15. The complete final serial Builds suite is running in exec session 60956 and must pass before this local verification is complete. A Release restore repairs the initial stale Platform assets; final normal Release build has zero warnings/errors and all five released-pin kit cases pass, including the full source-commit/recorded-gitlink assertion. Final local real-Parties human/JSON runs preserve Git status and all 6,035 tracked-file hashes, with workspace PASS and the asserted-probe false failure absent. Expected legacy enrollment failures remain; no other module was adopted. Exact commands, outputs, hashes and the local product diff are under `../../../../implementation-artifacts/evidence/1-13/pass-3/`. The final owner-review/publication/pin task is reopened: the accepted 4.35.1 pin/range/gitlink remains unchanged, and these local corrections have no new owner approval, upstream publication or fresh released-pin acceptance.


Coordinator leaf-value correction — 2026-10-21: the first pass-3 real-Parties output contained a new false `dependency-selectors` failure on `Directory.Build.targets`: the `\Ahttps://…` validation regex was normalized as a filesystem path. Leaf-property normalization now requires an explicit filesystem path form, retaining known direct/sibling/ancestor refusals. Exact regex, HTTPS URL and container-image regressions pass alongside path failure controls (21/21). Builds and normal Platform Release builds have zero warnings/errors; all five published-pin kit cases pass again. Repeated real-Parties human/JSON checks explicitly require and obtain `dependency-selectors` PASS plus workspace PASS, with Git status and all 6,035 tracked hashes unchanged. Prior full run 60956 was deliberately cancelled; its log is labeled `full-builds-tests-before-leaf-correction-interrupted.txt`. Final full suite is restarted in implementation-agent session 40991, writing `../../../../implementation-artifacts/evidence/1-13/pass-3/full-builds-tests.txt` and an exit-code sentinel `full-builds-tests.exitcode` on completion. The coordinator monitors those files because exec sessions are agent-scoped. Source/artifact hashes and outputs are updated; release/pin gates remain open and the accepted identity is unchanged.


Final resumed-build coordinator verification — 2026-10-21: all 18 accepted pass-3 patches, the coordinator's non-path leaf-value correction and all eight surviving independent-review groups are complete. Three review layers completed; all 16 findings were classified individually, with prior rejected edge cases retained and no new deferral. Final Builds Release build has zero warnings/errors; 168 affected cases passed before the last context refinement, then all 56 final Dapr cases passed after a direct analyzer correction. The unfiltered final Builds suite passes **1,420/1,420**, zero errors/failures/skips/not-run cases, in 563.736 seconds. Normal Platform Release build has zero warnings/errors and all five released-pin kit cases pass. Both final real-Parties formats preserve status and all 6,035 tracked hashes; workspace and dependency-selectors pass, with expected overall failure for incomplete module enrollment. Source/artifact hashes and every matrix row are recorded under `../../../../implementation-artifacts/evidence/1-13/pass-3/`. Delegated full output without a summary/exit and intentionally cancelled runs are not passing evidence.

Reviewed local Builds candidate: `af4bf9f2e4d3fd913c536a08bb0c9e8a54f9f260`. Its exact source bytes match final verification. Platform retains published 4.35.1, support range `[4.35.1, 5.0.0-0)` and release-tag gitlink `f8599224457dda99e7c0ae4870147dd51b464feb`; the checked-out Builds HEAD is the new local candidate, intentionally ahead of that accepted gitlink. No push or remote mutation occurred. The explicit frozen completion requirement still needs owner approval, upstream exact-source CI, gated publication and fresh released-pin/range/tag/gitlink acceptance. Preserve **in-review**, rather than the generic workflow's automatic done status, until that acceptance task is complete.


Owner-directed rollback disposition — 2026-10-21: the owner approved the reviewed
pass-3 candidate with “approve”. Integration `1ae50de72e0755a2a43a1b33764b6b87eecba154`
preserves approved source `af4bf9f2e4d3fd913c536a08bb0c9e8a54f9f260` and the concurrent
upstream Parties 1.5.1 package pin; all four reviewed source hashes are unchanged.
Its ordinary push started exact-source CI `39616688160`. At 14:38:46 UTC the owner
account force-pushed Builds main back to `2744d549270298cfe73679f76b477a7368429006`,
which canceled CI before the build completed. The owner clarified **“Intentional —
retain the rollback”**. Do not restore that integration or dispatch a release under
the earlier approval. No release was dispatched and no new tool pin/range was set.
Both reviewed local commits remain available. Record: `../../../../implementation-artifacts/evidence/1-13/pass-3/release/owner-approval.json`.

Concurrent Platform `/pushall` commit `0523573cf1e9b0b7b7ada22d9ac050f219070a49`
moved its Builds gitlink to the unpublished integration. Preserve that concurrent
commit. The actual published tool still reports `4.35.1+f8599224457dda99e7c0ae4870147dd51b464feb`,
so current HEAD has a pin/gitlink mismatch and is not accepted as a new release.
The earlier five passing kit cases predate that pointer change. The reviewed
candidate's full 1,420-case local verification remains valid for its unchanged
source bytes; a new read-only preflight on updated Parties `63cd1279a82df47af3d16dd0ff9f002f3e4c86eb`
preserves all 6,098 tracked hashes/status and passes workspace/dependency audits.
The final publication/pin task stays unchecked, spec **in-review**, sprint **review**.
The current owner decision stops this release attempt; human SM-2/retirement and
other module adoption remain separate owner-led work.


Pass-4 coordinator acceptance audit — 2026-10-21: all 11 accepted local patches are implemented. Platform restoration commit `f97065cc31c2bdc1afd11c515298cc8f1a51380b` records the published `v4.35.1` Builds source `f8599224457dda99e7c0ae4870147dd51b464feb`; the pin/range remain 4.35.1 / `[4.35.1, 5.0.0-0)`. The unreleased integration and new matcher corrections are retained on Builds scratch branch `fix/domain-enrollment-pass-4`, outside Platform’s direct accepted checkout. The original story baselines and owner-directed upstream rollback are preserved.

The coordinator read the combined original-baseline Platform and Builds product snapshots and the complete pass-4 correction delta. The full repository snapshot at `/tmp/story-1-13-coordinator-jo8v0us9.diff` also retains unrelated concurrent-story changes and untracked evidence. Final candidate Release build has zero warnings/errors. The full serial Builds suite passes 1,456 of 1,459 cases, with zero errors/failures/not-run and three separately documented enclosing-Platform location skips (786.275 seconds); none covers a changed matcher or matrix row. All five normal Platform kit cases pass against actual restored HEAD and the published tool, including offline pin/range/tag/gitlink identity and both CLI formats. Fresh NuGet-only human/JSON success/failure commands preserve every workspace hash/status; both candidate and published real-Parties runs preserve all 6,098 tracked hashes/status. The published package hash matches prior qualified release evidence.

Matrix audit: complete/read-only workspaces are covered by `CompleteWorkspacePassesAndRemainsUnchangedAsync`, `AdoptionFlagReportsAllRequirementsAndFailuresAsync` and the Platform kit; independent failures by `EveryRequirementFailureIsReportedAsync` and `InitializedNestedReferenceFailsReadOnlyAsync`; valid guards/mapping and sibling presence by the complete fixture, `OrdinaryPathAccessPassesAsync`, `ExactBuildsBootstrapDefaultIsPermittedAsync` and `BuildReferencesDistinguishLocalAndMappedDependenciesAsync`; frozen confinement by `FrozenInventoryIsConfinedToExactHostingDirectoryAsync` and `InvalidHostingRecordsGrantNoExemptionAsync`; legacy output by `ReportsRenderRowsAndLeaveLegacyJsonUnchangedAsync` and the full manifest-command class. Every covering candidate test ran and passed in the full suite. Human SM-2 is intentionally pending in the owner template. The final publication/pin task remains open for the unpublished candidate; preserve in-review until a new owner decision and the original gated acceptance requirements are satisfied. See [pass-4 evidence](../../../../implementation-artifacts/evidence/1-13/pass-4/README.md).


Final pass-4 review closure — 2026-10-21: all three independent layers completed, all 16 findings were classified individually, and all five surviving correction groups are fixed without a new deferral. Final local Builds candidate `750b1a0e739b73c48e31f3ee812d37ab7950d8c3` preserves the prior reviewed integration/candidate on scratch branch `fix/domain-enrollment-pass-4`; its tree is clean and source bytes match final verification. Final Builds Release build has zero warnings/errors; the full serial suite passes 1,483/1,486, zero errors/failures/not-run and three separately documented enclosing-Platform location skips, in 814.266 seconds. Every matrix-covering test and new regression ran and passed; 157 targeted cases and all five final Platform kit cases also pass. Both final real-Parties formats preserve status/all 6,098 tracked hashes, with workspace/dependency audits passing and expected incomplete-enrollment exit 1.

The coordinator read the complete post-review correction diff and checked source/artifact hashes before and after the local commit. Platform restoration commit `f97065cc31c2bdc1afd11c515298cc8f1a51380b` records the Builds gitlink/checkout that matches published `v4.35.1` / `f8599224457dda99e7c0ae4870147dd51b464feb`; pin/range stay 4.35.1 / `[4.35.1, 5.0.0-0)`. Preserve **in-review**, sprint **review**, and the unchecked final publication/pin task: the retained owner rollback still prohibits a new release under the earlier approval. Human SM-2 and other module enrollment/retirement remain owner-led. See [final pass-4 evidence](../../../../implementation-artifacts/evidence/1-13/pass-4/README.md).

The generic workflow’s automatic done status is not applied because the frozen publication gate remains unmet.

Pass-5 review patches — 2026-10-21: decision P5-D1B accepts the owner's `/pushall` push of Builds `main` `359fee2`, superseding the earlier retained rollback, and routes the story to a release of `main`. Seven of the eight pass-5 patches are done; the release/pin patch waits for the owner's "I approve".
- Builds local commit `154010b7640ba1da23e918f26bbad9917e4767ea` on scratch branch `fix/domain-enrollment-pass-5` (built on `359fee2`, not pushed) contains three changes:
  - the quoted `-property:`/`/property:` and `;`-list override matcher
  - `Path.Join` and joined `../../../../` sibling segments
  - regression rows for padded/multi-line build paths and the pass-4 syntax forms, plus `validate --adoption` in the README
- Verification:
  - Release build: zero warnings/errors. Focused classes: 468/468.
  - Five targeted mutations make exactly the 12 new rows fail.
  - The full serial suite passes 1,515 total / 1,512 passed, with zero failures and three documented location skips (693.262 s).
  - Read-only real-module JSON runs on nine checkouts give rows identical to `359fee2`, with Git status unchanged.
- Platform: guide §4 now lists the 4.35.1 `StoreName` and YAML `Null` false failures and states the candidate bounds exactly. The evidence README now opens with a current-state table and the next-step procedure, and superseded sections are labeled historical.
- Raw outputs are in `../../../../implementation-artifacts/evidence/1-13/pass-5/`.
- Story status stays **in-review** (sprint **review**), following the earlier passes' convention, until the gated release, pin, gitlink move and fresh acceptance complete. Concurrent Platform custody/secrets project/spec edits and EventStore work observed at handoff are preserved and excluded from the Story 1.13 commit.

Release and acceptance — 2026-10-22: the release/pin patch and the final Tasks item are done, so all eight pass-5 patches are complete.
- Builds: pass-5 commit `154010b` was rebased unchanged as `558122e` and squash-merged through [PR #129](https://github.com/Hexalith/Hexalith.Builds/pull/129) as `abcb1f3` after every required check passed. Released `main` `4248b8c` also contains other sessions' EventStore `3.126.1`, Tenants `5.10.0` and fixture commits. Exact-source CI 39736790198 passed. After the owner's "i approve" and production-gate approval, release run 39741376261 published `4.35.2`; tag `v4.35.2` resolves to `4248b8c`.
- Platform: pin `4.35.2` with `rollForward: false`, range `[4.35.2, 5.0.0-0)`. The Builds gitlink is `4248b8c` (`/pushall` commit `10c50af` moved it before the pin). `README.md` and guide §2/§4 describe the released behavior, and the 4.35.1/pending paragraphs are removed.
- Acceptance:
  - Four fresh NuGet-only human/JSON success/failure commands passed with Git state and file hashes unchanged. The restored package SHA-256 equals the published one.
  - Four read-only real-Parties commands passed. At pass-4-accepted `63cd1279`, `workspace` and `dependency-selectors` pass. At current gitlink `9cfeb6c6`, `4.35.2` correctly fails `dependency-selectors` on `Directory.Packages.props`: Parties commit `a8e52fdc` added sibling/ancestor catalog fallbacks, deferred to the Parties owner.
  - Normal Platform build: zero warnings/errors. `DomainEnrollmentKitTests`: 5/5 passed.
  - Runtime inputs: only the package catalog changes (EventStore `3.126.1`, Tenants `5.10.0`, Parties `1.5.1`).
- The `real-module-compare.py.txt` `[:0]` truncation logged by another review affects only an informational field. A recheck at the compared Parties commit confirms the pass-5 claim.
- Identities: `../../../../implementation-artifacts/evidence/1-13/pass-5/release/accepted-identities.json`. Human SM-2 and hosting retirement remain owner-led gates (Story 3.11). Story status: **done**.

## v6 story contract

As a Tenants, Folders or Projects owner,
I want a template, a guide and a validation command for adopting Platform,
So that my team adopts on its own schedule and Platform verifies the result consistently.

**Repo:** Hexalith.Platform · **Covers:** AR-8, AR-49, AR-50 (hosting inventory)

**Acceptance Criteria:**

**Given** the kit
**When** a module owner follows it
**Then** it covers:
- adding direct `references/` entries;
- writing the declaration from the template;
- pinning the accepted tool;
- removing sibling, nested and package-fallback helpers and file-existence selectors;
- binding component names through configuration keys;
- using declarative subscriptions

**Given** a module workspace
**When** `hexalith-module` validates it
**Then** each adoption requirement is reported as pass or fail, with the file and reason

**Given** a completed adoption
**When** Platform verifies it
**Then** a checklist records the SM-2 demonstration: a breakpoint and an edit in the active checkout, and direct-only initialization
**And** that record feeds the SM-2 evidence story in Epic 3

**Given** the module's AppHost, Aspire and ServiceDefaults projects
**When** they are recorded with the kit's hosting-inventory template
**Then** each is marked frozen, with a retirement plan that follows the Migration and coexistence rules
