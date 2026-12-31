---
title: "Record SM-2 evidence across every workspace"
ticket: 11
status: blocked
interactive: false
review: "medium"
baseline_revision: "1f67b050a759b5e7cd5ed77d6f5eafed9e348231"
blocked_at: "2026-12-31"
blocked_reason: "No minimum environment reached readiness. Domain adoption, Tenants and Parties debugger proof, and live composition evidence remain open."
---

# Story 3.11 · SM-2 remains open

[Workspace evidence](../../../../../evidence/story-3-11-platform/2026-12-31/README.md) · [Measured identities and outcomes](../../../../../evidence/story-3-11-platform/2026-12-31/observations.json) · [Diagnostic excerpts](../../../../../evidence/story-3-11-platform/2026-12-31/diagnostics.txt)

## Verification & AC Proof

Line references use the evidence README. Local diagnostic observations confer no candidate, hosted or operational acceptance.

| ID | Implementation (file:line) | Executed Test / Command | Observed Result |
| --- | --- | --- | --- |
| SM-2 | README.md:3 | Attempted the local debug entry point for all seven modules | Zero ready environments. All seven rows open. |
| R2 | README.md:7 | Compared roots, direct gitlinks, HEADs, nested markers and owner declarations | Five roots, 66 matching direct checkouts and zero initialized children. |
| R24 · FR-2 | README.md:33 | netcoredbg on Debug executables before and after reversible edits | Five breakpoint and output pairs. Tenants and Parties NOT VERIFIED. |
| R25 · FR-3 | README.md:9 | Followed each pinned manifest’s dependencies and enabled app IDs | Tenants omits Memories. Live minimum selection and readiness NOT VERIFIED. |
| each of the Tenants, Parties, Folders and Projects workspaces | README.md:23 | Local tool restore, adoption and debug from each domain root | Missing tool, producer mismatch, missing binding and Aspire conflict respectively. Only Folders and Projects reached isolated executable probes. |
| only direct root-declared dependencies | README.md:56 | Compared Git indexes with .gitmodules and checked direct HEADs before and after probes | Direct-only initialization verified. Loaded dependency identities in ready services NOT VERIFIED. |
| EventStore, Memories and McpCli in the Platform workspace | README.md:29 | Validated three direct owner manifests, ran debug and tested source markers | Assembly conflict before startup. Two isolated server proofs and one run-scoped CLI proof. |
| any module that has not adopted | README.md:31 | Compared human and JSON adoption results | Four failed checks in each format. Tenants required direct Platform diagnostics. No owner sign-off inferred. |

## Review

Independent medium two-pass review checked the five root trees, owner manifests, server bindings, runner cleanup, logs and acceptance criteria. One confirmed issue concerned reproduction timing. The instructions now capture mappings and launch McpCli during startup because failure cleanup removes the workspace before the runner returns.

Rechecked the seven manifest hashes and declared closures, 66 direct references, six terminal failure records, ten breakpoint hits, five paired source hashes and all evidence links. The source check uses Git checkout filters for CRLF files. All eight supplemental server builds reported zero warnings and errors. The file AppHost pin verifier passed. Ready compositions, owner acceptance and exact-source CI remain NOT VERIFIED. No pins, owner sources or operational decisions changed.
