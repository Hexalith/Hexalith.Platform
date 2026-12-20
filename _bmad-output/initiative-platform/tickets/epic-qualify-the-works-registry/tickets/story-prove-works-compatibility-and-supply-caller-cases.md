---
id: 10
type: story
title: "Prove Works compatibility and supply caller cases"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/candidate-and-attachment-policy-v1.md]
after: [1]
refined: true
hitl: false
risk: high
---

# Prove Works compatibility and supply caller cases

## Description

**Offline engineering only**

**Repository owner** · Works · Server and owner verification

Works supplies verified typed cases for the caller exercise and a repeatable compatibility report for the selected writer.

Requires [13.1 · Existing caller adapters](story-authorize-a-development-ui-caller-across-works-restarts.md).

## Requirements

- **E13-REQ-01 — Cases:** Works shall supply valid typed payloads for all twenty catalog intents under the existing public command policy.
- **E13-REQ-01 — Sequence:** For each start, Works shall verify the independent task, parent and child sequence against valid aggregate state.
- **E13-REQ-02 — Compatibility:** The owner rehearsal shall compare the selected historical and candidate binaries in both directions.
- **E13-REQ-06 — Refusal:** IF any frozen vector, validator, catalog or protected ingress check differs unexpectedly, THEN Works shall withhold writer clearance.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Create task, assign, claim, create separate parent, request one child | Valid tenant and binding values, matching subject, aggregate, domain and message identities. Use q131-s1 and q131-s2 addresses from proposal 1. |
| Four allowed and sixteen excluded intents, parented Create and altered addresses | Use valid owner shapes, not empty bodies. Check address before payload access, public shape before dispatch and all six trusted-leg restrictions. |
| Historical and successor readers in isolated processes | Report four historical shapes, eleven new types, frozen bytes, missing fence refusal, six occurrence vectors, validators and catalogs in both directions. Record expected incompatibilities and exclude old readers. |
| Changed baseline or missing vector | Fail the report with source and vector identifiers. Keep harness and fixture signing refused. |

Verify by running the following checks in Works under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
dotnet test --project tests/Hexalith.Works.UnitTests/Hexalith.Works.UnitTests.csproj -c Release --artifacts-path "$TMPDIR/works" -- --filter-class Hexalith.Works.UnitTests.RegistryUiCommandPolicyTests --minimum-expected-tests 1
dotnet test --project tests/Hexalith.Works.IntegrationTests/Hexalith.Works.IntegrationTests.csproj -c Release --artifacts-path "$TMPDIR/golden" -- --filter-class Hexalith.Works.IntegrationTests.SchemaEvolution.WorkTreeGoldenTests --minimum-expected-tests 1
python3 -B scripts/verify-registry-g5.py --offline --candidate "$(git rev-parse HEAD)" --output "$TMPDIR/g5"
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Use `RegistryUiCommandPolicy`, Works Contracts, `WorkTreeGoldenTests` and `docs/work-tree-shape-guard.md`. Check in a reproducible G5 driver using the historical Works baseline `7e7d622e746625ea7df54068b8acf1de0dd7a47a` and explicit candidate inputs. Recover the exact baseline from owner history and verify it before comparison. Never depend on an untracked rehearsal script. Deliver value-free case definitions and expected outcomes for the confidential driver to instantiate in memory. Keep topology decisions in Works. Do not enable `WorksAppHostSmokeHarness` or change domain semantics. Repeat G5 with the final released inputs.

High risk. Malformed inputs could simulate a policy denial. Also round-trip every excluded type through its real serializer before counting it.
