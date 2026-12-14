---
status: built
deferred_work_line: 1507
source_spec: _bmad-output/implementation-artifacts/spec-5-4-ext-secrets-1-ext-host-1-shared-delivery.md
date: 2026-12-14
---

# Build Plan: Require Uniform Identity Store Across Custody Manifest Targets (DW L1507)

## Problem
`AuthorityEnrollmentV1` carries a single `StoreTarget` representing the identity store enrolled for the request, whereas `CustodyOriginalManifest` contains a list of `CustodyKeyObjectIdentity` targets, each with its own `StoreTarget`. In `src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs`, `CustodyBindingDaprCall.Build` passed `manifest.Targets[0].StoreTarget` directly into `Envelope(...)` without checking that `StoreTarget` is valid (`CustodyBindingContract.Text`) or that every target in `manifest.Targets` shares the exact same ordinal `StoreTarget`. A multi-target manifest spanning multiple identity stores (or containing a blank/invalid store target) was therefore signed, bound in `PrivateCustodyBindingAuthority`, and stamped with only the first target's `StoreTarget`. Similarly, `CustodyComponentStore.ValidManifest` in `src/Hexalith.Platform.Custody.Component/CustodyComponentStore.cs` verified a uniform `TenantId` across targets but did not verify a uniform `StoreTarget`.

## Changes
1. **`src/Hexalith.Platform.Secrets.Runtime/CustodyBindingDaprCall.cs`**:
   - In `CustodyBindingDaprCall.Build`, before computing/signing the capability or binding the request, require `manifest.Targets` to be non-empty with no null elements, validate `storeTarget = manifestTargets[0].StoreTarget` with `CustodyBindingContract.Text(storeTarget)`, and verify every target satisfies `StringComparer.Ordinal.Equals(target.StoreTarget, storeTarget)`; return `null` without calling `authority.Sign(...)` or `Stamp(...)`/`BindRequest(...)` on any violation.
   - Pass the validated uniform `storeTarget` to `Envelope(...)` and add `!CustodyBindingContract.Text(storeTarget)` as a guard inside `Envelope(...)`.
2. **`src/Hexalith.Platform.Custody.Component/CustodyComponentStore.cs`**:
   - In `CustodyComponentStore.ValidManifest`, require `targets[0]` and every entry to be non-null and enforce ordinal `StoreTarget` uniformity (`StringComparer.Ordinal.Equals(identity.StoreTarget, storeTarget)`) alongside ordinal `TenantId` uniformity.
3. **`tests/Hexalith.Platform.Secrets.Runtime.Tests/CustodyKeyLifecycleBindingTests.cs`**:
   - Added `ManifestBuildRefusesMixedOrInvalidStoreTarget_WithoutSigningOrBinding` (`[Theory]` for `destroy-manifest` and `lookup-original`) verifying 2-target mixed store, 3-target mixed store, ordinal case-only mismatch (`"store-a"` vs `"Store-a"`), empty/whitespace/oversized `StoreTarget`, and later blank `StoreTarget` all return `null` from `CustodyBindingDaprCall.Build` with zero entries in `PrivateCustodyBindingAuthority._originals` and `_boundRequests` and `authority.AuthorizesExact(...) == false`.
   - Added `ManifestBuildAcceptsMultiTargetManifestWithUniformStoreTarget` (`[Theory]` for `destroy-manifest` and `lookup-original`) verifying that a 3-target manifest sharing `"store-shared-1"` builds, signs, binds, records `Envelope.Enrollment.StoreTarget == "store-shared-1"`, validates/encodes cleanly, and passes `PrivateCustodyBindingCurrentAuthority.AuthorizeAsync`.
4. **`tests/Hexalith.Platform.Custody.Component.Tests/CustodyComponentMatrixTests.cs`**:
   - Added `MixedStoreTargetManifestConflictsAndDestroysNone` verifying `CustodyComponentStore.Consume` returns `Conflict` with `0` physical cuts and leaves all keys decryptable for both cross-store (`"store-1"` + `"store-2"`) and ordinal case-only (`"store-1"` + `"Store-1"`) manifests.

## Verification
- Verified `CustodyKeyLifecycleBindingTests` and `CustodyComponentMatrixTests` are not tracked in `eng/tuple-ci-*-suites.json`.
- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj`: succeeded with 0 warnings and 0 errors.
- `dotnet build -c Release -p:TreatWarningsAsErrors=true tests/Hexalith.Platform.Custody.Component.Tests/Hexalith.Platform.Custody.Component.Tests.csproj`: succeeded with 0 warnings and 0 errors.
- `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.CustodyKeyLifecycleBindingTests`: 14/14 passed (0 failed, 0 skipped).
- `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.PrivateReplayCredentialBindingTests`: 2/2 passed (0 failed, 0 skipped).
- `dotnet test -c Debug --project tests/Hexalith.Platform.Secrets.Runtime.Tests/Hexalith.Platform.Secrets.Runtime.Tests.csproj -- --filter-class Hexalith.Platform.Secrets.Runtime.Tests.CustodyKeyLifecycleBindingTests`: 14/14 passed (0 failed, 0 skipped).
- `dotnet test -c Release --no-build --project tests/Hexalith.Platform.Custody.Component.Tests/Hexalith.Platform.Custody.Component.Tests.csproj`: 9/9 passed (0 failed, 0 skipped).
- `dotnet test -c Release --project tests/Hexalith.Platform.Protection.Tests/Hexalith.Platform.Protection.Tests.csproj -- --filter-class Hexalith.Platform.Protection.Tests.AtomicDeletionManifestBindingTests`: 4/4 passed (0 failed, 0 skipped).
- Full Release `Secrets.Runtime.Tests` (`dotnet tests/Hexalith.Platform.Secrets.Runtime.Tests/bin/Release/net11.0/Hexalith.Platform.Secrets.Runtime.Tests.dll -maxThreads 4 -nologo`): 894/894 passed (0 errors, 0 failed, 0 skipped).
