---
id: 16
type: story
title: "Authenticate all three qualifications of the executing tool"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R9, R10, R11]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [15, '1.9', '2.10']
refined: true
hitl: false
risk: high
---

# Authenticate all three qualifications of the executing tool

## Description

Give the [protected consumer](story-authenticate-the-issuer-and-opt-in-candidate-workflow.md) three independently verifiable sources of authority for its executing tool. Implement the issuers and verifier with isolated test records. Actual production records must bind the eventual delivered binaries before the live candidate runs.

## Requirements

- **R10 · Measurement.** BEFORE allocation, the runner shall measure the executing CLI version and canonical binary manifest identity covering the actual CLI and Tooling assemblies.
- **R9 · Adoption.** WHEN Builds verifies policy implementation at an exact tool and workflow release, its trusted producer shall issue a `buildsAdoption` record with the policy conformance results.
- **R9 · Integration.** WHEN Platform verifies applicable reference integration and lifecycle results, its qualification producer shall issue a distinct `integrationQualification` record for the tested tool and scope.
- **R9 · Acceptance.** WHEN Platform accepts the independently qualified tool under its release and catalog rules, its acceptance producer shall issue a separate `platformAcceptance` record bound to that release.
- **R11 · Authenticity.** WHEN resolving each record, the verifier shall authenticate the expected issuing repository, protected workflow identity, immutable source, successful run and attempt, record kind, artifact identity and digest against an independently provisioned trust policy.
- **R10 · Applicability.** WHEN populating each v1 qualification, the runner shall bind the authenticated `referenceId`, exact tool version, tool content identity and policy identifier to the measured executor.
- **R10 · Preservation.** WHEN snapshotting a terminal result, the runner shall preserve all original tool binding values unchanged, including on partial startup and cleanup retries.
- **R11 · Recheck.** WHEN validating evidence, the decision gate shall independently resolve all three records against the original executor and current applicability before returning a tool verdict.
- **R11 · Refusal.** IF any required record is unavailable, unauthenticated, ambiguous, revoked, superseded or inapplicable, THEN the gate shall deny candidate acceptance with a stable `HXP301` condition.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- The trusted record lookup is external to candidate-controlled code, environment overrides and submitted documents. Fix a versioned encoding and independently pinned issuer identities. Resolve immutable run, attempt and artifact IDs through fresh authenticated provenance checks. Verify bytes and any issuer signatures before interpreting contents. Reject duplicate kinds, untrusted redirects and a reused record relabelled for another role.
- Builds adoption covers the actual runner and approved workflows. Platform integration covers the applicable released reference composition, lifecycle and hosted success, failure and cancellation evidence with exact cleanup, tool and catalog bindings. Platform acceptance verifies release provenance, package integrity, supported range and accepted tuple. Preserve any stricter prerequisite. No candidate can issue its own prerequisite.
- Keep established reference qualification separate from candidate selection. Parties remains excluded as a candidate. Earlier lifecycle records retain their actual versions. Neither a release signature, version pin, passing tuple, owner approval nor a green check alone establishes these three claims.
- The closed v1 documents carry the measured tool identity and qualification references. Keep the underlying authority records external. Unavailable proof stays `not-yet-populated`. Preserve the offline reader, the policy-adoption threshold for attachment and all other acceptance gates.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R9, R10 · Positive | Three separate authenticated test issuers or purposes, matching binary manifest and verified evidence chains. | The measured digest is reproducible from both binaries in ordinal order. The descriptor and terminal result contain the same three applicable references. The tool check alone succeeds. |
| R11 · Substitution | Replace either binary at the same version. Swap proof kinds, origin, workflow, artifact bytes, run attempt, policy or scope independently. | Each change refuses, including a valid signature from the wrong authority or a different release. |
| R10, R11 · Independence | Supply complete self-asserted JSON, owner approval, only the 6.25.0 adoption receipt or a missing authority. Change status between launch and validation. | No candidate acceptance. Unavailable references stay explicit. Baseline diagnostics and existing attachment tests retain their dispositions. |
| R9 · Bootstrap | Try to issue Platform acceptance before reference qualification or use the candidate’s own pass as its prerequisite. | No applicable record is issued. Fixture issuers are unusable in production. |

Retain the producer commands, trust configuration, test vectors and refusal matrix. Demonstrate the public validator reaches the remaining suite and producer checks with authentic test records. Do not remove the last refusal until every required authority is checked.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Policy — [required descriptor and result handoff](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md#required-descriptor-and-result-handoff) and [shared bindings](../../../../../docs/contracts/test-environment-v1.md#shared-bindings).
- Platform — [CI qualification execution](../../../architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ci-qualification-execution) and [reference lifecycle scenarios](../../../archive-v6/epics.md#story-210-qualify-the-runner-lifecycle-on-the-reference-composition).

## Notes

- High risk. Self-authenticated qualification would approve an untested executor. Also validate an unchanged original run after replacing the validator’s local tool to prove the validator never substitutes its own identity.
- In Builds, `ExecutingToolIdentity.Capture` already hashes the actual binaries. `ToContract` leaves the three records unavailable. `CandidatePolicyValidator.ValidateAcceptanceAsync` ends in `tool-qualification-authentication-unavailable`. Replace that unconditional refusal with positive authenticated checks and retain the refusal for unavailable authority.
