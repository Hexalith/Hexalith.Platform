---
title: "Offline SoloOperatorV1 manifest verification"
ticket: 3
status: built
interactive: true
review: "medium"
baseline_revision: "6a870ca208faadc75623bfa2de8e7d0ddb3ca3d1"
---

# Platform 12.3 · Local Release evidence

**2026-12-27.** The [verifier](../../../../../src/Hexalith.Platform.Custody/ReleaseManifestHmacVerifier.cs) takes UTF-8 bytes and returns only `CustodyStatus`. A successful call authenticates the bytes. Agents owns decision interpretation, startup and readiness.

**Source.** Platform `6a870ca208faadc75623bfa2de8e7d0ddb3ca3d1` plus the seven C# files in this change. Their combined SHA-256 was `e9d1cab0835cd3a44a0daec8933f634efe4e24182f5134843207c15df8f6c2ad`. Reproduce it from the Platform root with

```bash
sha256sum src/Hexalith.Platform.Custody/{PlatformCustodyServiceCollectionExtensions,PlatformHmacKeySnapshot,PlatformHmacPurpose,PlatformHmacScope,ReleaseManifestCodec,ReleaseManifestHmacVerifier}.cs tests/Hexalith.Platform.Custody.Tests/ReleaseManifestHmacTests.cs | sha256sum
```

**Ruling.** The offline parser uses a complete 64-digit hexadecimal tag, UTC `Z` issuance time and nonempty decision and evaluation arrays. This follows the ticket vector and current profile guidance. Other representations fail closed pending owner interoperability checks. This fixture establishes no production wire convention.

## Verification & AC Proof

[ReleaseManifestHmacTests.cs](../../../../../tests/Hexalith.Platform.Custody.Tests/ReleaseManifestHmacTests.cs) uses a fixed UTC clock and synthetic authority. Production paths below are relative to [Custody](../../../../../src/Hexalith.Platform.Custody/).

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R2 — Canonical bytes | ReleaseManifestCodec.cs:65 | M1, M2 and independent Node.js comparison | Matched UTF-8 bytes, including nested fields and ordered arrays. Only the root tag was omitted. |
| R2 — Authentication | ReleaseManifestHmacVerifier.cs:34, PlatformHmacKeySnapshot.cs:51 | M1, M2 and source inspection | HMAC-SHA-256 and `FixedTimeEquals` on two 32-byte spans. |
| R2 — Failure | ReleaseManifestCodec.cs:17, ReleaseManifestHmacVerifier.cs:35 | M2, M3 | Invalid shape or encoding stopped before key resolution. Changed bytes failed authentication. |
| R4 — Exact scope | PlatformHmacPurpose.cs:16, PlatformHmacScope.cs:10 | M1, M4 | All verifier requests used `system/ReleaseManifest` and the supplied version. Existing HMAC IDs stayed 0–3. |
| R4 — Isolation | ReleaseManifestHmacVerifier.cs:31 | M4 | Wrong tenant, purpose or version failed. No alternative lookup. |
| R4 — Currentness | ReleaseManifestHmacVerifier.cs:40, PlatformHmacKeySnapshot.cs:38 | M5 | Required two fresh, identical key observations and a current unchanged profile at decision time. |
| R2, R4 — Safe result | ReleaseManifestHmacVerifier.cs:11 | M6 | Provider exceptions yielded only `Unavailable`. |
| M1 · R2/R4 | ReleaseManifestHmacTests.cs:40 | 3 passed | Ticket answer independently reproduced. Reordering and whitespace preserved verification. Opaque versions and timestamps stayed exact. |
| M2 · R2 | ReleaseManifestHmacTests.cs:73 | 2 passed | Outcome, evaluation order, extra field, nested tag and either tag end detected. Independent escaped Unicode and numeric vector passed. |
| M3 · R2 | ReleaseManifestHmacTests.cs:117 | 14 passed | Missing input, invalid UTF-8/JSON, decoded duplicate names, malformed or short tags, re-tagged omissions and invalid fields refused. |
| M4 · R4 | ReleaseManifestHmacTests.cs:180 | 10 passed | Both tenants, observation, envelope, digest, private operation and version substitutions refused. Export purposes cannot construct HMAC snapshots. Manifest snapshots failed digest and envelope use. |
| M5 · R4 | ReleaseManifestHmacTests.cs:262 | 24 passed | Inside and inclusive-start controls passed. Missing, stale, reused, changed, revoked, premature and exclusively expired authority failed. No revocation grace. |
| M6 · R2/R4 | ReleaseManifestHmacTests.cs:349 | 2 passed | Key and profile failures returned constant outcomes. Detailed output scan found no canaries, manifest, tag or key. |
| C1 | PlatformCustodyServiceCollectionExtensions.cs:19 | Dependency and call-path inspection | Uses existing Platform ports. No signing operation, dispatch or readiness mutation. |
| C2 | [Operational control plane](../operational-control-plane.md) | Local Release checks below | Development evidence only. Exact-source CI, installed Level 4 and consuming Level 5 **NOT VERIFIED**. |
| INV-1 | eng/owner-packages.lock.json | Scoped Git comparison to baseline | No pin, gitlink, MVP or deployment change. |
| INV-2 | PlatformCustodyServiceCollectionExtensions.cs:16 | M5 default registration, Git comparison and `tickets.py find 12.2` | Defaults unavailable. All gates unchanged. `EXT-SECRETS-BASE-1` and `EXT-HOST-BASE-1` remain Uncommitted and 12.2 stays dropped. |
| INV-3 | ReleaseManifestHmacVerifier.cs:55 | M6 and output scan | No provider details or content in results or retained evidence. Snapshots disposed and temporary byte buffers cleared. |

## Release execution

The [ticket](./story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md) command in the default SDK layout exited 5 before discovery on SDKs 11.0.100 and 11.0.101. The SDK supplied a second `--results-directory` with `--artifacts-path`. The outer job below kept outputs under the private artifacts directory and disabled automatic result placement for that job only. The inner command is unchanged. The job passed with SDK 11.0.100 and with the repository’s latest-patch selection 11.0.101. **Exit 0. 93 passed, 0 failed, 0 skipped.**

```bash
run-with-temp bash -euo pipefail <<'ENV'
export UseArtifactsOutput=false UseArtifactsIntermediateOutput=false
export CustomBeforeDirectoryBuildProps="$TMPDIR/output-paths.props"
cat > "$CustomBeforeDirectoryBuildProps" <<'PROPS'
<Project>
  <PropertyGroup Condition="'$(ArtifactsPath)' != ''">
    <BaseOutputPath>$(ArtifactsPath)/bin/$(MSBuildProjectName)/</BaseOutputPath>
    <BaseIntermediateOutputPath>$(ArtifactsPath)/obj/$(MSBuildProjectName)/</BaseIntermediateOutputPath>
    <DefaultItemExcludes>$(DefaultItemExcludes);bin/**;obj/**</DefaultItemExcludes>
  </PropertyGroup>
</Project>
PROPS
run-with-temp bash -euo pipefail -c '
  dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj \
    --configuration Release --artifacts-path "$TMPDIR/artifacts" \
    -p:UseHexalithProjectReferences=false -- \
    --filter-class "*ReleaseManifestHmacTests" \
    --filter-class "*PlatformAcceptedEnvelopeTimingTests" \
    --filter-class "*DaprPlatformHmacBindingTests" \
    --results-directory "$TMPDIR/results"
'
ENV
```

A separate run with normal SDK settings moved `--results-directory "$TMPDIR/results"` before `--` and added `--output Detailed`. It confirmed **55** `ReleaseManifestHmacTests`, **2** `PlatformAcceptedEnvelopeTimingTests` and **36** `DaprPlatformHmacBindingTests` passed. The log was scanned inside the disposable job. No raw diagnostics were retained.

Extending the same Release filters to `CustodyPrerequisiteTests`, `CustodyNullAdmissionTests`, `PrivateOwnerOperationAuthenticatorTests`, `PlatformSecurityDenialRecorderTests`, `TrustedEnvelopeReplayVerifierTests` and `PlatformKeyInventoryActorTests` gave **319 passed, 0 failed, 0 skipped** including the 93 above. The offline canonicalization check matched Node.js UTF-16 key sorting and `JSON.stringify` over 10,000 finite binary64 values, control strings and nested names.

## Review

An independent reviewer completed both medium review passes on the verifier, codec, purpose, registration, snapshot, tests and shared consumers. No code defects or rejected findings. The reviewer flagged missing evidence in the initial result. The builder verified the counts and added the command, source identity, M1–M6 results, diagnostics and local encoding choice above. No live access, installed verifier, deployment, credential change or register update occurred.
