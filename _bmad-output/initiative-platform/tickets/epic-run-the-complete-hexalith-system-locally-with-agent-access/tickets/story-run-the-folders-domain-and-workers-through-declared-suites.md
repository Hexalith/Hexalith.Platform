---
id: 26
type: story
title: "Run the Folders domain and workers through declared suites"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R7, R10]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-1-evidence-for-the-complete-local-environment-result.md, docs/domain-module-enrollment.md]
after: [24, '1.13']
refined: true
hitl: true
risk: high
---

# Run the Folders domain and workers through declared suites

## Description

**Repositories** · Hexalith.Folders owns worker and domain suites and the parity fixture. Hexalith.Platform and Hexalith.Memories own the verified configuration. Hexalith.CiCd owns Stage 1 and managed delivery.

**Depends on** · 3.24, 1.13.

Consume the 3.24 tenant task, 3.22 binding and 1.13 kit. Both owners review the pending Folders handoff. Preserve the supported workers exception.

## Requirements

- **R2** · WHEN validating adoption, Folders shall resolve only its declared closure with the reviewed tool and declarative dependencies.
- **R3** · BEFORE isolated Contracts tests, Folders shall build the Release parity oracle generator.
- **R7** · WHEN the minimum becomes ready, Platform shall expose the Folders adapters through the single gateway.
- **R10** · WHEN running each new suite, Folders shall observe domain and worker effects in the same descriptor-owned environment.
- **R3** · IF Stage 1 rejects the source, THEN CiCd shall withhold integration credit.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace Folders
dotnet build tests/tools/parity-oracle-generator/Hexalith.Folders.ParityOracleGenerator.csproj -c Release --disable-build-servers
isolated_project
validate_owner
declared_pair
```

Declare one source and one package suite replacing `HXC002`. Verify all parity tests including the 76 initial failures. Check the nine-server closure against the current declaration, a real folder operation and resulting worker observation. Exercise missing Memories binding (`HXP020`) separately. Recheck selectors, subscriptions and tool alignment. Reproduce Stage 1 bot subject-case rejection of `aca84a6c` in CI 52290530388. Require managed guard success without disabling lint or rewriting history.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).
- Adoption — [domain enrollment](../../../../../docs/domain-module-enrollment.md).

## Notes

- High risk. A ready domain may hide stopped workers. Stop a worker in an isolated negative case and check readiness fails.
