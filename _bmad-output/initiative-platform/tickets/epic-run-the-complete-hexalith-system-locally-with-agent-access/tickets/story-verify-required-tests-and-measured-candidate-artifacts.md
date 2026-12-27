---
id: 17
type: story
title: "Verify required tests and measured candidate artifacts"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R9, R10, R11, R16]
invariants: [C1, C2]
context:
  - docs/contracts/candidate-and-attachment-policy-v1.md
  - docs/contracts/test-environment-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md
after: [16]
refined: true
hitl: false
risk: high
---

# Verify required tests and measured candidate artifacts

## Description

Extend the [independently qualified tool](story-authenticate-all-three-qualifications-of-the-executing-tool.md) to prove which required tests ran and what their environment loaded. The public validator must distinguish a complete, authenticated fixture from mutually consistent fabricated documents. Only the subsequent live story may claim hosted proof.

## Requirements

- **R10 · Declaration.** BEFORE test launch, the runner shall populate `suite.declared` from the exact selected suite, configuration and nonempty required IDs verified against protected enrollment.
- **R3 · Execution.** WHEN executing the measured entry, the runner shall derive actual suite and configuration identities from the selected inputs and observed invocation.
- **R10 · Results.** WHEN inspecting the native report, the runner shall derive `suite.completion` from individually identified outcomes for that producing attempt.
- **R10 · Snapshot.** WHEN recording the first terminal outcome, the runner shall retain the original declaration and only the completion and load observations actually available at that point.
- **R9 · Independence.** WHEN receiving producer observations, the trusted workflow shall independently preserve authenticated suite and artifact records beyond the control of the tested repository and its processes.
- **R5 · Origin.** WHEN evaluating each expected artifact, the verifier shall match its Release origin and content to the independent inventory, private producer output or lock-verified released dependency.
- **R5 · Consumption.** WHEN evaluating the final profile, the verifier shall require every enrolled artifact, entry assembly, consumer role and observed content hash to match its independent expectation.
- **R16 · Client.** WHEN validating the client role, the verifier shall accept only the enrolled run-scoped McpCli process loading the expected candidate bytes.
- **R9 · Verdict.** WHEN validating the pending decision, the gate shall require the independent aggregate digest plus an exact per-artifact ID and digest map for the same attempt.
- **R11 · Refusal.** IF required evidence is absent, inconsistent or foreign, THEN the public validator shall reject it with a named condition identifying the offending test or artifact where known.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope. The [epic decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#candidate-qualification) apply throughout.
- Freeze a deterministic digest encoding for the approved suite definition, actual measured entry, effective configuration and ordered unique required set. Include the native selector and test ID mapping. Derive declared and executed values independently. Reject discovery alone, summary counts alone, caller-provided reports and mutable post-run replacements. Preserve the runner’s bounded report inspection and redaction.
- Retain the protected originals separately from the submitted descriptor and result. Bind proof to repository, module, decision, exact revision, workflow run, attempt, job, owner, environment, tool, catalog instance and profile. Verify protected capture and provenance before supplying the independently held values to validation. A checksum next to candidate-writable JSON is insufficient.
- Reconcile the issued inventory, archive hashes, loaded assembly bytes and dependency image digests. Preserve all earlier loads. Use measured Linux managed process observations for services, private reader, composed gateway, McpCli and tests. Require all enrolled consumers and the existing minimum roles for candidate artifacts. Contracts and `other` need all three roles. Server, extension and service need `composed-host`. Tool needs `mcpcli`. Test needs `tests`. Missing support blocks qualification. No substitution by build, restore, generated input digest or version string.
- Preserve immutable v1 schemas, first outcomes, separate deadlines, attachment rules and cleanup. Candidate evidence still needs a passed result, ready isolated real services, successful startup tasks, the three tool authorities, the latest pending decision and explicit no-reuse lineage.

## Verification

| Case | Input | Required observation |
| --- | --- | --- |
| R3, R10 · Required set | For N unique required IDs compare the protected declaration, original descriptor, measured invocation, inspected TRX and terminal snapshot. | Identical suite, configuration and set identities. Exact individual ID equality. Required = executed = completed = passed = N > 0. Failed = skipped = 0. |
| R10, R11 · Negative suite | Empty set, duplicate, missing, extra, skipped, failed or replaced ID at the same count, wrong selector, changed configuration, foreign report, absent completion or interrupted launch. | Every case refuses. Never invent completion on startup failure, timeout, withdrawal or cancellation. |
| R5, R16 · Loads | Exercise the full matrix. Change one DLL or archive at the same version, hide a load, change a role, inject a frozen client, duplicate an entry or alter a noncandidate pin. | Exact coverage succeeds only in the positive fixture. Every mutation names the artifact. Verify a missing gateway cannot be satisfied by the reader. |
| R9, R11 · Retention | Change both submitted documents consistently. Replace just the aggregate, one member hash or the producer record, or replay a prior attempt’s records. | Independently fetched original proof rejects each case, even if submitted digests agree. Losing producer authority blocks acceptance. |
| R9 · End to end | Exercise the public validation command with all authenticated test authorities, then remove each authority separately. | One complete fixture succeeds. Each removal fails closed. No-request runs remain `baseline-only` and cannot pass this command. |

Supply the live story with the exact validation command, protected capture method, digest test vectors and a machine-checkable comparison report for the entire matrix.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [blocked candidate result](story-prove-candidate-artifact-identity-in-ci-evidence-result.md#consumer-decision).
- Contracts — [suite and artifact bindings](../../../../../docs/contracts/test-environment-v1.md#shared-bindings), [producer responsibilities](../../../../../docs/contracts/test-environment-v1.md#candidate-artifact-production) and [lineage and completion](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md#evidence-reuse-and-lineage).
- Input — [selected package mapping](story-run-the-dedicated-suite-through-one-candidate-mapping.md#verification).

## Notes

- High risk. A coherent fabricated pair of documents can conceal wrong bytes. Also check a late second profile cannot erase earlier loads or borrow the first report.
- Extend Builds `TestEnvironmentDescriptorWriter`, `TestResultWriter`, `SelectedNativeTestReport` and `NativeTestExecutor`. Preserve the existing `CandidateArtifactMap.EvidenceIdentity` calculation and per-assembly output in `candidate-producer.json`. Provide independently authenticated `ArtifactEvidenceIdentity` and `ArtifactContentIdentities` to `CandidateGateConfiguration`. Never reconstruct trusted values from the submitted result.
- 3.16 authenticates the original executor before suite and producer checks. Extend the public CandidateRunnerTests.ValidateResultAuthenticatesOriginalExecutorAsync matrix and clear candidate-observation-authentication-unavailable only after independent capture passes.
