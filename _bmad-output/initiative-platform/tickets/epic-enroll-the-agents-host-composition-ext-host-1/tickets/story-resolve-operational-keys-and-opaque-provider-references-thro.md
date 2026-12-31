---
id: 4
type: story
title: "Resolve operational keys and opaque Provider references through Dapr"
parent: epic-enroll-the-agents-host-composition-ext-host-1
covers: [R3, R4, R5]
invariants: [C1, C2, INV-1, INV-2, INV-3]
context:
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/EXT-SECRETS-BASE-1-owner-response-2026-12-27.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key-result.md
  - _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md
  - docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json
  - references/Hexalith.Agents/_bmad-output/initiative-agents/architecture-agents-2026-06-23-2/architecture-agents-2026-06-23-2.md
after: [3]
refined: true
hitl: false
risk: high
---

# Resolve operational keys and opaque Provider references through Dapr

## Description

Bind Platform’s existing envelope, digest and Story 12.3 manifest operations to current OpenBao 2.6.2 inventory through Dapr. Give Agents a scoped Provider observation without disclosing credentials. Exercise the real Platform adapters in process with synthetic Dapr responses. The independent Secrets verifier (12.5) and Host admission (12.6) consume this work later.

## Requirements

- **R3 — Profile.** On each issue or verification, Platform shall require the independently trusted current issuer, audience, profile version, validity interval and exact timing values in D1.
- **R3 — Delivery.** When issuing a delivery, Platform shall authenticate the canonical AD-29/30 bytes with HMAC-SHA-256 under the target tenant’s active envelope key.
- **R3 — Verification.** When checking a delivery against the independently expected identity, Platform shall compare the complete tag in constant time.
- **R3 — Refusal.** If identity, time, key eligibility or authentication fails, then Platform shall refuse the delivery.
- **R3 — Redispatch.** On recovery, Platform shall sign a fresh delivery of the unchanged logical command as specified in D3.
- **R4 — Resolution.** For each authorized operation, Platform shall resolve only the exact tenant, purpose and eligible version through the current Dapr binding.
- **R4 — Rotation.** When checking a recorded digest after routine rotation, Platform shall reproduce it with its original healthy version inside its technical window.
- **R4 — System scope.** Platform shall use distinct reserved `system` keys for security observation digests and SoloOperatorV1 manifest verification.
- **R4 — Isolation.** If any binding, version, response field or key material is missing, ambiguous or inconsistent, then Platform shall refuse key use without fallback.
- **R5 — Composition.** When explicitly composed for operational Secrets, Platform shall supply the Agents `IProviderSecretReferenceObserver` in place of its unavailable default.
- **R5 — Authorization.** Before a Provider secret read, Platform shall authorize the exact Provider, model and opaque handle against independently authenticated caller, tenant and operation scope.
- **R5 — Observation.** On completion, the observer shall return only the P1–P5 outcome and a non-default UTC completion instant (`ObservedAt`).
- **R3, R4, R5 — Current authority.** If required authority is absent, stale, revoked or changes during a read, then Platform shall withhold success at the final decision.
- **R3, R4, R5 — Outage.** If a required service fails or times out, then Platform shall fail closed without reusing a previous success.
- **R3, R4, R5 — Cancellation.** If the caller cancels an outstanding operation, then Platform shall propagate cancellation.
- **R3, R4, R5 — Confidentiality.** Platform shall keep private inputs and raw dependency diagnostics out of every observable surface in S2.

## Invariants & Boundaries

- C1 — owner contracts through Dapr. C2 — separate evidence levels. INV-1 — MVP, pins and continuity. INV-2 — readiness and legacy refusals. INV-3 — safe diagnostics.
- Use the existing Platform custody and Secrets contracts. No direct backend, provider SDK, bulk lookup, new signing service, inference or content execution. Keep default composition unavailable. No Host startup, persisted replay, spool, domain dispatch or Agents changes.
- Offline development only. No live access, credentials or grants, deployment, recovery operations, provisioning, owner-form or register edits. Preserve dependency pins, locks, purpose IDs, the seven-module MVP, Memories obligations, dropped 12.2 and all bundled commands, hashes, phase order and journals. Keep advanced custody and RQ-R2 closed.
- Host, Secrets and Parties identity remain `Uncommitted`. No candidate, Level 4, Level 5 or availability claim. Preserve the [consumer gates](../operational-control-plane.md#consumer-boundary), four-record filter, `CommittedAgentDependencyAvailability`, `AgentLaunchReadinessPolicy`, `DependencyNotAvailable`, `PayloadProtectionUnavailable` and FR-34. No 5.27 split or 5.26 execution. RQ-R0, RQ-R1a, RQ-R1b and RQ-1 remain **NOT READY**.

## Verification

Use a controllable UTC clock, two synthetic hosts, two authenticated callers and two tenants A/B. Drive the public operations through the configured adapter and actual Agents port. Substitute only external dependencies. Script independent profile, inventory, authority and Dapr secret replies. Record calls in memory and assert exact requests, results and forbidden calls. Start every negative case from a passing control.

| Case | Input or change | Observable result |
| --- | --- | --- |
| D1 · R3 | Pin 300 s lifetime, 30 s future skew, 600 s overlap, 86400 s recovery and 604800 s replay retention. Change one value, issuer, audience, version or validity bound. | Only the exact current profile works for issue and verify. Start inclusive, end exclusive. The floor max(300 + 30 + 600, 86400) = 86400 s alone fails. Use strict UTC `Z` qualification examples. Preserve historical `+00:00` bytes unchanged. |
| D2 · R3 | Independently computed canonical tag, then alter identity, payload fingerprint, nonce, times, first or last tag byte or tag length. Use correctly tagged fixtures for lifetime 0, 300, 301 s, future skew 30/31 s and exact expiry. | Exact control and upper limits pass. Every mutation, nonpositive lifetime, excess or expired delivery fails. Inspect the equal-length fixed-time comparison. |
| D3 · R3/R4 | Verify a still-live delivery immediately after rotating A’s envelope key. Test retained key eligibility separately at 599 s and 600 s after retirement, then with earlier technical expiry. Redispatch inside recovery. | Retained keys verify only before both cutoffs, never issue or extend delivery expiry. Revocation overrides overlap immediately. New nonce, issue/expiry times, active signing version and tag verify with unchanged logical ID, ordered idempotency tuple, payload fingerprint and digest version. No replay write. |
| K1 · R4 | Four active tenant bindings (A/B × `TrustedEnvelope`/`ContentDigest`) plus `system/SecurityObservation` and `system/ReleaseManifest`. Reuse opaque version labels across scopes with distinct keys. Swap tenants, purposes, versions, fields or stores. | Six exact controls succeed. Reject substitutions even with valid foreign tags. Separate the opaque key version from the attested positive KV2 version. Reject extra or wrong fields and malformed or short key material. No latest alias, alternate lookup or private-operation/export key substitution. |
| K2 · R4 | Rotate tenant DigestKey, check a recorded digest beyond envelope overlap, then revoke, expire or remove that version. Repeat with B. | Fresh digests use the new key. Only the exact retained healthy version reproduces the original. No cross-tenant match or fallback. |
| K3 · R4 | Pass [M1–M6](story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md#verification) through the binding with the manifest’s exact `DigestKeyVersion`. Exchange the two system keys. | RFC 8785 excluding only root `HmacTag` authenticates the known answer. Reject malformed, tampered, unknown, substituted or revoked inputs. Neither system operation accepts the other key. |
| K4 · R3–R5 | Use separate synthetic data and metadata-only identities, policies and leases. Swap grants, replay expired proof, substitute inventory revision or change profile, caller, key or revocation before read and during a suspended read. Interrupt Dapr, OpenBao, inventory and authority separately. | Failed preauthorization prevents any secret read. Metadata-only grants never authorize data access. No successful operation after drift, expiry, revocation, timeout or outage, even after prior success. Require fresh matching proof through completion. Restoring fresh authority permits a new attempt. |

For P1–P5, resolve the port from Platform composition. Assert the exact outcome and UTC completion time on each call. Treat handles as opaque identifiers, never as store addresses or authority. Check selection and activation semantics against Agents with otherwise eligible entries. These are compatibility expectations only.

| Case | Synthetic observation | Observer result and consumer expectation |
| --- | --- | --- |
| P1 · R5 | Authorized exact tuple, one usable value. Rotate the binding between calls. | `Resolvable` only after a fresh read of the current version. Only a fresh valid positive supports catalog `Configured` and a `Valid` verdict for otherwise eligible selection or activation. No old positive survives rotation. |
| P2 · R5 | Authorized lookup confirms absence. Separately omit the handle at selection. | `Missing` for confirmed absence. Either case means `NotConfigured`. An absent handle needs no secret read. |
| P3 · R5 | Explicit denial or revoked permission. Substitute caller, tenant, Provider, model or handle outside the grant, including concurrent A/B calls. | `Denied` without disclosing existence or reading a foreign secret. Consumer sees `Unavailable`. |
| P4 · R5 | Authorized, present reference cannot resolve to a usable credential, such as a blank value. | `Unresolved`. Consumer sees `Unavailable`. |
| P5 · R5 | Unbound default, stale or indeterminate authority, mid-read revision change, unavailable transport or timeout. | `Unavailable`, never inferred absence. Default makes zero external calls. Unknown outcomes and invalid timestamps cannot establish success. |

- **S1 · R3–R5.** Cancel during a synthetic secret read, then complete it successfully or with an exception. Assert caller cancellation, disposal of late snapshots, clearing of owned buffers and response collections, and zero late positive results.
- **S2 · R3–R5, INV-1–3.** Inject unique canaries for keys, credentials, private handles, vault locations, content, personal data and raw errors. Scan events, projections, Workflow state, responses, exceptions, logs, traces and retained evidence. Require zero matches, zero inference, zero unintended writes or readiness changes. Assert no emissions for absent sinks. Compare pins and legacy contracts with the starting tree.

### Offline acceptance after implementation

From the Platform root with cached prerequisites and external access disabled, run these focused Release checks. Supply the two new test classes `OperationalSecretsBindingTests` and `ProviderSecretReferenceObserverTests` in the indicated existing projects. The opt-in test project uses the direct Agents source explicitly, without launching a host.

```bash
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

Verify the existing manifest vector through the adapter plus the M1–M6 regression suite. Require exit 0, discovery of every named class, all cases passing and zero skips. Record source and Agents root revisions, SDK, command, counts, case outcomes, negative call assertions and sanitized scan results in the story receipt. Report any missing prerequisite or broader gate separately. Keep existing checks intact. This command supplies no installed verification authority.

## References

- Parent — [Epic 12 requirements](../epic-enroll-the-agents-host-composition-ext-host-1.md#requirements)
- Contract — [Secrets cases](../operational-control-plane.md#secrets-cases) and [owner response of 2026-12-27](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md#work-before-approval)
- Agents contract — [AD-29 identity framing](../../../../../references/Hexalith.Agents/_bmad-output/initiative-agents/architecture-agents-2026-06-23-2/architecture-agents-2026-06-23-2.md#ad-29---deterministic-identity-derivation) and [AD-30 trusted envelopes](../../../../../references/Hexalith.Agents/_bmad-output/initiative-agents/architecture-agents-2026-06-23-2/architecture-agents-2026-06-23-2.md#ad-30---principals-and-trusted-envelope)
- Prerequisite — [12.3 offline receipt](story-verify-solooperatorv1-manifests-with-a-dedicated-system-key-result.md#verification--ac-proof)
- Owner inputs — [canonical form](../../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json), `mvpOperationalInputs.currentOperationalProfile`
- Consumer — [Agents 5.26 handoff at `6e014a99`](../../../../../../agents/_bmad-output/initiative-agents/tickets/epic-live-governed-setup-and-honest-readiness/evidence/story-5-26-owner-commitments-2026-12-27.md#next-owner-work), Secrets checks and acceptance sequence

## Notes

- **12.3 review, 2026-12-27.** The independent M1 calculation matches the known answer. The seven-file digest matches the [receipt](story-verify-solooperatorv1-manifests-with-a-dedicated-system-key-result.md). It reports 55 manifest cases, 93 focused passes and 319 including regressions, zero skips. The source comparison applies to the original build at `8970f946`. Use the 64-hex-digit tag, UTC `Z` issuance and nonempty decision and evaluation arrays as synthetic fixtures only. Platform and Agents must confirm shared vectors before production reliance. Agents 5.5 retains startup and every-readiness `OpenDecision` refusal.
- **Owner follow-up.** All six current operational references remain open. Target, integration date and installed command with independently pinned inputs await separate owner acceptance. Neither old four-path enrollment nor the single credential qualification case proves this adapter. Keep the gap in authenticated write history open.
- **High risk.** A wrong binding can disclose a credential across tenants. Beyond S1, repeat the cancelled A lookup while B completes on the same opaque handle. Confirm only B can receive its own positive observation.
- Decision: 2026-12-31. Close 12.3 and 12.4 for offline scope only. The [12.4 receipt](story-resolve-operational-keys-and-opaque-provider-references-thro-result.md#operational-boundary) describes the build before ticket approval. Its 15-file digest matches the implementation in `2f3b86ea`. The current inventory endpoints cannot supply the stronger proof used in the fixtures. Installed interoperability and owner acceptance remain open.
