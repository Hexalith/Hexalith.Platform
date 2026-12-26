---
type: "epic"
title: "Develop a module against its minimum environment"
parent: "initiative-platform"
covers: ["R2", "R3"]
sources: ["_bmad-output/initiative-platform/archive-v6/epics.md", "_bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md"]
after: []
risk: "medium"
status: "done"
---

# Develop a module against its minimum environment

## Description

The Parties developer runs and debugs their checkout from the Parties workspace, with Platform as a direct submodule, against exactly the servers the Parties declaration lists (EventStore, Tenants and Memories) as real services. EventStore, Memories and McpCli developers do the same from the Platform workspace. Breakpoints and source edits reach the running code, only direct references are initialized, and failures name the missing dependency. The mechanism is proven on the reference composition; SM-2 across all four domain workspaces closes in Epic 3.

## Outcome

The reference workspace runs the declared minimum with direct-source debugging. Source/package identity, readiness and failure checks pass.

## Requirements

- R1 (parent R2; FR-2): Debug the active module checkout. A developer can run and debug a domain module (Tenants, Parties, Folders, Projects) from that module's workspace using Platform and only the components specified by the module configuration. EventStore, Memories, and McpCli must be directly declared in Platform and run and debugged from source in the Platform workspace; this is an enrollment requirement, not a claim that every declaration already exists.
- R2 (parent R3; FR-3): Run the developer-defined minimum environment. A module developer can define the servers required for development and testing in the module configuration, and Platform uses that configuration to compose the minimum environment.
- R3 (AR-1): Historical September stack pins.* Current checkout identities come from the [SDK](../../../../global.json), [AppHost](../../../../apphost.cs), [tool manifest](../../../../.config/dotnet-tools.json) and [CLI requirements](../../../../README.md#requirements). The independently dated 4.5 probe used Aspire 13.6.4. Stories 2.10 and 2.14 govern tool acceptance. The original seed was:
- R4 (AR-2): Brownfield facts to resolve:
- R5 (AR-3): (AD-1) *One composition model:
- R6 (AR-4): (AD-1 Chart) *Chart rules:
- R7 (AR-5): (AD-4) *Active-root source identity:
- R8 (AR-6): (Local tool and readiness) the tool provides stable `run`, `down`, `test` and `debug` commands. Startup follows the FR-4 deadline and override rules, and the tool records actual startup duration, readiness and effective deadline.
- R9 (AR-7): (AD-13) *Composed EventStore host:
- R10 (AR-8): (Module declaration) *Declaration schema:
- R11 (AR-9): (Startup task lifecycle) scopes are per-start verify (idempotent), once-per-environment creation, recovery (in dependency order) and operator-only. Creation tasks never rerun on upgrade, rollback, restore or DR. Population- or authority-creating tasks are operator-only in hosted environments.
- R12 (AR-10): (AD-9) *Dapr boundary:
- R13 (AR-46): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R14 (AR-47): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R15 (AR-49): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R16 (AR-50): Retain the architecture obligation recorded in the Additional Requirements inventory.
- R17 (AR-53): First Platform-accepted tool version* (Builds with Platform):
- R18 (AR-54): First local enrollment* (Platform with EventStore and Commons): ratify the local mTLS, per-receiver ACL and scoped-component convention, and record the canonical ServiceDefaults and Aspire Dapr package set.

## Constraints

- C1 (parent C4): Platform composes owner capabilities and respects declared owner boundaries.
- C2 (parent C5): Preserve case-specific evidence requirements and distinguish preparation or local checks from acceptance.

## Done when

- The reference workspace runs the declared minimum with direct-source debugging. Source/package identity, readiness and failure checks pass.
- The original epic evidence and acceptance scope in the v6 breakdown are covered, with every required owner prerequisite evidenced.

## Boundaries

- Do not claim acceptance from migration status or a local check.

## References

- parent — [initiative-platform.md](../../initiative-platform.md)
- v6 breakdown — [epics.md](../../archive-v6/epics.md)
- retained evidence — [1-10](../../../implementation-artifacts/evidence/1-10)
- retained evidence — [1-11](../../../implementation-artifacts/evidence/1-11)
- retained evidence — [1-12](../../../implementation-artifacts/evidence/1-12)
- retained evidence — [1-13](../../../implementation-artifacts/evidence/1-13)
- retained evidence — [epic-1-retro-2026-10-22](../../../implementation-artifacts/evidence/epic-1-retro-2026-10-22)
- retained evidence — [epic-1-retro-remediation](../../../implementation-artifacts/evidence/epic-1-retro-remediation)
- retained evidence — [story-1-7](../../../implementation-artifacts/evidence/story-1-7)

## Notes

- Retrospective: [Epic 1 retrospective, accepted-with-open-items closure override (2026-12-26)](epic-develop-a-module-against-its-minimum-environment-retrospective.md).
- Parked: R4, R6 — v6 AR-2 (fixed ports and scheduler volume) and AR-4 (AD-1 Helm chart rules) are owned and satisfied by Epic 2 Story 2.3 (done) and Epic 4 Story 4.5 (done).
- Decision: 2026-12-26. Closed Epic 1 (`done`) with user approval after reconciling all retrospective items: all 13 stories are `done`; F1 (`WorkspaceRootResolver.StandaloneIdentity`) and F2 (enrollment handoff docs/tests) landed in `bbce2af3`/`82877edf`; open Platform items (Audit Item 7 failed-run key cleanup and F4 reference declaration matrix 6→7 server-count drift) are converted to [Backlog 3](../../../backlog/bug-clean-up-failed-run-keys-and-fix-declaration-matrix-count.md); F3 (Parties catalog fallback) and F6 (Tenants `parties GET /ready` deploy ACL) remain tracked external owner deferrals; F5 (SM-2 runtime-tuple verification) is carried on Story 3.11.
