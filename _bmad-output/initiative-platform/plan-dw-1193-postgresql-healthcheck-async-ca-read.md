---
status: built
deferred_work_line: 1193
source_spec: _bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-runtime-delivery.md
date: 2026-12-14
---

# Build Plan: Load PostgreSQL Readiness CA Asynchronously Under Timeout and Return Unhealthy on Access Errors (DW L1193)

## Problem
`PlatformPostgresqlHealthCheck.CheckHealthAsync` loaded the run CA file synchronously via `File.ReadAllText(authorityPath)` without passing the linked 5-second `bound.Token`, so a stalled or blocking filesystem read could exceed the readiness timeout and ignore cancellation. In addition, its `Unhealthy` exception filter caught `IOException`, `SocketException`, `AuthenticationException`, and `CryptographicException` but omitted `UnauthorizedAccessException` (as well as `SecurityException`, `NotSupportedException`, `ArgumentException`, and `FormatException`), allowing unreadable or malformed CA paths/content to throw unhandled exceptions instead of returning `HealthCheckResult.Unhealthy`.

## Changes
1. **`src/Hexalith.Platform.Composition/PlatformPostgresqlHealthCheck.cs`**:
   - Replaced the synchronous `File.ReadAllText(authorityPath)` call with an asynchronous read bound to `bound.Token` (defaulting to `File.ReadAllTextAsync(path, token)` with `DefaultTimeout = TimeSpan.FromSeconds(5)`), executed before opening the TCP socket so slow or invalid local CA reads never hold a PostgreSQL connection slot.
   - Added an `internal` constructor `(int port, string authorityPath, TimeSpan timeout, Func<string, CancellationToken, Task<string>>? readAuthorityTextAsync = null)` plus `internal` `Timeout` and `AuthorityReader` inspection properties while preserving the existing 2-argument constructor defaults (`5s`, `File.ReadAllTextAsync`).
   - Expanded the `Unhealthy` catch filter to cover `UnauthorizedAccessException`, `SecurityException`, `NotSupportedException`, `ArgumentException` (including `ArgumentNullException` and non-PEM inputs to `X509Certificate2.CreateFromPem`), and `FormatException` alongside `IOException`, `SocketException`, `AuthenticationException`, and `CryptographicException`, while returning the existing constant `"PostgreSQL verify-full readiness failed."` message without leaking paths or exception details.
   - Preserved caller cancellation semantics: when `cancellationToken` is cancelled (including if an I/O exception races with caller cancellation), `OperationCanceledException` propagates; when only the linked timeout expires (`!cancellationToken.IsCancellationRequested`), `CheckHealthAsync` returns `HealthCheckResult.Unhealthy("PostgreSQL verify-full readiness exceeded its 5-second bound.")`.
2. **`tests/Hexalith.Platform.Composition.Tests/PlatformPostgresqlHealthCheckTests.cs`**:
   - Added 25 deterministic, offline xUnit v3 + Shouldly tests covering:
     - Production constructor defaults (`5s` bound, `File.ReadAllTextAsync`).
     - Happy path loopback TLS server verifying the exact 8-byte PostgreSQL SSLRequest, `'S'` reply, and verify-full CA + `127.0.0.1` handshake -> `Healthy`.
     - Server declining TLS (`'N'`) -> `Unhealthy("PostgreSQL TLS is unavailable.")`.
     - Real filesystem `chmod 000` (`UnauthorizedAccessException`), directory-as-path, missing file (`FileNotFoundException`), missing parent directory (`DirectoryNotFoundException`), empty/null paths, injected access/path exceptions (`UnauthorizedAccessException`, `SecurityException`, `NotSupportedException`, `IOException`, `FileNotFoundException`, `DirectoryNotFoundException`, `ArgumentException`, `ArgumentNullException`, `FormatException`), and invalid PEM files (`CryptographicException` / `ArgumentException`) -> `Unhealthy` with constant message and no path/detail leakage.
     - Blocking CA read cancelled by the linked timeout -> `Unhealthy` with timeout description, verifying the linked token (not raw caller token) is passed and cancelled.
     - Caller cancellation during CA read, already-cancelled caller token, and caller cancellation racing with reader `IOException` -> propagates `OperationCanceledException`.
3. **`.gitattributes`**:
   - Registered existing CRLF line endings for `src/Hexalith.Platform.Composition/PlatformPostgresqlHealthCheck.cs` alongside `PlatformRetentionProfile.cs` and `PlatformMappedArtifact.cs` so `git diff --check` stays clean.

## Verification
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -p:TreatWarningsAsErrors=true -- --filter-class Hexalith.Platform.Composition.Tests.PlatformPostgresqlHealthCheckTests` (Debug): 25/25 passed
- `dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release -p:UseHexalithProjectReferences=false -p:TreatWarningsAsErrors=true -- --filter-class Hexalith.Platform.Composition.Tests.PlatformPostgresqlHealthCheckTests` (Release): 25/25 passed
- `PlatformAppModelTests.PostgresqlReadinessRequiresTrustedTlsAndPropagatesCallerCancellationAsync` (Debug & Release): 5/5 passed each
- `PlatformRetentionObservationTests` (Release): 32/32 passed
- `PYTHONPATH=eng python3 -B -m unittest -v eng/test_tuple_collectors.py eng/test_tuple_sdk_suites.py`: 12/12 passed
- `PYTHONPATH=eng python3 -B -m unittest -v eng/test_current_catalog_view.py`: 6/6 `UnifiedCatalogFaultTests` passed (including closed project inventory check); the 2 `UnifiedGitlinkCatalogTests` errored due to pre-existing workspace state where `references/Hexalith.Builds` lacks gitlink object `b29ee6fa6279d52e9b873a539eea546121ec9fc1`
