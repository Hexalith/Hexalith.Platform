---
id: 5
type: story
title: "Verify the operational Secrets component independently"
parent: epic-enroll-the-agents-host-composition-ext-host-1
covers: [R6, R13, R14]
invariants: [C1, C2, INV-1, INV-2, INV-3]
context: [_bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md, docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json, _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/EXT-SECRETS-BASE-1-owner-response-2026-12-27.md]
after: [4]
refined: false
hitl: false
risk: high
---

# Verify the operational Secrets component independently

## Description

After 12.4, give the Platform Maintainer one command that can verify the operational adapter through real Dapr and OpenBao without launching Host or the protection cohort. Cover the Agents observer and the manifest contract in the same inventory. Prepare a separate nine-field submission for `EXT-SECRETS-BASE-1`. Acceptance and live execution remain separate owner actions.

## Requirements

- **R6 — Invocation.** Platform shall supply a versioned executable installed check with a literal invocation, clean working directory, tool prerequisites and sanitized immutable input references.
- **R6 — Coverage.** When asked for an offline preflight, the verifier shall enumerate every [Secrets case](../operational-control-plane.md#secrets-cases) with its real transport, required dependencies and observable pass condition.
- **R6 — Independence.** The verifier shall provide an out-of-process success path for this ID independent of bundled qualification.
- **R6 — Refusal.** If the case plan or any required input is incomplete, stale, substituted, self-approved or bundled, then the verifier shall refuse before any live effect.
- **R6 — Authority.** If current inventory or effective workload access cannot be independently confirmed, then the verifier shall reject the result.
- **R6 — Observation.** If a Provider result lacks fresh authenticated scope, then the verifier shall reject any positive classification.
- **R13 — Provenance.** Platform shall identify the active roots, toolchain, resolved Release dependencies and immutable artifacts selected for this submission.
- **R13 — Drift.** If any loaded identity differs from the accepted installation, then the verifier shall reject the result.
- **R14 — Submission.** Platform shall return all nine fields with an exact target, owner-supported date for consumable evidence and executable verification contract for separate approval.
- **R14 — Authority.** Unless the named owner invokes the registered command for this accepted ID at the exact target with the pinned inputs, the verifier shall block live effects.
- **R14 — Dependencies.** If any exercised dependency fails the [execution rules](../operational-control-plane.md#commitment-and-execution), the verifier shall stop before live effects.
- **R14 — Status.** While any field or explicit dated acceptance with its source is missing, Platform shall report `Uncommitted`.
- **R14 — Reacceptance.** If the owner, artifact, target, behavior, command or evidence level changes, then Platform shall treat the record as `Uncommitted` until renewed acceptance.
- **R6 — Receipt.** When the installed check finishes, the verifier shall emit a sanitized component receipt with harness, environment, target and input digests, timestamps, case outcomes and persisted end state with sanitized evidence links.
- **R6 — Completeness.** If any required result is skipped, failed, simulated or refusal-only, then the verifier shall withhold a passing receipt.

## Invariants & Boundaries

- C1 — owner contracts. C2 — evidence separation. INV-1 — MVP and pins. INV-2 — legacy refusals and readiness. INV-3 — safe diagnostics.
- Keep the Dapr boundary. No Provider inference, persisted Host replay, decision issuance or advanced custody. No self-acceptance, register mutation, access change or consumer execution.

## Verification

Run the delivered preflight from its documented directory in an isolated offline workspace. Use synthetic input and receipt variants. Compare the inventory to the linked cases and check invocation, exit status, refusal reason and zero live calls. Trace the executable from its public entry point to each real transport and persisted-state assertion. Reject any stub, unconditional refusal or synthetic success path presented as installed verification. No live run is required for this submission.

| Case | Input | Observable result |
| --- | --- | --- |
| A · R6, R13 | Clean pinned harness and complete synthetic plan | Offline inventory covers envelope limits, redispatch, tenant and system purposes, M1–M6, grant readback, rotation, revocation and all five observer outcomes. No availability claim. |
| B · R6, R13 | Change one image, policy, trust anchor, profile byte, version window or package at a time. Remove or skip one case. | Preflight exits nonzero with the affected requirement identified. An observed mismatch also fails receipt review. |
| C · R14 | Missing date, self-certified plan, old cohort, wrong owner, missing dependency or Committed-only peer without registered joint authority | Refuse execution. An unaccepted draft remains Uncommitted. A peer's state alone never grants run authority. |
| D · R14 | Model an owner with passing Available peers, then mutually dependent Committed peers with a separately approved and registered joint plan. Change one participant, target, input, command, order or pass criterion. | Both valid plans clear offline eligibility checks. Each altered plan fails before execution. No external calls or decision writes. |
| E · R6 | Substitute the export manifest key, a reversed operator grant, a positive observation with stale scope or a retained October inventory | Reject each variant. Require separate system purposes and independent effective access readback. |
| F · R6, R13 | Tamper with a receipt, inject synthetic private markers or remove a persisted observation | No passing receipt. No marker in output or retained evidence. |
| G · R13, R14 | Inspect the submission against the [owner response](../EXT-SECRETS-BASE-1-owner-response-2026-12-27.md) | An independent reviewer can resolve each public reference, reproduce the package comparison and trace the date to owner windows. Changing an accepted target or command requires fresh acceptance. Flag any missing field without filling it from local results. |

## References

- Parent — [Epic 12 requirements](../epic-enroll-the-agents-host-composition-ext-host-1.md#requirements)
- Contract — [Owner prerequisites](../operational-control-plane.md#owner-prerequisites) and [one installation](../operational-control-plane.md#one-installation)
- Inputs — [Platform owner form](../../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json), `mvpOperationalInputs`

## Notes

- High risk of false availability. Verify that a receipt from a different harness digest cannot be reused.
