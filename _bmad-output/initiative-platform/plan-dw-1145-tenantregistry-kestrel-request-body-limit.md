---
status: built
deferred_work_line: 1145
finding_id: R5-B5
source_spec: _bmad-output/implementation-artifacts/spec-1-8-run-and-debug-with-readiness-aware-startup-and-useful-diagnostics.md
date: 2026-12-13
---

# Build Plan: Configure TenantRegistry Host Kestrel Request-Body Limit Before Startup (DW L1145 / R5-B5)

## Problem
`src/Hexalith.Platform.TenantRegistry.Host/Program.cs` attempted to install the promised 1 MiB (`1_048_576` bytes) global request body size limit inside an `app.Lifetime.ApplicationStarted` callback by calling `app.Services.GetService<KestrelServerOptions>()`. Because ASP.NET Core exposes Kestrel options through `IOptions<KestrelServerOptions>` rather than a direct `KestrelServerOptions` service registration, the call returned `null` and silently left Kestrel's default 30 MB limit active. Additionally, `AddEventStore()` registers `GlobalExceptionHandler` under `app.UseExceptionHandler()`, which converts unhandled `BadHttpRequestException` (HTTP 413) exceptions thrown during body reads into HTTP 500 unless intercepted cleanly.

## Changes
1. **`src/Hexalith.Platform.TenantRegistry.Host/Program.cs`** and **`src/Hexalith.Platform.TenantRegistry.Host/Hexalith.Platform.TenantRegistry.Host.csproj`**:
   - Configure `builder.WebHost.ConfigureKestrel(options => options.Limits.MaxRequestBodySize = 1_048_576);` immediately after `WebApplication.CreateBuilder(args)` and before `builder.Build()`.
   - Add a `BadHttpRequestException` guard middleware immediately after `app.UseExceptionHandler()` (matching `src/Hexalith.Platform.EventStoreHost/Program.cs`) so Kestrel's 413 body-limit exceptions return HTTP `413 Payload Too Large` instead of falling through to `GlobalExceptionHandler` as HTTP 500.
   - Remove the broken `app.Lifetime.ApplicationStarted.Register(...)` callback and the unused `Microsoft.AspNetCore.Server.Kestrel.Core` using directive.
   - Align host startup with `Hexalith.EventStore.Gateway` 6.0.0's mandatory HTTP host security validator (`app.UseRouting()`, `app.UseEventStoreHttpHostSecurity()`, `RequireAuthorization(EventStoreHttpHostSecurityExtensions.HumanPolicy)` on OpenAPI/Swagger/SignalR, `RequireEventStoreChannel()` on `/dapr/subscribe` and `/actors/...` with `EventStoreActorCallbackEndpointMetadata.Instance` and `RequestSizeLimitAttribute(30_000_000)` matching `EventStoreHost`), replace `ProjectionNotificationTopicAttribute.Bind(...)` with the source-and-package-compatible `ITopicMetadata`/`TopicAttribute` binding, and align `Hexalith.Platform.TenantRegistry.Host.csproj` to switch `Hexalith.EventStore.Gateway` on `UseHexalithProjectReferences` (matching `Hexalith.Platform.Identity.csproj`) so Debug source builds and Release package builds remain consistent.
2. **`tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj`** and **`tests/Hexalith.Platform.Secrets.Inventory.Tests/TenantRegistryHostRequestLimitTests.cs`**:
   - Reference `Hexalith.Platform.TenantRegistry.Host` via `Aliases="tenantregistryhost"` and add `Microsoft.AspNetCore.Mvc.Testing` (no new `.csproj`, preserving the closed `PLATFORM_CONSUMERS` inventory).
   - Add deterministic offline tests (`TenantRegistryHostRequestLimitTests` + `TenantRegistryBodyLimitProbeController`) verifying:
     - `IOptions<KestrelServerOptions>.Value.Limits.MaxRequestBodySize == 1_048_576L` (and raw `GetService<KestrelServerOptions>()` is `null`).
     - Real Kestrel loopback (`127.0.0.1:0`) HTTP requests in `Production`: small body (`"{}"`) and exact 1 MiB body (`1_048_576` bytes) return `200 OK`, while over-limit `Content-Length` (`1_048_577` bytes) and chunked (`1_048_577` bytes) requests return HTTP `413 Payload Too Large`, and protected Dapr actor callback endpoints retain the bounded `30_000_000` envelope limit.
3. **`eng/verify-ext-secrets-1.ps1`** and **`eng/ext-secrets-1/test_local_secrets_gate.py`**:
   - Register `Hexalith.Platform.Secrets.Inventory.Tests.TenantRegistryHostRequestLimitTests` in the local secrets inventory verification class list so the local gate enforces execution of the new tests.

## Verification
- `dotnet build src/Hexalith.Platform.TenantRegistry.Host/Hexalith.Platform.TenantRegistry.Host.csproj -p:TreatWarningsAsErrors=true` (Debug and Release with `-p:UseHexalithProjectReferences=false`)
- `dotnet test --project tests/Hexalith.Platform.Secrets.Inventory.Tests/Hexalith.Platform.Secrets.Inventory.Tests.csproj -p:TreatWarningsAsErrors=true` (Debug and Release with `-p:UseHexalithProjectReferences=false`)
- `PYTHONPATH=eng python3 -B -m unittest eng/test_current_catalog_view.py eng/test_host_builds_resolution.py`
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p 'test_*.py' -v`
