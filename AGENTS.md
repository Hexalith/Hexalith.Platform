<!-- bmad:context -->
<!-- Verified 2026-11-29 against 7ff568d4. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## hexalith-platform

Platform-owned Aspire composition root, operational-policy host, and EXT-HOST-1 delivery target for Hexalith modules. Built on .NET 11 / Aspire 17 with C# services, Python engineering verifiers, Node source-release tooling, and isolated infrastructure providers (Java/Maven Keycloak SPIs, Dapr pluggable component, Go transport fixture). Architecture and specs live in `_bmad-output/planning-artifacts/architecture/` and `_bmad-output/specs/`; operational guides and contracts live in `docs/` and `docs/contracts/`.

## Policy

- Never implement domain behavior or a second orchestration framework here; keep domain logic in owner modules under `references/*` and wire composition only in Platform.
- Never initialize nested submodules (`git submodule update --init --recursive`); initialize direct `references/*` submodules only (`git -c submodule.recurse=false submodule update --init`), because `HXW003` refuses nested submodules.
- Never edit or delete existing entries in `eng/module-intake.json`; append new intake records only, enforced by `eng/module_intake.py --check`.
- Never hand-edit `eng/builds-tool.lock.json`, `eng/owner-packages.lock.json`, `eng/current-tuple-source.json`, or `infrastructure/keycloak-local-realm/platform-*.jar`; regenerate them with their scripts in `eng/` and `infrastructure/keycloak-local-realm/build-policy.sh`.
- Never add, remove, or modify extra files inside `eng/ext-secrets-1/local-transport/`, and never run `go build`, `go test`, or `go mod tidy` in-place there; `seal_build.py` and `audit_local_transport.py` enforce a closed file inventory, so build and test via `eng/ext-secrets-1/local-transport/build.py` into a fresh external `--output` directory.
- Never reference `infrastructure/Hexalith.Platform.Custody.Dapr` or move its AWS/gRPC pins into root `Directory.Packages.props`; keep provider SDKs isolated under `infrastructure/` and talk to custody only through Dapr bindings.
- Never equate local builds, unit tests, or component checks with candidate or runtime acceptance; exact-source CI qualification under `docs/contracts/candidate-and-attachment-policy-v1.md` is required.
- Never commit real credentials, tokens, grants, or local mTLS certificates inside the checkout; point `Dapr:Mtls:CertificateDirectory` outside the repo.

## Where things are

- Editing `apphost.cs`, `PlatformAppModel`, or Dapr/Aspire wiring: read `docs/platform-apphost-form.md` and `src/Hexalith.Platform.Composition/`.
- Bumping `references/*` gitlinks, Builds pins, or owner package versions: follow `eng/tuple-source-preparation.md` and `docs/package-catalog-qualification.md`.
- Enrolling a domain module or changing `module/hexalith.module-manifest.v2.json`: read `docs/domain-module-enrollment.md`.
- Touching Works preview topology or `eng/verify-works-host.sh`: read `docs/works-host-parity.md`.
- Touching Agents composition (`Platform:Agents:Enabled`) or `eng/verify-agents-host.sh`: read `docs/ext-host-1-agents-composition.md`.
- Touching Keycloak workload-binding SPI, run-owned enrollment, or local realm JARs: read `docs/security/workload-binding-enrollment.md` and `infrastructure/keycloak-workload-binding/`.
- Touching custody/protection/secrets architecture: read `_bmad-output/planning-artifacts/architecture/architecture-ext-protection-1-custody-2026-10-18/ARCHITECTURE-SPINE.md` and `deploy/erasure-root/` (prepared-only manifests; never apply directly).

## Running and verifying

- Use the tool versions declared in manifests: .NET SDK `11.0.100` (`global.json`), Aspire CLI `17.0.0` exact (`aspire.config.json`; any other version fails with `HXR015`), `hexalith-module` `6.11.0` (`.config/dotnet-tools.json`), Node `>=24.10` (`package.json`), Java 21 / Keycloak `26.6.4` in `infrastructure/keycloak-*`, `uv` + Python `>=3.11` in `eng/recovery-contract/`.
- Filter xUnit v3 tests with Microsoft.Testing.Platform syntax, not VSTest `--filter`: `dotnet test --project tests/<Proj>/<Proj>.csproj -- --filter-class <Class> --filter-method <Method>` (or run `dotnet <path/to/Proj.Tests.dll> -class <Class>`).
- Build `apphost.cs` with `-p:TreatWarningsAsErrors=true`, not `-warnaserror`; validate its pins against Builds and AD-9 with `python3 eng/verify-platform-pins.py`.
- Run `eng/run_tuple_ci.py` locally with `--audit-only --suite current --evidence <new-nonexistent-dir>`; full Release execution refuses outside GitHub Actions.
- Run targeted test projects directly when editing `Protection`, `Secrets.*`, `Works`, `Custody.Component`, or `OwnerServices`; `tuple-ci.yml` builds them but does not execute those eight test suites.
- Run `tests/catalog-builder/verify_sdk_gates.py`, `verify_catalog_builder.py`, and `verify_owner_package_lock_reader.py` whenever editing `src/Hexalith.Platform.CatalogBuilder/` or owner package versions; `Hexalith.Platform.slnx` excludes `CatalogBuilder`.
- In `eng/recovery-contract/`: run `uv run --locked --project eng/recovery-contract python -m unittest discover -s eng/recovery-contract -p 'test_*.py'`; plain `python3` fails closed with `date-time-validator-unavailable`.
- In `eng/ext-secrets-1/local-transport/`: run offline Python checks with `python3 -B -m unittest discover -s eng/ext-secrets-1 -p test_audit_local_transport.py -v` (or `pwsh -NoProfile -File eng/verify-ext-secrets-1.ps1 -Mode Local`).
- In `infrastructure/Hexalith.Platform.Custody.Dapr*`: never run `dotnet test` (it is a standalone `Exe` runner) and always pass `--artifacts-path <external-dir> -p:NuGetLockFilePath='<external-dir>/locks/$(MSBuildProjectName).lock.json'` when overriding source props so committed `packages.lock.json` stays clean; execute the built `Hexalith.Platform.Custody.Dapr.Tests.dll` directly.
- In `infrastructure/keycloak-workload-binding/`: run `mvn -B -ntp package` before any Python script, run Python with unoptimized `python3 -B` (Linux only; `test_run_owned` requires live Docker and `sudo setpriv` for UID 1000), and run `./infrastructure/keycloak-local-realm/build-policy.sh` after any Java change so the committed JARs embedded by `Hexalith.Platform.Composition` stay in sync.

## Conventions that differ from defaults

- Keep `src/Hexalith.Platform.CatalogBuilder`, `tests/Hexalith.Platform.TestExtension.Qualification.Tests`, and `infrastructure/Hexalith.Platform.Custody.Dapr*` out of `Hexalith.Platform.slnx`; they are built and qualified separately by design.
- Pass owner manifests (`references/*/module/hexalith.module-manifest.v2.json`) to `hexalith-module`, never `src/Hexalith.Platform.Composition/Declarations/*.json` (`HXP003`/`HXP020`).
- Never use `DistributedApplicationTestingBuilder<Projects.AppHost>` (file-based `apphost.cs` generates no `Projects` type); test `PlatformAppModel` in-process and smoke-test `apphost.cs` separately.
- Never hardcode Dapr component names, `[Topic]`, `WithTopic`, or `/dapr/subscribe` discovery in Platform compositions; use declarative subscriptions and config-injected logical roles.
- Use xUnit v3, Shouldly, and NSubstitute in C# tests (never FluentAssertions); keep new C# types file-scoped and `sealed` or `record` by default.
- Never interpolate credentials, tokens, grants, or untrusted payload values into error messages in `infrastructure/keycloak-*` or `eng/recovery-contract/`; return constant refusal codes only.

## Known pitfalls

- Debug builds set `UseHexalithProjectReferences=true` and silently prefer sibling `../Hexalith.{Builds,EventStore,Tenants,Memories}` checkouts over `references/Hexalith.*` (while CI builds `Release` against the pinned published Builds tool); verify against `references/*` or Release packages so local sibling APIs do not break CI (observed: `CS1061` on `PreparedNativeBuild` in `tuple-ci.yml`).
- Regenerate tuple locks in exact commit order after bumping Builds or owner gitlinks: commit the gitlink/pin update first, run `python3 eng/builds_tool_lock.py` (if Builds bumped), run `python3 eng/owner_packages_lock.py` (reads `HEAD`, also syncs `Declarations/provenance.json`), then regenerate `eng/current-tuple-source.json` via `python3 -B eng/prepare_tuple_sources.py binding --source "$(git write-tree)" > eng/current-tuple-source.json`; skipping or reordering repeatedly fails `resolve-sources` and `tuple` in CI.
- Adding, removing, or renaming tests in classes tracked by `eng/tuple-ci-{current,base,extension}-suites.json` fails `tuple-ci.yml` unless you also update the class `requiredCount` and `REQUIRED_TOTALS` in `eng/run_tuple_ci.py` (zero skips allowed).
- Bumping owner package versions (EventStore, Tenants, Memories) changes private route counts asserted by `tests/catalog-builder/verify_owner_package_lock_reader.py` and `Composition.Tests`; run the catalog-builder verifier before pushing (repeatedly broke `catalog-builder.yml`).
- Keep LF line endings on `src/Hexalith.Platform.EventStoreHost/Hexalith.Platform.EventStoreHost.csproj`; fixture qualification hashes its raw bytes.

<!-- /bmad:context -->
