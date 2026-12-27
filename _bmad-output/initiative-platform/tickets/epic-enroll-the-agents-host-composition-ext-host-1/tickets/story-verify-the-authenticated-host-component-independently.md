---
id: 8
type: story
title: "Verify the authenticated Host component independently"
parent: epic-enroll-the-agents-host-composition-ext-host-1
covers: [R12, R13, R14]
invariants: [C1, C2, INV-1, INV-2, INV-3]
context: [docs/ext-host-1-agents-composition.md, _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/operational-control-plane.md, _bmad-output/initiative-platform/tickets/epic-enroll-the-agents-host-composition-ext-host-1/EXT-HOST-BASE-1-owner-response-2026-12-27.md]
after: [7]
refined: false
hitl: false
risk: high
---

# Verify the authenticated Host component independently

## Description

After 12.7, give the Platform Maintainer one command that can verify installed Host admission and denial recovery through authenticated ingress. Show how a reviewer can distinguish a complete persisted result from an in-process test or a component-only Full report. Prepare a separate nine-field submission for `EXT-HOST-BASE-1`. Acceptance and live execution remain separate owner actions.

## Requirements

- **R12 — Invocation.** Platform shall supply a versioned executable installed check with a literal invocation, clean working directory, tool prerequisites and sanitized immutable input references.
- **R12 — Coverage.** When asked for an offline preflight, the verifier shall enumerate every [Host case](../operational-control-plane.md#host-cases) with its real transport, required dependencies and observable pass condition.
- **R12 — Independence.** The verifier shall provide an out-of-process success path for this ID independent of bundled qualification.
- **R12 — Refusal.** If the case plan or any required input is incomplete, stale, substituted, self-approved or bundled, then the verifier shall refuse before any live effect.
- **R12 — Persistence.** If any first use or accepted denial lacks its required authoritative end state, then the verifier shall reject the result.
- **R12 — Replication.** If the observed topology fails the accepted placement or failure model, then the verifier shall reject the result.
- **R13 — Provenance.** Platform shall identify the active roots, toolchain, resolved Release dependencies and immutable artifacts selected for this submission.
- **R13 — Drift.** If any loaded identity differs from the accepted installation, then the verifier shall reject the result.
- **R14 — Submission.** Platform shall return all nine fields with an exact target, owner-supported date for consumable evidence and executable verification contract for separate approval.
- **R14 — Authority.** Unless the named owner invokes the registered command for this accepted ID at the exact target with the pinned inputs, the verifier shall block live effects.
- **R14 — Dependencies.** If any exercised dependency fails the [execution rules](../operational-control-plane.md#commitment-and-execution), the verifier shall stop before live effects.
- **R14 — Status.** While any field or explicit dated acceptance with its source is missing, Platform shall report `Uncommitted`.
- **R14 — Reacceptance.** If the owner, artifact, target, behavior, command or evidence level changes, then Platform shall treat the record as `Uncommitted` until renewed acceptance.
- **R12 — Receipt.** When the installed check finishes, the verifier shall emit a sanitized component receipt with harness, environment, target and input digests, timestamps, case outcomes and persisted end state with sanitized evidence links.
- **R12 — Completeness.** If any required result is skipped, failed, simulated or refusal-only, then the verifier shall withhold a passing receipt.

## Invariants & Boundaries

- C1 — owner contracts. C2 — evidence separation. INV-1 — MVP and pins. INV-2 — legacy refusals and readiness. INV-3 — safe diagnostics.
- Keep the Host opt-in. Preserve all UI policies, FR-34 and the system catalog refusal. Do not exercise unqualified Secrets or Parties to prove Host. No self-acceptance, register mutation, access change or consumer execution.

## Verification

Run the delivered preflight from its documented directory in an isolated offline workspace. Use synthetic input and receipt variants. Compare the inventory to the linked cases and check invocation, exit status, refusal reason and zero live calls. Trace the executable from its public entry point to each real transport and persisted-state assertion. Reject any stub, unconditional refusal or synthetic success path presented as installed verification. No live run is required for this submission.

| Case | Input | Observable result |
| --- | --- | --- |
| A · R12, R13 | Clean pinned harness and complete synthetic plan | Offline inventory covers two tenants, UI and gateway authority, replay races, lost acknowledgements, replica loss, daily load, restart, exact drain and readiness. No availability claim. |
| B · R12, R13 | Change one bundle, gateway ACL, signing profile, storage epoch or package at a time. Remove or skip one case. | Preflight exits nonzero with the affected requirement identified. An observed mismatch also fails receipt review. |
| C · R14 | Missing date, self-certified plan, old cohort, wrong owner, missing dependency or Committed-only peer without registered joint authority | Refuse execution. An unaccepted draft remains Uncommitted. A peer's state alone never grants run authority. |
| D · R14 | Model an owner with passing Available peers, then mutually dependent Committed peers with a separately approved and registered joint plan. Change one participant, target, input, command, order or pass criterion. | Both valid plans clear offline eligibility checks. Each altered plan fails before execution. No external calls or decision writes. |
| E · R12 | Supply only process-local proof, a single local replica, missing private ACLs, a renewed replay deadline, duplicate daily event or readiness before drain | Reject each variant. Require independent first-use and spool-to-event inspection across restart. |
| F · R12, R13 | Tamper with a receipt, inject synthetic private markers or remove a persisted observation | No passing receipt. No marker in output or retained evidence. |
| G · R13, R14 | Inspect the submission against the [owner response](../EXT-HOST-BASE-1-owner-response-2026-12-27.md) | An independent reviewer can resolve each public reference, reproduce the package comparison and trace the date to owner windows. Changing an accepted target or command requires fresh acceptance. Flag any missing field without filling it from local results. |

## References

- Parent — [Epic 12 requirements](../epic-enroll-the-agents-host-composition-ext-host-1.md#requirements)
- Contract — [Owner prerequisites](../operational-control-plane.md#owner-prerequisites) and [one installation](../operational-control-plane.md#one-installation)
- Inputs — [Platform owner form](../../../../../docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json), `mvpOperationalInputs`

## Notes

- High risk of accepting local evidence. Reject a replayed component-only Full receipt labeled as an installed Host result.
