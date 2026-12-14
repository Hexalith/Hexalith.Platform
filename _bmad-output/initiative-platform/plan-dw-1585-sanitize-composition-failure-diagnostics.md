---
title: 'Sanitize local composition failure diagnostics and purge generated credentials'
type: bugfix
status: built
deferred_work_line: 1585
source_spec: '_bmad-output/implementation-artifacts/spec-4-5-qualify-the-aspire-to-helm-export-with-the-reference-composition.md'
date: '2026-12-14'
baseline_revision: 'd673222f25c402cf3c265eeef7576d752f1e834d'
---

## Problem

Deferred-work ledger item L1585 (R4-BH-10): When local composition or startup fails, `PlatformAppModel` (as well as `PlatformDaprEndpointSubscriber` and `PlatformGatewayStartup`) writes raw `failure.Message` to `composition-failure.txt` via `PlatformCompositionWorkspace.MarkFailed`, and `PlatformCompositionWorkspace.Dispose()` skips cleanup of the entire marked directory whenever `composition-failure.txt` is present. As a result, failed local workspaces retain generated credential material (`secrets.json` containing the ECDSA clock private key and marker key, `dapr-credentials-*` Sentry issuer private keys, `retention/` TLS keys/passwords/`pgpass`/`init.sql`, and rendered Dapr YAML files), external owned mTLS certificate directories can leak if composition or `BeforeStart` fails before hosted-service disposal, and unsanitized exception text can persist secrets into `composition-failure.txt`.

## Changes

- `src/Hexalith.Platform.Composition/PlatformCompositionWorkspace.cs`
  - Added `SanitizeFailureMessage(string? message, IEnumerable<string>? secrets = null)` with compiled timeout-bounded regexes to redact exact runtime secrets, PEM blocks/footers, URL embedded userinfo, query-string credentials, CLI sensitive flags, key/value/JSON/connection-string secrets, SQL `PASSWORD` literals, HTTP auth schemes (`Bearer`/`Basic`/`Digest`), JWTs, padded Base64 keys, and standalone hex/opaque credentials while preserving benign composition diagnostics (such as file paths and hyphenated status codes like `cutover-operator-token-unavailable;operator=platform-operator`), normalizing newlines, and bounding length to 4096 characters (idempotent).
  - Updated `MarkFailed(string workspace, string? message, IEnumerable<string>? secrets = null)` to refuse symlinked/missing workspaces, write the sanitized diagnostic to `composition-failure.txt` with `0600` Unix permissions, and purge all non-diagnostic files and subdirectories in `finally` (clearing read-only attributes and deleting symlinks without traversing targets) even if writing the marker fails or `Dispose()` never runs.
  - Updated `Dispose()` so marked workspaces re-sanitize `composition-failure.txt` and purge all non-diagnostic entries (including late-flushed mTLS credentials), while unmarked workspaces are still deleted completely.
  - Added `ExtractSensitiveValues`, `IsSensitiveSettingName`, and `TryDeleteOwnedDirectory` helpers for scrubbing server/run secrets and cleaning up external owned certificate directories without touching the protected diagnostic workspace.
- `src/Hexalith.Platform.Composition/PlatformAppModel.cs`
  - Collected generated runtime secrets (`RunnerSigningKey`, sensitive server environment bindings, `access-telemetry-clock-key`, `access-telemetry-marker-key`) and tracked external `Dapr:Mtls:CertificateDirectory` children so the `Compose` catch block passes generated secrets to `MarkFailed` and purges external owned certificate directories on failure.
- `src/Hexalith.Platform.Composition/PlatformDaprEndpointSubscriber.cs`
  - Passed sensitive server environment values to `MarkFailed` and purged owned `certificateDirectory` on `BeforeStartEvent` failure.
- `src/Hexalith.Platform.Composition/PlatformGatewayStartup.cs`
  - Passed the symmetric signing key (when configured) to `MarkFailed` on cutover failure.
- `src/Hexalith.Platform.Composition/WorksPreviewModel.cs`
  - Updated the inline comment on default workspace credentials to reflect purging on failure/disposal.
- `tests/Hexalith.Platform.Composition.Tests/PlatformCompositionWorkspaceFailureDiagnosticsTests.cs`
  - Added 12 xUnit v3 + Shouldly test cases in a new untracked test class covering credential/secret redaction, idempotency, benign diagnostic preservation, length bounding, immediate and disposal-time credential/subdirectory/read-only/symlink purging, clean non-failed disposal, end-to-end `PlatformAppModel.Compose` failure after `secrets.json` creation, end-to-end `BeforeStart` failure with external `Dapr:Mtls:CertificateDirectory`, and `PlatformDaprEndpointSubscriber` failure cleanup.
- `tests/Hexalith.Platform.Composition.Tests/PlatformDaprToolchainTests.cs`
  - Updated `MissingSelectedNativeRuntimeRefusesStartupAndPreservesOwnedDiagnosticsAsync` to assert that `composition-failure.txt` is retained while `secrets.json` and rendered config files are purged.
- `tests/Hexalith.Platform.Works.Tests/WorksPreviewModelTests.cs`
  - Updated `WorksPreviewDisposalPurgesDefaultCredentialsWhileRetainingFailedWorkspaceDiagnosticsAsync` (4 theory cases) to assert that generated mTLS `issuer.key` credentials are always purged on disposal even when startup fails, while sanitized `composition-failure.txt` is retained.
- `_bmad-output/initiative-platform/deferred-work.md`
  - Marked L1585 (`Retain sanitized local composition failure diagnostics without retaining generated credential material.`) `status: done 2026-12-14`.

## Verification

- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj` (0 errors)
- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Works.Tests/Hexalith.Platform.Works.Tests.csproj` (0 errors)
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.PlatformCompositionWorkspaceFailureDiagnosticsTests` -> 12 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.WriterProtocolStartupTests -class Hexalith.Platform.Composition.Tests.PlatformDaprDiagnosticsTests` -> 14 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -method Hexalith.Platform.Composition.Tests.PlatformCompleteEnvironmentTests.StartupExpiryOrFailureRetainsDiagnosticsAndCleansUpByExactRunIdentityAsync -method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.EndpointSubscriberRetainsDiagnosticsForAnyStartupFailureAsync -method Hexalith.Platform.Composition.Tests.PlatformAppModelTests.FailureMarkerWriteNeverReplacesTheCompositionFailure` -> 3 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.PlatformAmbientDaprPreflightTests` -> 29 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Composition.Tests/bin/Release/net11.0/Hexalith.Platform.Composition.Tests.dll -class Hexalith.Platform.Composition.Tests.AgentsComposedHostWiringTests` -> 4 passed, 0 failed, 0 skipped
- `dotnet tests/Hexalith.Platform.Works.Tests/bin/Release/net11.0/Hexalith.Platform.Works.Tests.dll -method Hexalith.Platform.Works.Tests.WorksPreviewModelTests.WorksPreviewDisposalPurgesDefaultCredentialsWhileRetainingFailedWorkspaceDiagnosticsAsync` -> 4 passed, 0 failed, 0 skipped
- `PYTHONPATH=eng python3 -B -m unittest eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py -v` -> 12 tests OK
- `python3 -B eng/verify-platform-pins.py` -> OK
