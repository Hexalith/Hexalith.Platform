---
title: 'Observe gateway effects and test archive ownership'
type: feature
ticket: 9
created: '2026-12-24'
status: built
baseline_revision: '339addc25d9ca3e971a29498136d21979b21c9f3'
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces** · E13-REQ-01, E13-REQ-06

A denied poll can still read a replacement's status. The caller also lacks independent evidence of reads and writes. Bind polling to the enrolled execution and measure each fixed case at the gateway and storage boundaries.

## Boundaries & Constraints

**Always** · INV-1 preserve existing authority checks. INV-2 keep observation opt-in and isolated. INV-3 report only bounded case references, decisions, counts and head comparisons. INV-4 keep receipt enforcement in EventStore and use the existing Dapr stores. Preserve ordinary behavior and working changes.

**Never** · No listeners, provisioning, deployment, writer, publication, race, commit or push. Keep 13.2 and Step 5b on hold. Leave Works cases to 13.10, package binding to 13.11, driver integration to 13.12 and authorized provider execution to 13.16.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Error handling |
| --- | --- | --- | --- | --- |
| E13-REQ-01 | Calibration | Permitted submit, poll and page | Measure actual dispatch, distinct reads and committed events against both heads | Withhold incomplete run |
| E13-REQ-06 | Denial | Wrong grant, target, enrollment, stale or legacy receipt | Zero unrelated protected reads, dispatches and appends, stable heads | Deny before access |
| E13-REQ-01 | Replacement | Ordinary write between lookup and fetch | Only current enrolled version can authorize status | Refuse stale results |
| E13-REQ-06 | Uncertainty | Lost dispatch outcome or missing ownership | No retry or poll promise | Only confirmed acceptance can return `accepted-status-unavailable` |
| INV-3 | Missing evidence | Suppressed positive counter or unavailable head | Withhold the entire run | No identity, receipt or payload in diagnostics |

</frozen-after-approval>

## Code Map

Paths below use the EventStore root. Gateway links the HTTP sources in `src/Hexalith.EventStore`. Its `Authorization/RestrictedHumanGateway.cs` validates the immutable payload and rereads the receipt. `Controllers/CommandStatusController.cs` then reads a mutable message key. In `src/Hexalith.EventStore.Server`, `Pipeline/SubmitCommandHandler.cs` also looks up status during replay. `Actors/AggregateActor.cs` exposes committed sequence through `GetStreamMetadataAsync`.

## Tasks & Acceptance

- [x] In `Commands/{CommandStatusOwnership,DaprCommandArchiveStore,DaprCommandStatusStore}.cs` under the Server project and the corresponding store interfaces, bind status reads to the execution version. Preserve strong reads, atomic replacement and ordinary keys. Cover replay and reconciliation in the handler and both command controllers.
- [x] Extend `Authorization/RestrictedHumanGateway.cs` with bounded host-selected run, start and case scopes. Count actual archive, status, `Controllers/StreamsController.cs` and `Commands/CommandRouter.cs` calls. Compare independent actor heads on the isolated targets before and after each case.
- [x] Extend `tests/Hexalith.EventStore.Server.Tests/Authorization/RestrictedHumanGatewayTests.cs` and `Commands/DaprCommand{Archive,Status}StoreTests.cs` with the matrix, overlapping replacement at each boundary, store failures, interrupted writes, replay and suppressed calibration.
- [x] Add `tests/Hexalith.EventStore.Server.LiveSidecar.Tests/Commands/RestrictedArchiveComponentTests.cs` and its fixture. Require explicit selection, approved run scope, exact state.redis v1 configuration, runtime and image digests before probing. Document G1 and AD-26 inventory beside the suite, including separately gated trusted effect persistence.

**Acceptance criteria**

- E13-REQ-01 WHEN the approved observer reads a case, the gateway shall distinguish metadata, payload, status and stream reads independently of caller responses.
- E13-REQ-06 IF the UI or another identity requests observations, the observer shall refuse access.
- E13-REQ-01 WHEN an enrolled write is interrupted, the store shall expose both receipt and version or neither.
- E13-REQ-01 WHEN a write commits, immediate strong reads shall resolve the corresponding data.
- E13-REQ-01 WHEN an ordinary replacement commits, the receipt shall disappear atomically.
- E13-REQ-01 WHEN the configured lifetimes elapse, both keys and superseded versions shall expire.

## Implementation Notes

EventStore now assigns an execution-specific status address and preserves it through the actor transport, checkpoints, advisory repair and publication drain. Older receipts cannot authorize polling. An unowned cached execution cannot issue a new receipt. The protected host measures fixed requests across both starts. The component suite requires independently approved and measured scopes.

The historical bundle, prerequisite, Platform and Works trees and eight guard hashes matched. The EventStore successor includes subsequent packaging and unrelated tests. Platform changed the verifier, Registry binding and preview composition. Requalify all successors before live use.

## Plan Change Log

## Review Triage Log

| Quick finding | Verdict | Route | Evidence |
| --- | --- | --- | --- |
| Failed drain advisory | high | patch | AggregateActor writes the version address but omits Domain. Matches rejects the resulting terminal record. |
| Reserved admission | high | patch | SubmitCommandHandler checks ownership before the recovery block. An exception there strands a new reservation. |
| Replay version | high | patch | The reconstructed execution skips the nullable version check, admitting a second archive with identical command bytes. Carry the original internal version through the existing result. |
| Partial counts | high | patch | The three metadata and one payload minimum admits a fresh submission missing an observed read. Require exact path counts. |
| Case correspondence | high | patch | The two start selections can diverge and a replay can replace the calibrated version. Enforce the selected sequence, target and version. The protected driver owns the identity and inputs of each negative control in 13.12. |
| Deadline | medium | patch | MeasureAsync passes no linked cancellation to the request delegate. Propagate the existing deadline. |
| Operator files | high | patch | Mode checks allow runner-owned inputs and ancestors. Exclude runner ownership before reading. |
| Interrupted writes | high | patch | The transport drops a completed response. Exercise interruption during the real write as well as response loss. |
| Joined Platform mocks | high | outside 13.9, address in 13.11 | The Platform mediator supplies legacy ownership and no confirmation. The frozen intent assigns joined package binding to 13.11. |

## Design Notes

Use fixed host-authorized targets and one active case per isolated scope. A final equality check alone cannot prevent an unrelated read. Keep protected fetches version-specific and recheck ownership before returning. Never infer zero from absent counters.

## Verification

Run the [ticket commands](story-observe-gateway-effects-and-test-archive-ownership.md#verification) with SDK 11.0.100 and cached packages in direct-only copies under `run-with-temp`. Require discovery and zero failures or skips in EffectIdentityCodecTests, RestrictedHumanGatewayTests, both Dapr store classes, TrustedEffectReceiptTests and TrustedEffectRetentionGateTests. Build LiveSidecar in Release only. Keep provider qualification, exact-source CI and owner approval outstanding.

The six ticket classes passed 23, 43, 12, 36, 27 and 18 tests respectively with zero skips. LiveSidecar compiled with no warnings or errors and did not run. Additional offline regression checks passed 20 contract and 379 server tests. The matrix includes replacement at five poll boundaries, interruption and expiry, unrelated replay, unknown dispatch, suppressed calibration on each start and redaction. These results cover the uncommitted changes only.

After the quick review, the eight EventStore corrections passed the full rerun. Regression coverage includes a single suppressed read, a superseding identical version, reservation recovery and the domain on a failed drain. The component suite also checks interrupted upload and independent ownership of projected inputs. The Platform mock correction belongs to 13.11. The reviewed EventStore diff has SHA-256 `22d416b8cdcc1543c15993a00d99660346595efaba58b1b0a050ba82e83a39cd`. No commit or provider execution was authorized.
