---
status: built
deferred_work_line: 1503
source_spec: _bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-ext-host-1-shared-delivery.md
date: 2026-12-14
---

# Build Plan: Refuse Custody Manifest Targets Outside Authority Tenant Before Signing (DW L1503)

## Problem
In `src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs`, `CustodyBindingDaprCall.Build` only checked `targets[0].TenantId` against `authority.TenantId` (indirectly via `authority.Sign(capability)` and `Envelope(...)`), while placing the full `targets` array on `DeletionBatchConsumptionRequest`. For a sorted multi-target manifest whose first target matched `authority.TenantId` and a later target belonged to another tenant (for example `tenant-a` followed by `tenant-b`), `Build` called `authority.Sign(capability)` (mutating `PrivateCustodyBindingAuthority._originals`), built the envelope, and bound the request in `PrivateCustodyBindingAuthority._boundRequests` before `CustodyBindingContract.ValidManifest` ever ran. In addition, `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync` verified only `exact.Envelope.TenantId` and `manifest.Original.Capability` without checking that every target in `manifest.Original.Targets` belonged to `authority.TenantId`.

## Changes
1. **`src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs`**:
   - In `CustodyBindingDaprCall.Build`, check `authority is null` up front and verify every entry in `targets` satisfies `StringComparer.Ordinal.Equals(target.TenantId, authority.TenantId)` before computing/signing the capability or binding the request; return `null` without calling `authority.Sign(...)` or `authority.BindRequest(...)` if any target belongs to another tenant.
   - Use the verified `authority.TenantId` consistently when constructing `capability`, `manifestProof`, and `manifestEnvelope` (leaving `manifest.Targets[0].StoreTarget` untouched for separate deferred-work ledger line 1507).
   - In `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync`, add a matching defense-in-depth check requiring `manifest.Original.Targets` to be non-empty with every target's `TenantId` ordinal-equal to `authority.TenantId` before verifying the detached JWS.
2. **`tests/Hexalith.Platform.Secrets.Runtime.Tests/CustodyKeyLifecycleBindingTests.cs`**:
   - Added `ManifestBuildRefusesLaterTargetOutsideAuthorityTenant_WithoutSigningOrBinding` (`[Theory]` for `destroy-manifest` and `lookup-original`) verifying that 2-target (`tenant-a`, `tenant-b`), 3-target (`tenant-a`, `tenant-a`, `tenant-c`), and ordinal-case-mismatch (`tenant-A`, `tenant-a`) manifests return `null` from `CustodyBindingDaprCall.Build`, record zero entries in `PrivateCustodyBindingAuthority._originals` and `_boundRequests`, and return `false` from `authority.AuthorizesExact(...)`.
   - Added `ManifestBuildAcceptsMultiTargetManifestWithinAuthorityTenant_AndAuthorizeRejectsCrossTenantTarget` (`[Theory]` for `destroy-manifest` and `lookup-original`) verifying that valid multi-target manifests where all targets match `authority.TenantId` build, sign, bind, pass `CustodyBindingContract.Validate` / `Encode`, and pass `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync`, while tampering a later target's `TenantId` fails both `CustodyBindingContract.Validate` and `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync`.

## Verification
- Verified `CustodyKeyLifecycleBindingTests` is not tracked in `eng/tuple-ci-*-suites.json`.
- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj`: succeeded with 0 warnings and 0 errors.
- `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.CustodyKeyLifecycleBindingTests`: 10/10 passed (0 failed, 0 skipped).
- `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.PrivateReplayCredentialBindingTests`: 2/2 passed (0 failed, 0 skipped).
- `dotnet test -c Debug --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.CustodyKeyLifecycleBindingTests`: 10/10 passed (0 failed, 0 skipped).
- `dotnet test -c Debug --no-build --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.PrivateReplayCredentialBindingTests`: 2/2 passed (0 failed, 0 skipped).
- Full Release suite (`dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Release/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxThreads 4 -nologo`): 890/890 passed (0 errors, 0 failed, 0 skipped).
