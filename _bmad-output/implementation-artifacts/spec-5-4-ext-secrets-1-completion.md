---
title: 'EXT-SECRETS-1 Story 5.4 runtime binding completion and fail-closed verification'
type: 'feature'
created: '2026-12-01'
status: 'draft'
route: 'dispatch'
review_loop_iteration: 0
context:
  - '/home/administrator/projects/hexalith/agents/_bmad-output/planning-artifacts/external-dependency-register.md'
  - '/home/administrator/projects/hexalith/agents/_bmad-output/planning-artifacts/sprint-change-proposal-2026-10-28-mvp-custody.md'
  - '/home/administrator/projects/hexalith/agents/_bmad-output/implementation-artifacts/tests/owner-delivery-2026-10-08/owner-inputs.md'
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Problem:** `Hexalith.Platform` already ships core `EXT-SECRETS-1` custody primitives, operational HMAC services, and fail-closed Live qualification (`qualify.py`/`prepare_acceptance.py`), while external prerequisites (`DEC-5.4-MVP-CUSTODY-2026-10-28`, `EXT-PROTECTION-1`, D1–D9, and `mvpOperationalInputs`) remain unfulfilled. Four concrete source/verification gaps remain: `DaprReplayRegistrarAdapter` omits `LookupFirstSeenAsync` (causing replay conflicts to return `Unavailable` instead of `Denied`), four custody interfaces (`IExportKeyDeliveryAuthority`, `IExportKeyDirectDeliveryProvider`, base `IDeletionCapabilitySigningAuthority`, `IDeletionCapabilityOriginalSigningReceiptAuthority`) lack concrete Dapr runtime adapters, `CurrentInventoryAuthority` ignores shorter configured `CallTimeout` values, and `eng/verify-ext-secrets-1.ps1 -Mode Local` omits `Secrets.{Authority,Inventory,Custody}.Tests`.

**Approach:** Reuse `src/Hexalith.Platform.Custody` and `SecretsDaprSession` conventions to close those four gaps, extend `-Mode Local` coverage while keeping `-Mode Live` strictly fail-closed (`DependencyNotAvailable`, zero effects), and return verified evidence, remaining inputs, and a detached candidate/blocked replacement packet outside the checkout.

## Boundaries & Constraints

**Always:**
- Reuse `src/Hexalith.Platform.Custody` actors, codecs, and private composition (`PlatformPrivateCapabilityComposition`); fail closed (`Unavailable`/`null`/503/exit 2) on missing, stale, expired, revoked, malformed, or cross-tenant input.
- Preserve host `192.168.1.30`, Parties Branch B, `L/S/O/H/R = 300/30/600/86400/604800`, `overlappingExportDisposition = Open`, `LiveReady=false`, `DependencyAvailable=false`, and zero cluster writes.
- Keep raw private replay, compromise, and export-delivery capabilities out of general DI; write detached outputs outside the repo; use xUnit v3, Shouldly, NSubstitute, and file-scoped `sealed`/`record` C# types.

**Never:**
- Touch `eng/ext-secrets-1/local-transport/` or run `go` commands in-place there.
- Reference `infrastructure/Hexalith.Platform.Custody.Dapr*` from root projects, add it to `Hexalith.Platform.slnx`, or move its AWS/gRPC pins into root `Directory.Packages.props`.
- Add approval-signing to Platform, fabricate credentials/anchors/dates, delete `original-run-journal/`, run cluster installs/live qualification, create reduced contracts/flags, or edit `../agents/_bmad-output/planning-artifacts/external-dependency-register.md`.

## I/O & Edge-Case Matrix

| Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----------|--------------|---------------------------|----------------|
| Replay conflict (`AddPrivateReplay`) | Reused `(Issuer, DeliveryNonce)` with changed tenant/command/digest | `LookupFirstSeenAsync` returns original receipt; `TrustedEnvelopeReplayVerifier` returns `Denied` (`ReplayConflictV1`) | Missing/stale/malformed proof → `null` (`Unavailable`) |
| Export-key delivery adapters | Valid `SecretsRuntimeConfiguration` + `ISecretsCredentialBoundDaprInvoker` | Concrete `IExportKeyDeliveryAuthority` & `IExportKeyDirectDeliveryProvider` enforce exact identity, nonrollback journal, lookup-only recovery, zero key bytes | Missing ref, non-credential-bound invoker, or timeout → `false` / `Unavailable` / `Unknown` |
| Deletion signing & historic receipt adapters | Valid signing/trust/journal refs + `ISecretsCredentialBoundDaprInvoker` | Concrete `IDeletionCapabilitySigningAuthority` & `IDeletionCapabilityOriginalSigningReceiptAuthority` verify readiness, operation, state, transitions, and pre-compromise issuance | Missing ref, unverified revoked receipt, or stale proof → `false` |
| Inventory timeout clamping | `CallTimeout` < 30s (e.g., 5s) | `CurrentInventoryAuthority` clamps sync/async budgets to `CallTimeout` | Null/invalid timeout → `null` |
| Local & Live verification | Clean checkout; no installed live prerequisites | `-Mode Local` passes all 7 suites (`LiveReady=false`); `-Mode Live` exits 2 (`DependencyNotAvailable`, 0 effects); `prepare_acceptance.py` emits detached `blocked-inputs.json` | Any warning/skip/failure throws; never mutates runtime |

</frozen-after-approval>

## Open Questions

- **Delivery scope under `DEC-5.4-MVP-CUSTODY-2026-10-28`** — options: **Option A (Recommended): Close the 4 source/verifier gaps + run full Local/Live fail-closed verification + detached blocked packet** (hardens Platform bindings and test gates, then produces fresh evidence, remaining inputs, and candidate handoff with zero cluster mutations) / **Option B: Verification and packet refresh only, no C# edits** (validates current `HEAD` as-is and refreshes detached evidence/remaining inputs) / **Option C: Provide external installed runtime inputs and explicit authorization now** (requires owner-supplied `runtime-reference.json`, 3 distinct P-256 public anchors, `owner-return/*` records, and explicit override of `installationAuthorized=false`/`qualificationAuthorized=false`).
- **`eng/ext-secrets-1/qualify.py` UTC timestamp format (`+00:00` vs `Z`)** — options: **Option A (Recommended): Keep strict `Z`-only parsing in `qualify.py`** (preserves existing Python tests and F1 script hashes; tracks `Z` emission as an operational profile requirement) / **Option B: Accept both `Z` and `+00:00` UTC in `qualify.py`** (matches `SecretsRuntimeConfiguration.cs` while still rejecting non-UTC offsets; updates Python unit tests).

## Code Map

- `src/Hexalith.Platform.Custody/` -- Reuse unchanged: `ITrustedEnvelopeReplayRegistrar.cs` (L13), `TrustedEnvelopeReplayVerifier.cs` (L61), `IExportKeyDeliveryAuthority.cs`, `IExportKeyDirectDeliveryProvider.cs`, `IDeletionCapabilitySigningAuthority.cs`, `IDeletionCapabilityOriginalSigningReceiptAuthority.cs`, `PlatformPrivateCapabilityComposition.cs`.
- `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs` -- Implement `LookupFirstSeenAsync` on `DaprReplayRegistrarAdapter` (L145–221) via `query-replay-first-seen`.
- `src/Hexalith.Platform.Secrets.Runtime/DaprInventoryAuthorityAdapter.cs` -- Pattern for `IAnchoredStateTransitionAuthority` Dapr adapters (`query-transition`, `effect-transition`, `NonrollbackJournalReference`).
- `src/Hexalith.Platform.Secrets.Runtime/DaprExportKeyDeliveryAdapters.cs` (new) -- `DaprExportKeyDeliveryAuthorityAdapter` and `DaprExportKeyDirectDeliveryProviderAdapter`.
- `src/Hexalith.Platform.Secrets.Runtime/DaprDeletionSigningAuthorityAdapters.cs` (new) -- `DaprDeletionCapabilitySigningAuthorityAdapter` and `DaprDeletionCapabilityOriginalSigningReceiptAuthorityAdapter`.
- `src/Hexalith.Platform.Secrets.Runtime/SecretsRuntimeServiceCollectionExtensions.cs` -- Explicit fail-closed composition helpers keeping private ports out of general DI.
- `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` -- Clamp 30s budgets (L28, L42) to `configuration.CallTimeout`.
- `eng/verify-ext-secrets-1.ps1` -- Keep `-Mode Live` (L16–24) unchanged; add `Secrets.{Authority,Inventory,Custody}.Tests` to `-Mode Local`.
- `eng/ext-secrets-1/{qualify.py,prepare_acceptance.py}` -- Reuse for fail-closed Live refusal and detached `blocked-inputs.json`.
- `eng/ext-secrets-1/local-transport/` & `infrastructure/Hexalith.Platform.Custody.Dapr*` -- Do NOT modify.
- `tests/Hexalith.Platform.Secrets.{Runtime,Inventory}.Tests/` -- Unit tests for all new adapters, `LookupFirstSeenAsync`, DI isolation, and timeout clamping.

## Tasks & Acceptance

**Execution:**
- [ ] `src/Hexalith.Platform.Secrets.Runtime/DaprCapabilityAdapters.cs` -- Add credential-bound `LookupFirstSeenAsync` to `DaprReplayRegistrarAdapter` -- restores `ReplayConflictV1` detection under `AddPrivateReplay`.
- [ ] `src/Hexalith.Platform.Secrets.Runtime/DaprExportKeyDeliveryAdapters.cs` -- Implement `DaprExportKeyDeliveryAuthorityAdapter` and `DaprExportKeyDirectDeliveryProviderAdapter` -- closes missing export-key delivery bindings.
- [ ] `src/Hexalith.Platform.Secrets.Runtime/DaprDeletionSigningAuthorityAdapters.cs` -- Implement `DaprDeletionCapabilitySigningAuthorityAdapter` and `DaprDeletionCapabilityOriginalSigningReceiptAuthorityAdapter` -- closes missing deletion-signing authority bindings.
- [ ] `src/Hexalith.Platform.Secrets.Runtime/SecretsRuntimeServiceCollectionExtensions.cs` -- Add explicit fail-closed composition helpers with private capture -- completes runtime wiring.
- [ ] `src/Hexalith.Platform.Secrets.Inventory/CurrentInventoryAuthority.cs` -- Clamp timeout budgets to valid `configuration.CallTimeout` (1–30s) -- fixes `OB10`/`RB8`.
- [ ] `tests/Hexalith.Platform.Secrets.{Runtime,Inventory}.Tests/` -- Add xUnit v3 / Shouldly tests covering all I/O matrix and negative paths -- verifies bindings and fail-closed behavior.
- [ ] `eng/verify-ext-secrets-1.ps1` -- Add `Secrets.{Authority,Inventory,Custody}.Tests` (0 warnings/failures/skips) to `-Mode Local` and `local-evidence.json` -- covers all installed operational HMAC services.
- [ ] Verification & detached handoff -- Run `-Mode Local`, fail-closed `-Mode Live`, `test_audit_local_transport.py`, and detached `prepare_acceptance.py` into fresh `/tmp` paths; return evidence, remaining inputs, and candidate packet handoff.

**Acceptance Criteria:**
- Given `TrustedEnvelopeReplayVerifier` wired via `AddPrivateReplay`, when a reused `(Issuer, DeliveryNonce)` carries changed tenant/command/digest and the authority returns the original first-seen proof, then admission returns `Denied` (`ReplayConflictV1`).
- Given incomplete `SecretsRuntimeConfiguration` or non-credential-bound invoker, when composing export-key delivery or deletion-signing adapters, then missing inputs fail closed with zero secret leakage and zero general-DI exposure of private capabilities.
- Given a checkout without live prerequisites, when `-Mode Local`, `-Mode Live`, and `prepare_acceptance.py` run, then `-Mode Local` passes all 7 suites (`LiveReady=false`, `DependencyAvailable=false`), `-Mode Live` exits 2 (`DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`), and `prepare_acceptance.py` writes detached `blocked-inputs.json` without mutating the cluster or register.

## Implementation Notes

## Spec Change Log

## Review Triage Log

## Verification

**Commands:**
- `pwsh -NoProfile -File eng/verify-ext-secrets-1.ps1 -Mode Local -ArtifactsDirectory /tmp/ext-secrets-1-local-artifacts -EvidenceDirectory /tmp/ext-secrets-1-local-evidence` -- expected: exit 0, 7 suites pass, 0 warnings/failures/skips, `LiveReady=false`.
- `pwsh -NoProfile -File eng/verify-ext-secrets-1.ps1 -Mode Live -ArtifactsDirectory /tmp/ext-secrets-1-live-artifacts -EvidenceDirectory /tmp/ext-secrets-1-live-evidence` -- expected: throws `DependencyNotAvailable`, `effectsStarted=false`, `qualificationEffects=0`.
- `python3 -B -m unittest discover -s eng/ext-secrets-1 -p test_audit_local_transport.py -v` -- expected: exit 0 (`local-transport/` intact).
- `python3 -B eng/ext-secrets-1/prepare_acceptance.py --root . --configuration eng/ext-secrets-1/runtime-reference.example.json --output /tmp/ext-secrets-1-detached-packet --register ../agents/_bmad-output/planning-artifacts/external-dependency-register.md` -- expected: exit 2, detached `blocked-inputs.json`, `packetPrepared=false`.
