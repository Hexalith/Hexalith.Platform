---
id: 24
type: story
title: "Run Tenants with Memories and the synthetic tenant"
parent: epic-run-the-complete-hexalith-system-locally-with-agent-access
covers: [R2, R3, R10, R14]
invariants: [C1, C2]
context: [_bmad-output/initiative-platform/success-measures.md, docs/contracts/candidate-and-attachment-policy-v1.md, docs/contracts/test-environment-v1.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-2-evidence-across-every-workspace-result.md, _bmad-output/initiative-platform/tickets/epic-run-the-complete-hexalith-system-locally-with-agent-access/tickets/story-record-sm-1-evidence-for-the-complete-local-environment-result.md, docs/domain-module-enrollment.md]
after: [22, 5, '1.13']
refined: true
hitl: true
risk: high
---

# Run Tenants with Memories and the synthetic tenant

## Description

**Repositories** · Hexalith.Tenants owns the declaration, test suites and resilience hook. Hexalith.Platform owns registration. Hexalith.CiCd owns managed delivery under its 1.23 migration.

**Depends on** · 3.22, 3.5, 1.13.

Build on 3.22, the 1.13 kit and the 3.5 tenant task. The Tenants and Platform maintainers review the previously missing registration handoff.

## Requirements

- **R2** · WHEN validating adoption, Tenants shall resolve its own accepted tool with EventStore and Memories in the declared minimum.
- **R14** · WHEN the minimum starts, Tenants shall record one successful idempotent synthetic tenant task per environment.
- **R10** · WHEN running either new profile, Tenants shall use the descriptor for both tenants and tenants-api.
- **R3** · WHEN validating the exact owner revision, Tenants shall pass isolated tests, real-service checks and the after-integration gateway hook.
- **R2** · IF Memories is only a gitlink, THEN the adoption check shall reject the incomplete declaration.

## Invariants & Boundaries

- C1 — owner boundaries. C2 — evidence scope.
- Apply the [shared owner checks](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row) in full. Keep SM-2, SM-3 and candidate acceptance separate.

## Verification

Use the shell functions and isolation procedure in [Verifying an owner row](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#verifying-an-owner-row). Retain local and exact-source CI results separately.

```bash
owner_workspace Tenants
isolated_project
validate_owner
declared_pair
dotnet test --project tests/Hexalith.Tenants.IntegrationTests/Hexalith.Tenants.IntegrationTests.csproj -c Release -- --filter-method Hexalith.Tenants.IntegrationTests.TenantsApiGatewayResilienceTests.ProductionGatewayHasOneScopedStandardPipelineAndPreservesOtherClients
```

Add one source and one package suite for tenant creation and readback. Verify the declaration, tool pin, hosting inventory, selectors and subscriptions in both formats. Replace the missing CLI and unresolved v6.27.0 producer with the supported tuple. No borrowed Platform CLI. Reproduce the hook failure from CI 52938435821 on its recorded SHA before comparing the current source.

## References

- Parent — [Epic 3 requirements](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#requirements) and [recorded blockers](../epic-run-the-complete-hexalith-system-locally-with-agent-access.md#evidence-at-the-stop).
- Evidence — [success measures](../../../success-measures.md) and the 2026-12-31 SM-3 observations for Story 3.12.
- Contracts — [test environment](../../../../../docs/contracts/test-environment-v1.md) and [candidate and attachment policy](../../../../../docs/contracts/candidate-and-attachment-policy-v1.md).
- Adoption — [domain enrollment](../../../../../docs/domain-module-enrollment.md).

## Notes

- High risk. Downstream work relies on tenant isolation. Verify two environments cannot see each other's tenant state.
