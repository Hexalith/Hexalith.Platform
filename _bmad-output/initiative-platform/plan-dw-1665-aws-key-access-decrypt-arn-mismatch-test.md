---
title: 'Exercise real AwsKeyAccess rejection of mismatched KMS decrypt response ARN'
type: test
status: built
deferred_work_line: 1665
source_spec: '_bmad-output/implementation-artifacts/spec-2-3-make-local-composition-resources-run-scoped.md'
date: '2026-12-14'
baseline_revision: 'acf4c8d445f31de038707fee0ec1208365fe9adb'
---

## Problem

Deferred-work ledger item L1665 (R4-V1): In `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/AwsKeyAdapterTests.cs`, the `ApiDouble` `substitute = true` flag mutated `DescribeKeyResponse.KeyMetadata.KeyId`, causing `AwsKeyAccess.DecryptAsync` to reject at `DescribeKeyAsync` before `kms.DecryptAsync` was ever called, while `DecryptRequest` unconditionally echoed `KeyId = request.KeyId`. In addition, the hosted provider (`SemanticProvider` / `KeyExchange`) tests used `FakeNative` instead of `AwsKeyAccess`. Consequently, removing the `DecryptResponse.KeyId` validation in `AwsKeyAccess.cs` still passed the entire test suite. Also, a null `DecryptResponse.Plaintext` in `AwsKeyAccess.DecryptAsync` could throw `NullReferenceException` (including from the `finally` block masking `AuthorityUnavailableException`).

## Changes

- `infrastructure/Hexalith.Platform.Custody.Dapr/AwsKeyAccess.cs`
  - Guarded `DecryptAsync` against null `decrypted` / `decrypted.Plaintext` (both in the validation check and `finally` buffer zeroing) and used explicit ordinal comparison (`!string.Equals(decrypted.KeyId, arn, StringComparison.Ordinal)`) so invalid native decrypt responses always fail closed with `AuthorityUnavailableException` and zero any exposable plaintext buffer in `finally`.
- `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/Program.cs`
  - Added `Fixture.UseNative(ComponentProfile, IEpochOperations, IKeyAccess)` so the hosted provider (`SemanticProvider` / `KeyExchange`) conformance harness can be wired to the real `AwsEpochOperations` and `AwsKeyAccess` adapters over `ApiDouble<IAmazonKeyManagementService>`.
- `infrastructure/Hexalith.Platform.Custody.Dapr.Tests/AwsKeyAdapterTests.cs`
  - Extended `ApiDouble` with `decrypts` counting, exposable plaintext `MemoryStream` tracking (verifying `CryptographicOperations.ZeroMemory` on both happy path and rejection), and independent response-ARN / plaintext override hooks while `DescribeKeyAsync` returns valid matching key metadata.
  - Added direct `AwsKeyAccess.ReadTenantKekAsync` and `AwsKeyAccess.ReadOuterKeyAsync` mismatch tests covering another enrolled ARN, foreign ARN, bare key ID, case-variant ARN, empty string, and `null`, asserting `kms.DecryptAsync` was invoked (`decrypts` incremented) and plaintext buffers were zeroed.
  - Added null and wrong-length `DecryptResponse.Plaintext` refusal tests and `AwsEpochOperations` response-ARN mismatch tests (`EncryptResponse.KeyId`, `ReEncryptResponse.SourceKeyId`, `ReEncryptResponse.KeyId`), while retaining the existing happy-path, `DescribeKeyAsync` substitution (asserting `encrypts`/`decrypts` do not increment), and `PendingDeletion` refusal assertions.
  - Added hosted-provider (`SemanticProvider` / `KeyExchange`) conformance wrap/unwrap tests wired to real `AwsEpochOperations` + `AwsKeyAccess` over `ApiDouble`, verifying happy-path roundtrip and closed refusal when `DecryptResponse.KeyId` mismatches on outer-key decrypt during unwrap, tenant-KEK decrypt during unwrap, or tenant-KEK decrypt during wrap.
- `_bmad-output/initiative-platform/deferred-work.md`
  - Marked original L1665 (`Exercise the real AwsKeyAccess adapter's rejection of a mismatched KMS decrypt response ARN.`) `status: done 2026-12-14`.

## Verification

- Mutation check: temporarily removed `!string.Equals(decrypted.KeyId, arn, StringComparison.Ordinal)` from `AwsKeyAccess.cs` -> `real-aws-key-adapters-and-contexts` failed with `System.Exception: Substituted native key was accepted.`; restored immediately.
- `dotnet build -c Release -p:TreatWarningsAsErrors=true --artifacts-path /tmp/dw1665-custody-artifacts -p:NuGetLockFilePath='/tmp/dw1665-custody-artifacts/locks/$(MSBuildProjectName).lock.json' infrastructure/Hexalith.Platform.Custody.Dapr.Tests/Hexalith.Platform.Custody.Dapr.Tests.csproj` -> `Build succeeded. 0 Warning(s) 0 Error(s)`
- `dotnet /tmp/dw1665-custody-artifacts/bin/Hexalith.Platform.Custody.Dapr.Tests/release/Hexalith.Platform.Custody.Dapr.Tests.dll` -> `sourceComponentOnly=true physicalQualification=false passed=33 failed=0` (including `PASS real-aws-key-adapters-and-contexts`)
- Removed `/tmp/dw1665-custody-artifacts` and verified `packages.lock.json` remained clean.
