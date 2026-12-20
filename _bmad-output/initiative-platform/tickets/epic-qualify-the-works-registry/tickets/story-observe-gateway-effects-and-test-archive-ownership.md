---
id: 9
type: story
title: "Observe gateway effects and test archive ownership"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md]
after: [1]
refined: true
hitl: false
risk: high
---

# Observe gateway effects and test archive ownership

## Description

**Offline engineering only**

**Repository owner** · EventStore · Gateway and Server

The caller exercise receives independent counts and heads for restricted requests and a repeatable component check for the exact archive store.

Requires [13.1 · Existing caller adapters](story-authorize-a-development-ui-caller-across-works-restarts.md).

## Requirements

- **E13-REQ-01 — Correspondence:** The dedicated gateway shall authorize status only for the current enrolled version of a permitted submission.
- **E13-REQ-01 — Observation:** The owner observer shall correlate each fixed case with protected read counts, dispatches, appends and persisted heads.
- **E13-REQ-06 — Isolation:** IF a request lacks authority, THEN the gateway shall prevent privileged reads, dispatches and appends.
- **E13-REQ-06 — Uncertainty:** IF acceptance lacks confirmed status ownership, THEN the gateway shall report accepted-status-unavailable without a poll or retry promise.
- **E13-REQ-06 — Completeness:** IF observations are incomplete, THEN the observer shall withhold the case result.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Allowed submit, corresponding poll and authorized page | Calibrate observer on actual successful paths. Distinguish metadata lookups from payload, status and stream reads. Compare before and after heads. |
| Unrelated enrollment, legacy or expired receipt, overlapping ordinary replacement | Zero unrelated payload or status reads, including between lookup and fetch. Denial leaves heads unchanged. |
| Interrupted transaction, store failure, replay and replacement fixtures | All-or-nothing receipt/version, strong receipt, payload and status reads, both TTLs, atomic ordinary replacement and receipt deletion, superseded version expiry. |
| Unknown dispatch outcome or missing counter | No successful poll inference, retry or passing evidence. No payload, raw receipt or identity in reports. |

Verify by running the following checks in EventStore under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
dotnet test --project tests/Hexalith.EventStore.Contracts.Tests/Hexalith.EventStore.Contracts.Tests.csproj -c Release --artifacts-path "$TMPDIR/contracts" -- --filter-class Hexalith.EventStore.Contracts.Tests.Effects.EffectIdentityCodecTests --minimum-expected-tests 1
for suite in Authorization.RestrictedHumanGatewayTests Commands.DaprCommandArchiveStoreTests Commands.DaprCommandStatusStoreTests Actors.TrustedEffectReceiptTests Commands.TrustedEffectRetentionGateTests
do
  dotnet test --project tests/Hexalith.EventStore.Server.Tests/Hexalith.EventStore.Server.Tests.csproj -c Release --artifacts-path "$TMPDIR/es" -- --filter-class "Hexalith.EventStore.Server.Tests.$suite" --minimum-expected-tests 1
done
dotnet build tests/Hexalith.EventStore.Server.LiveSidecar.Tests -c Release --artifacts-path "$TMPDIR/sidecar"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Work in the EventStore successor. Reuse `RestrictedHumanGateway`, `CommandStatusOwnership`, `DaprCommandArchiveStore` and `DaprCommandStatusStore`. Instrument the real restricted paths with bounded counters keyed by run/start/case. Supply a read-only observation method for the approved observer identity, outside the UI grant. Bind to committed heads independently of caller responses. Preserve ordinary stores and evaluate concurrent replacement at each boundary. Repair any observed mismatch within EventStore.

Extend the LiveSidecar fixture with an explicitly selected `Commands.RestrictedArchiveComponentTests` suite for the exact run-owned Dapr configuration and image digests, including interrupted writes, TTL and immediate readback. Compile it only here. Supply the G1 and AD-26 test inventory for later qualification. No local container or synthetic result counts as provider evidence.

High risk. A denial after a privileged read would falsely pass. Also suppress a positive observation and require the entire run to fail.
