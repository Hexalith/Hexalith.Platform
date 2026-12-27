---
id: 3
type: story
title: "Verify SoloOperatorV1 manifests with a dedicated system key"
parent: epic-enroll-the-agents-host-composition-ext-host-1
covers: [R2, R4]
invariants: [C1, C2, INV-1, INV-2, INV-3]
context: [_bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md, docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json]
after: []
refined: true
hitl: false
risk: high
---

# Verify SoloOperatorV1 manifests with a dedicated system key

## Description

Give Agents a Platform operation that authenticates a release manifest without exposing the key. Start with the existing HMAC provider and current-profile contracts, a fixed clock and synthetic authority. The purpose inventory currently lacks a release-manifest key. A successful result authenticates bytes only. Agents owns the decision semantics.

## Requirements

- **R2 — Canonical bytes.** When supplied a well-formed SoloOperatorV1 manifest, Platform shall compute HMAC-SHA-256 over the UTF-8 RFC 8785 representation excluding only the top-level `HmacTag`.
- **R2 — Authentication.** Platform shall compare the complete supplied tag against the recomputed tag in constant time.
- **R2 — Failure.** If the manifest or tag is absent, malformed, ambiguous or mismatched, Platform shall return a non-success outcome without authenticating the manifest.
- **R4 — Exact scope.** Platform shall resolve only the reserved `system` release-manifest purpose at the manifest's exact `DigestKeyVersion`.
- **R4 — Isolation.** If the returned key has a different scope or version, Platform shall refuse verification without fallback.
- **R4 — Currentness.** If authoritative profile or key evidence is missing, stale, changed, revoked or outside its validity window at decision time, Platform shall refuse verification.
- **R2, R4 — Safe result.** Platform shall expose only a content-free verification outcome to the caller.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence separation. INV-1 — MVP and pins. INV-2 — refusals and readiness. INV-3 — safe diagnostics.
- The [Agents AD-17 manifest](../../../../../references/Hexalith.Agents/_bmad-output/initiative-agents/architecture-agents-2026-06-23-2/architecture-agents-2026-06-23-2.md#ad-17---readiness-registry-freshness-projections-and-test-gates) supplies the required fields. Do not select real versions, author decisions, expose a signing service or make a release decision. Agents 5.5 owns startup, every-readiness checks and `OpenDecision`.
- No outside service or credential is needed. Leave Dapr/OpenBao operational enrollment and Provider observation to 12.4, the installed verifier to 12.5 and authenticated Host work to 12.6. Preserve existing HMAC purpose identities and unavailable defaults. Keep both base records Uncommitted.

## Verification

Use the following single line as the canonical **test body** with no trailing newline. The public test key consists of the 32 successive octets from 0 through 31. The expected tag in hexadecimal is `2961168e356831f4d058ea45ad0b25ba29607909df38ef2a0ec5651337096c4c`. Add it as the top-level `HmacTag` for the positive case. Fixture versions, decision values and tag display are local test data. They establish no production wire convention or accepted release.

```json
{"AssuranceProfile":"SoloOperatorV1","DecisionPins":[{"AffectedEvaluations":["A","B"],"DecisionId":"fixture","DecisionVersion":"1","Outcome":"fixture"}],"DigestKeyVersion":"fixture-1","IssuedAt":"2026-12-27T00:00:00Z","ManifestVersion":"fixture-v1","OperationGateMatrixVersion":9,"ReleaseProfile":"RQ-R0","TopologyPosture":"SingleNodePilot"}
```

With a fixed instant inside both validity windows, exercise the public operation. Record requested scopes in a test double. Check the known answer independently of the implementation under test.

| Case | Input | Observable assertion |
| --- | --- | --- |
| M1 · R2/R4 | Valid body and tag, then reorder object members including nested members and vary whitespace | Both succeed. Every lookup is for the same system manifest purpose and `fixture-1`. No current-version lookup. |
| M2 · R2 | Change one decision outcome, reverse `AffectedEvaluations` from A,B to B,A, change the tag's first or last byte, or add an untagged field | Each fails. Check a valid independently canonicalized non-ASCII and escaped-string vector as well. |
| M3 · R2 | Missing document, invalid JSON, duplicate member, a correctly re-tagged body missing a mandatory AD-17 field, absent, malformed or truncated tag | Every case fails closed. No interpretation as an empty or default manifest. |
| M4 · R4 | Unknown version with a valid tag under the current alternative. For each wrong-scope case supply a tag valid under the substituted key and have the provider return that scope. Try either tenant, system observation, envelope, content-digest, private operation and export keys | Refuse each substitution. No fallback or reuse. A manifest key cannot serve existing digest or envelope operations. |
| M5 · R4 | Missing authority, expired profile, just before key validity, exactly at exclusive expiry, emergency revocation, key or profile change between resolution and final decision | Use an otherwise valid tag in every case. No verification succeeds. Include a valid control inside the window. No envelope overlap extends a revoked key. |
| M6 · R2/R4 | Provider failure containing synthetic markers for a private value and a vault location | No marker, raw manifest, tag or secret in outcomes, diagnostics or evidence. No dispatch or readiness change. |

From the Platform root, run this local acceptance command **after implementation**. Supply the new `ReleaseManifestHmacTests` class in the existing test project. The command is a development check only.

```bash
run-with-temp bash -euo pipefail -c '
  dotnet test --project tests/Hexalith.Platform.Custody.Tests/Hexalith.Platform.Custody.Tests.csproj \
    --configuration Release --artifacts-path "$TMPDIR/artifacts" \
    -p:UseHexalithProjectReferences=false -- \
    --filter-class "*ReleaseManifestHmacTests" \
    --filter-class "*PlatformAcceptedEnvelopeTimingTests" \
    --filter-class "*DaprPlatformHmacBindingTests" \
    --results-directory "$TMPDIR/results"
'
```

Require exit 0, discovery of each named class, all M1–M6 assertions passing and zero skips. Record the command, source revision, discovered counts, case outcomes and sanitized diagnostics in the story result. Report gaps explicitly. Do not run any installed verifier.

## References

- Parent — [Epic 12 requirements](../epic-enroll-the-agents-host-composition-ext-host-1.md#requirements)
- Contract — [Secrets cases](../operational-control-plane.md#secrets-cases) and [approval sources](../operational-control-plane.md#decision-sources)
- Owner inputs — [canonical form](../../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json), `mvpOperationalInputs.currentOperationalProfile`

## Notes

- High risk. An accepted wrong-purpose key would let an unrelated operation authenticate release decisions. Review the comparison path for a fixed-time primitive on equal-length tags and verify that no existing purpose identifier changed. Timing measurements alone cannot prove constant-time comparison.
