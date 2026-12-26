---
type: "epic"
title: "Run the complete Hexalith system locally with agent access"
parent: "initiative-platform"
covers: ["R1", "R2", "R4", "R12"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: ["epic-develop-a-module-against-its-minimum-environment", "epic-test-modules-against-real-services-locally-and-in-ci"]
risk: "medium"
status: "in-progress"
---

# Run the complete Hexalith system locally with agent access

## Description

A developer starts all seven MVP modules together with one command. They run through the Platform-composed `eventstore` host with extension packages, a run-scoped catalog, a local realm generated from the realm contract and the synthetic tenant. The local McpCli CLI and stdio MCP discover and execute agent-eligible operations and refuse everything else. CI candidate evidence proves exactly which artifacts were loaded. The epic closes with the SM-1, SM-2 and SM-3 evidence stories across all seven modules.

## Outcome

The seven-module target and connected McpCli behavior are proven locally. SM-1–3 are evidenced.

## Requirements

- R1 (parent R1; FR-1): Start the complete local environment. A developer can start the MVP module set and its required supporting components through Platform.
- R2 (parent R2; FR-2): Debug the active module checkout. A developer can run and debug a domain module (Tenants, Parties, Folders, Projects) from that module's workspace using Platform and only the components specified by the module configuration. EventStore, Memories, and McpCli must be directly declared in Platform and run and debugged from source in the Platform workspace; this is an enrollment requirement, not a claim that every declaration already exists.
- R3 (parent R4; FR-4): Provision real-service integration tests locally and in CI. A developer or automated CI workflow can provision the configured environment through Platform and execute integration tests against its real services.
- R4 (parent R12; FR-12): Access enabled-module operations in the selected environment. A user can discover and invoke the commands and queries published by enabled modules through McpCli, subject to the user's permissions in the selected environment. In the MVP, McpCli executes only operations that their owning module declares eligible for agent use; operations restricted to a module UI or requiring human confirmation remain available only through that UI.
- R5 (AR-5): (AD-4) *Active-root source identity:
- R6 (AR-6): (Local tool and readiness) the tool provides stable `run`, `down`, `test` and `debug` commands. Startup follows the FR-4 deadline and override rules, and the tool records actual startup duration, readiness and effective deadline.
- R7 (AR-7): (AD-13) *Composed EventStore host:
- R8 (AR-11): (Catalogs) *Routing catalog:
- R9 (AR-12): (AD-5) *CI integration:
- R10 (AR-14): Test environment descriptor and result contract* (Platform-defined, implemented in `hexalith-module`): run and owner identity, expected and loaded artifact identities, candidate revision or baseline-only label, attachment holds and withdrawn outcomes. It precedes fixture migration and any candidate or attachment evidence.
- R11 (AR-16): Enforce the [candidate evidence and attachment policy v1](../../../../docs/contracts/candidate-and-attachment-policy-v1.md) in the runner and descriptor contract. A merge requires the committed result for its exact head/base pair. Each new merge or release decision needs its own run. Attachment holds default to 30 minutes and have a four-hour maximum.
- R12 (AR-25): (AD-6) *Identity realms and admission:
- R13 (AR-26): (AD-14) *Calling surfaces:
- R14 (AR-27): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R15 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R16 (AR-47): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R17 (AR-48): (Connected McpCli owned work) amend McpCli's availability, token, actor, profile-source, source-mapped Contracts manifest and publication contracts. Migrate its test AppHost to the AD-10 descriptor, with no new `Parties.Aspire`. Prove digest compatibility, served eligibility, freshness and token renewal before FR-12 acceptance.
- R18 (AR-50): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R19 (AR-62): First shared versions:* dependencies owned outside Platform that module adoption waits for.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- The seven-module target and connected McpCli behavior are proven locally. SM-1–3 are evidenced.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [3-2](../../../implementation-artifacts/evidence/3-2)
- retained evidence — [3-3](../../../implementation-artifacts/evidence/3-3)
- retained evidence — [story-3-6](../../../implementation-artifacts/evidence/story-3-6)

## Notes

- Waits on epic-develop-a-module-against-its-minimum-environment because Use the minimum composition and source mapping.
- Waits on epic-test-modules-against-real-services-locally-and-in-ci because Use the run-owned lifecycle and published candidate-and-attachment policy.
- Decision: 2026-12-26. Returned Stories 3.7 and 3.8 from review to `in-progress`: Slice 1 landed in `Hexalith.McpCli` `v6.0.4`, while Slices 2–3 (PKCE/keyring token source, EventStore actor/surface attestation, and live 7-module proofs waiting on Story 3.6) remain open in `deferred-work.md`.
