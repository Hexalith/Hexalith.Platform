---
id: 16
type: story
title: "Qualify the isolated Development infrastructure"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md, docs/works-development-catalog-profile.md, docs/contracts/candidate-and-attachment-policy-v1.md]
after: [15]
refined: true
hitl: true
risk: high
---

# Qualify the isolated Development infrastructure

## Description

**Infrastructure authorization required**

**Repository owner** · Platform · infrastructure operator with EventStore and Works

An authorized operator verifies the exact candidate on the isolated VM and supplies component evidence for a separate caller decision.

Requires [13.15 · Align and qualify the exact Registry source selection](story-align-and-qualify-the-exact-registry-source-selection.md).

## Requirements

- **E13-REQ-01 — Authorization:** The operator shall restrict infrastructure changes to the signed host, trust, probe and cleanup scope.
- **E13-REQ-01 — Validation:** The operator shall verify the approved endpoint topology and actual provider configuration on the selected VM.
- **E13-REQ-02 — Recovery:** The independent cleanup job shall demonstrate removal after cancellation, owner loss, reboot and expiry.
- **E13-REQ-06 — Storage:** IF the exact Dapr component fails any required consistency or isolation check, THEN the operator shall withhold caller readiness.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

The board hold and the protected decision are separate. Verify both before acting. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Authenticated infrastructure scope and completed source gates | Reserve the approved isolated Linux VM, verify clock, private DNS, browser and server trust, peer identities, issuer port and tooling. Verify absence of the selected tenant and competing writers. |
| Disposable component probes only | Confirm Keycloak discovery, profile restrictions and TLS plumbing without approving the selected caller. Record provider and configuration digests. Leave interactive handoff and real subject checks to the live exercise. |
| Restricted archive on state.redis v1 via Dapr | Prove atomic receipt and version writes under interruption, both TTLs, immediate strong reads, ordinary replacement, receipt deletion and eventual version expiry. Test concurrent updates, missing or expired receipts, outage, replay and zero unrelated reads. |
| Independent drills and teardown | Verify recovery through protected readback after each interruption. Confirm two empty isolated scopes can be prepared. Remove disposable probes. Inventory any explicitly authorized retained infrastructure through final closure. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). These commands are gated. New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B infrastructure/works-registry/prepare.py --components-only
(cd "$EVENTSTORE_ROOT" && dotnet test --project tests/Hexalith.EventStore.Server.LiveSidecar.Tests/Hexalith.EventStore.Server.LiveSidecar.Tests.csproj -c Release --artifacts-path "$TMPDIR/component" -- --filter-class Hexalith.EventStore.Server.LiveSidecar.Tests.Commands.RestrictedArchiveComponentTests --minimum-expected-tests 1)
python3 -B eng/verify_works_registry_readiness.py --stage infrastructure --output "$EVIDENCE/infrastructure"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

**Human gate.** The infrastructure owner approves only the exact machine changes and component tests in the [infrastructure card](../../../../../docs/implementation/story-13-1-approval-templates.md). Require candidate readiness, signed scope and independent recovery first. Use the same images, runtime hash, Dapr options, ACLs, TTL, and peer policies planned for the exercise. Require the exact configuration in the EventStore fixture, no fallback to its default container. Include the owner's `TrustedEffectPersistenceTests` report separately. Recheck G1 and AD-26 before distributed integration and Works G5 before a new writer. No caller provisioning, actual run realm, Works writer or business dispatch. Never promote probe data into either start.

Run the protected preparation command in Platform, the explicitly scoped component suite in the prepared EventStore copy and the read-only check back in Platform. Always arrange independent cleanup before invoking any probe. Missing protected scope must refuse before fixture initialization.

High risk. A substitute store could hide transactional differences. Also alter the component digest and verify refusal before the first probe.
