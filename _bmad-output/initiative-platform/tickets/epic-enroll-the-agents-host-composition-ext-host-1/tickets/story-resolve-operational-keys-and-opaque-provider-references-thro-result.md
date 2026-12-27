---
title: "Resolve operational keys and opaque Provider references through Dapr"
ticket: 4
status: built
interactive: true
review: "medium"
baseline_revision: "0765fc3d40b62c146fce2268a9d6a51e8a44877b"
---

# Platform 12.4 · Offline Release evidence

**2026-12-27 · Built locally.** [Story 12.4](story-resolve-operational-keys-and-opaque-provider-references-thro.md) passed 330 focused checks. The expanded run passed 476 including the focused checks. Each run exited 0 with 0 failed and 0 skipped. The working tree on `main` contains the changes. No commit or push.

Platform baseline `0765fc3d40b62c146fce2268a9d6a51e8a44877b`. Explicit direct Agents root `references/Hexalith.Agents/` at `5c38aab5f4eca0ce15aba142c602b2db4b187f85`. The [5.26 handoff](../../../../../../agents/_bmad-output/initiative-agents/tickets/epic-live-governed-setup-and-honest-readiness/evidence/story-5-26-owner-commitments-2026-12-27.md) was read from the separate sibling checkout at `6e014a9933eddf1ce73bdb69cf79bf7856cc0be9`. The detailed local ticket still has `refined: false`. Its supplied requirements and verification matrix govern this implementation. The ticket is unchanged.

The 15 changed production and test files had combined SHA-256 `703f7758d569549e5d885442f38c88e1581786da20b8aa6acd2a74701d684468`. Reproduce from the Platform root on this working tree with

```bash
{ git diff --name-only 0765fc3d40b62c146fce2268a9d6a51e8a44877b -- src tests
  git ls-files --others --exclude-standard -- src tests
} | sort | xargs sha256sum | sha256sum
```

## Operational boundary

[AddOperationalSecrets](../../../../../src/Hexalith.Platform.Secrets.Runtime/OperationalSecrets.cs) binds the existing custody operations per authenticated invocation. [AddAgentsOperationalSecrets](../../../../../src/Hexalith.Platform.Agents.Host/OperationalSecretsComposition.cs) also replaces the Agents observer in that scope. Supply a trusted `IOperationalCallerSource`, an authenticated `ISecretsDaprInvoker`, the enrolled `DaprClient` and a UTC `TimeProvider`. No startup path opts in. A missing caller cannot authorize a read. Never capture the scoped services in legacy singleton consumers.

**Ruling.** The offline protocol uses challenged request echoes, explicit timing fields, independently matching access and inventory bindings and a SHA-256 commitment to each HMAC key. These checks detect replay, incorrect locators and foreign material even with reused opaque labels. The existing [inventory endpoints](../../../../../src/Hexalith.Platform.Secrets.Inventory/InventoryHttp.cs#L52) return flat legacy proofs and cannot supply this stronger contract. An installation requires compatible authenticated authorities, confirmed conventions and effective grant readback. The fixture establishes no installed wire agreement. A default clock instant yields only an unavailable observation with system UTC for the failure time.

**Ruling.** Redispatch calls the existing issuer with the authenticated, unchanged logical identity inside the recovery horizon. Platform supplies a fresh delivery. The consumer retains the original recovery anchor. No ledger, retry policy, persisted replay, domain dispatch or new signing service was added.

## Verification & AC Proof

Paths below refer to [Custody](../../../../../src/Hexalith.Platform.Custody/), [Secrets.Runtime](../../../../../src/Hexalith.Platform.Secrets.Runtime/) and [Agents.Host](../../../../../src/Hexalith.Platform.Agents.Host/). K and D tests are in [OperationalSecretsBindingTests](../../../../../tests/Hexalith.Platform.Secrets.Runtime.Tests/OperationalSecretsBindingTests.cs). P tests are in [ProviderSecretReferenceObserverTests](../../../../../tests/Hexalith.Platform.Agents.Host.Tests/ProviderSecretReferenceObserverTests.cs). Both use the [synthetic Dapr fixture](../../../../../tests/Hexalith.Platform.Secrets.Runtime.Tests/OperationalFixture.cs), two isolated tenants, hosts and authenticated subjects and a controllable clock.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| R3 — Profile · D1 | OperationalAuthority.cs:42 | D1 tests at 49 and 80 | Both operations required issuer, audience, version, inclusive start, exclusive end and 300/30/600/86400/604800 s. The 86400 s retention floor alone, altered values, non-Z, missing, extra and replayed fields failed with no secret read. Historical bytes unchanged. |
| R3 — Delivery · D2 | TrustedEnvelopeAuthenticator.cs:123,143 | D2 at 94 | Independently framed AD-29/30 UTF-8 bytes with UTF-16 lengths, optional markers, ordered tuple and UTC ticks gave the same HMAC-SHA-256. |
| R3 — Verification · D2 | TrustedEnvelopeAuthenticator.cs:157,178 | D2 at 94 and source inspection | Full equal-length tags compared with FixedTimeEquals. Wrong expected identity, fingerprint, tuple, nonce, times, foreign tag, either end and wrong lengths failed. |
| R3 — Refusal · D2 | TrustedEnvelopeAuthenticator.cs:211 | D2 at 128 | Correctly tagged 300 s and +30 s controls passed. Zero lifetime, 301 s, +31 s and exact expiry failed. |
| R3 — Redispatch · D3 | TrustedEnvelopeAuthenticator.cs:9,200 | D3 at 138 | Reissued at 86399 s. Fresh nonce, times, version and tag verified. Logical ID, ordered tuple, fingerprint and digest version stayed fixed. No replay write. |
| R4 — Rotation · D3 | DaprPlatformHmacBinding.cs:253 | D3 at 138 | Still-live old delivery verified after rotation. Revocation and expiry refused it. Retained key eligible at 599 s, refused at 600 s and earlier technical expiry. Retained issuance refused. |
| R4 — Resolution · K1 | OperationalAuthority.cs:59, DaprPlatformHmacBinding.cs:159 | K1 at 186,241 and K3 | All four tenant and both system controls passed. Only single-object reads used version_id with a canonical positive selector separate from the opaque label. |
| R4 — Isolation · K1 | DaprPlatformHmacBinding.cs:166,187 | K1 at 241 | Wrong scope, revision, store, field, key bytes, extra fields, malformed or short material, aliases and invalid native versions failed. Zero reads on rejected proofs and no alternate lookup after bad data. Private and undefined purposes denied. |
| R4 — Rotation · K2 | PlatformHmacService.cs:73,102 | K2 at 186 | Both tenants switched to a new key. Original digests reproduced at one hour only with their exact retained versions. Foreign, removed, expired and revoked keys failed to reproduce them. |
| R4 — System scope · K3 | ReleaseManifestHmacVerifier.cs:17,35,53 | K3 at 283 plus original M1–M6 suite | Exact system manifest version verified the known answer, reordered members and independent Unicode/number vector. Only the root tag was excluded. Retagged omissions, malformed, tampered, unknown, revoked, changed profile and exchanged system keys failed. Codec and purpose IDs unchanged. |
| R3, R4, R5 — Current authority · K4 | OperationalAuthority.cs:131, PlatformHmacKeySnapshot.cs:43 | K4 at 352,392,473 and P5 at 181 | Separate identities, permissions, policies, leases and revisions checked. Rejected preauthorization made zero data reads. Mid-read and between-resolution drift, revocation or expiry withheld success. Restored authority permitted a new attempt. |
| R3, R4, R5 — Outage · K4 | DaprPlatformHmacBinding.cs:116, OperationalProviderLookup.cs:32 | K4 at 352 and P5 at 162,230 | Independent profile, inventory, access and store failures after success produced no cached result. A pending read exceeded the budget with an active caller. No retry or inferred absence. |
| R5 — Composition · P1 | OperationalSecretsComposition.cs:12 | P1 at 43,68 | Scoped Agents port used the new exact version after rotation and completion UTC. Eligible catalog, selection and activation gave Configured and Valid only on a fresh positive. |
| R5 — Observation · P2 | OperationalProviderLookup.cs:72 | P2 at 68,83 | Confirmed absence gave Missing. Absent handle bypassed the observer. Both gave NotConfigured without data reads. |
| R5 — Authorization · P3 | OperationalAuthority.cs:102,131 | P3 at 133, P1ThroughP5 | Wrong caller, tenant, operation, Provider, model, handle or explicit revocation gave Denied with no foreign read. Consumer verdict Unavailable. |
| R5 — Observation · P4 | OperationalProviderLookup.cs:85 | P4 at 68 | One blank value gave Unresolved. Consumer verdict Unavailable. |
| R5 — Observation · P5 | OperationalSecretsComposition.cs:22 | P5 at 83,162,181,230,249 | Default made zero external calls. Stale, malformed, indeterminate, timeout and outage cases gave Unavailable. Unknown outcomes and invalid instants never established success. |
| R3, R4, R5 — Cancellation · S1 | DaprPlatformHmacBinding.cs:116, OperationalProviderLookup.cs:32 | S1 at 421 and 202, CustodyPrerequisiteTests | Caller cancellation propagated before late success or failure. Disposed snapshot bytes were zero. Late dictionaries cleared. A cancelled on the shared handle while only B completed with its own positive. |
| R3, R4, R5 — Confidentiality · S2 | OperationalProviderLookup.cs:85, OperationalFixture.cs:192 | S2 at 496 and 230, output scan | No canaries in observed outcomes, cancellation diagnostics or captured test output. No logger calls, activity children, tags, baggage or events. No persistent sinks registered or Dapr writes. |
| C1 | OperationalSecrets.cs:47 | DI and Dapr call assertions | Only owner ports and Dapr. Consumer compatibility used an in-memory command sink. No actual dispatch, Provider inference, SDK access or startup. |
| C2 | [Owner response](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md) | Offline runs below | Candidate, runtime, installed Level 4 and consuming Level 5 NOT VERIFIED. |
| INV-1 | Platform baseline above | Scoped Git comparison | Pins, gitlinks, locks, MVP, Memories obligations, owner form, deployments and legacy commands, phase order, hashes and journals unchanged. |
| INV-2 | OperationalSecretsComposition.cs:12 | Default test, Git comparison and tickets.py find 12.2 | Unavailable default preserved. No readiness changes. Story 12.2 remains dropped. |
| INV-3 | OperationalFixture.cs:174,192 | S2 and transient log scan | Zero key, credential, handle, location, content, personal-data or raw-error markers. Dapr strings are immutable. Collections were cleared and no credential was cached or logged. |

## Release execution

From the Platform root, with the local NuGet cache as the only restore source, the ticket block ran unchanged on SDK 11.0.101 selected by repository roll-forward.

```bash
export DOTNET_CLI_TELEMETRY_OPTOUT=1 DOTNET_CLI_WORKLOAD_UPDATE_NOTIFY_DISABLE=true
export NuGetAudit=false RestoreSources="$HOME/.nuget/packages" DOTNET_PROCESSOR_COUNT=8
run-with-temp bash -euo pipefail <<'CHECK'
check_project() {
  local project="Hexalith.Platform.$1.Tests"
  shift
  dotnet test --project "tests/$project/$project.csproj" --configuration Release \
    --artifacts-path "$TMPDIR/$project" --results-directory "$TMPDIR/$project/results" \
    -p:UseHexalithProjectReferences=false -p:HexalithAgentsRoot="$PWD/references/Hexalith.Agents/" -- "$@"
}
check_project Custody --filter-class "*CustodyPrerequisiteTests" --filter-class "*ReleaseManifestHmacTests" --filter-class "*DaprPlatformHmacBindingTests" --filter-class "*PlatformAcceptedEnvelopeTimingTests"
check_project Secrets.Runtime --filter-class "*SecretsRuntimeAdapterTests" --filter-class "*OperationalSecretsBindingTests"
check_project Agents.Host --filter-class "*ProviderSecretReferenceObserverTests"
CHECK
```

| Release project | Discovered classes and passing cases | Focused |
| --- | --- | ---: |
| Custody | CustodyPrerequisiteTests 80, ReleaseManifestHmacTests 55, DaprPlatformHmacBindingTests 36, PlatformAcceptedEnvelopeTimingTests 2 | 173 |
| Secrets.Runtime | SecretsRuntimeAdapterTests 59, OperationalSecretsBindingTests 73 | 132 |
| Agents.Host | ProviderSecretReferenceObserverTests 25 | 25 |

The expanded command used `dotnet "$HOME/.dotnet/sdk/11.0.100/dotnet.dll" test` with the same project arguments, `--output Detailed` after the separator and five additional Custody class filters. CustodyNullAdmissionTests 7, PrivateOwnerOperationAuthenticatorTests 96, PlatformSecurityDenialRecorderTests 11, TrustedEnvelopeReplayVerifierTests 19 and PlatformKeyInventoryActorTests 13 added 146 passes. Totals were 319, 132 and 25. Direct `dotnet <Release-test.dll> -class <fully-qualified-class>` reruns confirmed the individual Custody and Secrets counts. The Agents filter selected one class. Seven existing Aspire AddProject deprecation warnings occurred in unchanged Composition sources. No warnings were suppressed in the builds.

The expanded job scanned temporary output for synthetic markers, encoded fixture keys, the known manifest tag and decision payload marker. All three scans returned zero matches. The test process received no event, projection, Workflow, inference or persistence implementation. Absence of emissions refers to the isolated adapter graph, its recorded calls and in-memory telemetry only. No raw replies or logs were retained.

## Review

Two independent reviewers performed both medium passes over custody and shared contracts, the scoped observer and its Agents consumers. Initial review found one defect. Two individually consistent resolutions could cross an inventory revision change. The new regression reproduced success before the fix. Final checks bind the locator, field, native version and inventory and grant revisions across both resolutions. The digest, issue, verification and manifest cases now refuse that change. Review also led to stronger outbound grant assertions, manifest vectors, a distinct transport deadline, actual encoded key scans and absent-sink checks. No rejected findings.

## Remaining blockers

The [operational control plane](../operational-control-plane.md) and 5.26 sequencing still apply. All six current operational references and the authenticated write-history gap remain open. No real Dapr transport, OpenBao 2.6.2 installation, effective grants, accepted profile, shared production vectors or installed authority was verified. Exact target, supported date, executable verifier with independent pins, installation reconciliation and dated owner acceptance remain outstanding.

Host, Secrets and Parties identity remain **Uncommitted**. The four-record filter, CommittedAgentDependencyAvailability, AgentLaunchReadinessPolicy, DependencyNotAvailable, PayloadProtectionUnavailable and FR-34 remain intact. No 5.27 split or 5.26 execution. RQ-R0, RQ-R1a, RQ-R1b and RQ-1 remain **NOT READY**. Advanced custody and RQ-R2 stay closed. No access, provisioning, credential, deployment, register or later-story changes.
