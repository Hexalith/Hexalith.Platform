---
id: 30
type: story
title: "Qualify and deliver the exact candidate executor"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R3, R5, R9, R10, R11]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, eng/lifecycle-qualification/README.md, eng/candidate-consumer/README.md, eng/tool-qualification/README.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-enroll-one-consumer-and-prove-a-live-candidate-decision-result.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-prove-candidate-artifact-identity-in-ci-evidence-result.md]
after: [28, 29]
refined: true
hitl: true
risk: high
---

# Qualify and deliver the exact candidate executor

## Description

**Repositories** · Hexalith.Builds owns executor release, adoption and protected distribution. Hexalith.Platform owns integration qualification, acceptance and the active index. Hexalith.Parties supplies the reference. Hexalith.Memories and Hexalith.CiCd own the exact consumer and managed caller.

**Depends on** · 3.28, 3.29.

Consume 3.28 and 3.29. The owners independently authorize protected issuers, exact-source releases, managed delivery, signing custody and publication of public records. Preserve the inactive caller through handoff. No publication or settings authority follows from this ticket.

## Requirements

- **R9** · AFTER the inactive freeze, Builds shall verify successful exact-source CI and the authentic published successor containing the reviewed workflows.
- **R5** · WHEN staging the final scope, Platform shall verify the same released CLI and Tooling bytes against the exact Platform, Parties and owner lock identities.
- **R3** · BEFORE issuing integration qualification, Platform shall verify fresh 3.28 evidence for this exact released executor.
- **R10** · WHEN issuing records, the protected authorities shall authenticate Builds adoption, integration qualification and Platform acceptance in that order.
- **R11** · WHEN distributing approved public inputs, Builds shall deliver the reviewed policy and three original signed ZIPs in one protected commit.
- **R11** · IF any publication, measurement or required read is stale, absent or inconsistent, THEN the verifier shall withhold readiness for 3.18.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Preserve the [Epic 3 decisions](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#recovery-order-for-all-seven-modules) and historical evidence.

## Verification

Repeat 3.20 alignment and 3.25 reference preparation on the final release. Check the final Platform release and Memories and CiCd source checks. Deliver the missing protected issuer jobs using the existing helpers. If any frozen input changes, return to 3.29 before releasing. Verify separate origins, evidence digests, pinned keys, successful issuer attempts and active publication for each kind before advancing. See [issuance order](../../../../../eng/tool-qualification/README.md#issuance-order). Run local refusals from Platform with sibling Builds.

```bash
run-with-temp python3 -B eng/tool-qualification/test_records.py -v
run-with-temp python3 -B -m unittest discover -s tests/contracts -p 'test_*.py'
jq '.records | keys' eng/tool-qualification/active.v1.json
```

Only the corresponding authorized issuer runs its command with independent verified inputs and a fresh external `$OUTPUT` each time. Use the Builds root for the first command and Platform for the others. Recheck or repeat the full 3.28 campaign on those exact bytes before the second command.

```bash
python3 -IB Tools/tool-qualification/adopt.py "$OUTPUT"
python3 -IB eng/tool-qualification/platform_records.py integrationQualification "$OUTPUT"
python3 -IB eng/tool-qualification/platform_records.py platformAcceptance "$OUTPUT"
```

The empty index and synthetic tests cannot pass. Require the exact signed AppHost and EventStoreHost members. After acceptance repeat independent production twice at the reviewed worker path with fresh private caches and compare archive, DLL, runtimeconfig and deps hashes. Confirm publication of `memories.policy.json`, `buildsAdoption.zip`, `integrationQualification.zip` and `platformAcceptance.zip` per [hosted delivery](../../../../../eng/tool-qualification/README.md#hosted-delivery). Require verification with scoped job access to the four files, branch, index, origins and artifact metadata. A maintainer's read is insufficient. Verify refusal of changed bytes, redirects, revoked records and a wrong executor. Keep actual deployment approval and the live candidate verdict in 3.18.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).

## Notes

- High risk. Inspect the public files for private material before delivery. Expose only the public verification inputs to the isolated worker through a read-only mount. Prove the real job reads and rootless isolation before caller activation.
