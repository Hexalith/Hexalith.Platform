---
type: epic
title: "Deliver the Agents operational control plane (post-MVP)"
parent: "initiative-platform"
covers: ["R4", "R5"]
sources:
  - _bmad-output/initiative-platform/initiative-platform.md
  - _bmad-output/initiative-platform/archive-v6/epics.md
  - _bmad-output/initiative-platform/prd-platform-2026-09-27/prd-platform-2026-09-27.md
  - _bmad-output/initiative-platform/sprint-change-proposal-2026-12-08-remove-advanced-custody/sprint-change-proposal-2026-12-08-remove-advanced-custody.md
  - ../agents/_bmad-output/initiative-agents/tickets/epic-live-governed-setup-and-honest-readiness/evidence/story-5-26-owner-commitments-2026-12-27.md
  - ../agents/_bmad-output/initiative-agents/external-dependency-register.md
  - /mnt/data/EXT-SECRETS-BASE-1-scope-approved-2026-12-27.md
  - /mnt/data/EXT-HOST-BASE-1-scope-approved-2026-12-27.md
  - docs/implementation/story-5-4-coupled-delivery-2026-10-25/owner-decisions.json
companions:
  - operational-control-plane.md
after: ["epic-develop-a-module-against-its-minimum-environment", "epic-test-modules-against-real-services-locally-and-in-ci"]
refined: true
risk: high
---

# Deliver the Agents operational control plane (post-MVP)

## Description

**2026-12-27 · Scope approved · Both Platform records Uncommitted · No execution authorized.** Agents needs trustworthy operational secrets and an authenticated host for RQ-R0. Platform supplies two separately verifiable components. The [owner contract](operational-control-plane.md) defines the acceptance cases, missing inputs and sequence. [Story 12.3](tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md) is the first independent development task.

## Outcome

Agents can check two independent owner receipts against one compatible installation before considering Story 5.26. Each dependency earns availability separately. No release decision follows from this epic alone.

## Requirements

- **R1 (AR-51)** — Platform shall validate the Agents owner declaration against the existing post-MVP enrollment schema.
- **R2** — Platform shall authenticate a SoloOperatorV1 release manifest only under its dedicated reserved-system key.
- **R3** — Platform shall enforce the approved current trusted-envelope profile on every issue or verification.
- **R4** — Platform shall isolate operational key use by tenant, purpose and version through Dapr-backed OpenBao 2.6.2.
- **R5** — When Agents requests Provider resolution, Platform shall return only the authenticated reference's observation state and UTC observation time.
- **R6** — Platform shall supply an independent installed-component verifier for `EXT-SECRETS-BASE-1`.
- **R7** — When composing the Agents DomainService and UI, Platform shall bind authenticated ingress to current operation-specific authority.
- **R8** — If the private registrar cannot prove first use or an exact retry, Platform shall stop before target construction.
- **R9** — Before returning a classified denial, Platform shall confirm one durable content-free observation in the replicated spool.
- **R10** — On recovery, the restricted worker shall reconcile each accepted observation to exactly one recorded security event before acknowledgement.
- **R11** — While the spool is unavailable or undrained, Platform shall withhold tenant-access and audit readiness.
- **R12** — Platform shall supply an independent installed-component verifier for `EXT-HOST-BASE-1`.
- **R13** — Platform shall reconcile the selected owners' source, resolved packages and loaded artifacts against one immutable R0 installation.
- **R14** — Until the named maintainer explicitly accepts all nine fields for an ID in the Agents register, Platform shall treat that ID as Uncommitted.
- **R15** — If the exact installed target lacks a current passing owner Level 4 receipt, Platform shall withhold the availability handoff for that ID.

## Constraints

- **C1 (parent C4)** — Platform shall compose the owners' contracts through the existing Aspire model and Dapr boundary.
- **C2 (parent C5)** — Platform shall distinguish local evidence, exact-source CI, installed owner proof and consuming release qualification.

## Invariants

- **INV-1** — Platform shall preserve the seven-module MVP, dependency pins, environment isolation, recovery duties and Memories erasure continuity.
- **INV-2** — Platform shall preserve existing readiness gates, runtime refusals and legacy qualification contracts.
- **INV-3** — Platform shall exclude private material, content, personal data and vault locations from observable diagnostics and evidence.

## Story Coverage Matrix

All active stories inherit C1, C2 and INV-1 through INV-3. [Build order and dependencies](tickets/tickets.toml) distinguish code dependencies from [authority to run](operational-control-plane.md#commitment-and-execution).

| Story | Checkable result | Requirements | Needs |
| --- | --- | --- | --- |
| [12.3](tickets/story-verify-solooperatorv1-manifests-with-a-dedicated-system-key.md) | Offline manifest authentication and purpose isolation | R2, R4 | No installed dependency |
| 12.4 | Current Dapr secrets and opaque Provider observation | R3–R5 | 12.3 |
| 12.5 | Executable Secrets verifier and its owner submission | R6, R13, R14 | 12.4 |
| 12.1 | Owner-reviewed dependency declaration only | R1 | Epic 3 and Agents review |
| 12.6 | Authenticated composition and private first use | R7, R8 | 12.1, 12.4 |
| 12.7 | Replicated denial, restricted drain and recovery | R9–R11 | 12.6 |
| 12.8 | Executable Host verifier and its owner submission | R12–R14 | 12.7 |
| 12.9 | Cross-owner installation match and Level 4 receipts | R13–R15 | 12.5, 12.8 and per-record gates |

## Done when

- The reviewed declaration composes the owner services on the selected installation. A clean candidate identifies the exact artifacts loaded in each process.
- The Secrets owner can reproduce all [Secrets cases](operational-control-plane.md#secrets-cases) with the registered command. The receipt binds current grants, key versions and observation outcomes.
- The Host owner can reproduce all [Host cases](operational-control-plane.md#host-cases). Persisted state proves one first use, one event per accepted denial and correct readiness after recovery.
- Reviewers can independently verify both register decisions and live Level 4 receipts against the same target. Substituting a package, profile, receipt or authority blocks use. Record outstanding consumer gates separately.

## Boundaries

Keep Agents opt-in. The MVP remains EventStore, Tenants, Parties, Folders, Projects, McpCli and Memories. No new UI, domain implementation, substitute AppHost, provider SDK in application code or change to dependency pins. No Provider inference or content execution in R0. Content Vault binding belongs behind the separate R1b gate.

The [December withdrawal](../../sprint-change-proposal-2026-12-08-remove-advanced-custody/sprint-change-proposal-2026-12-08-remove-advanced-custody.md) stands. Keep R16–R22, D1/D2, F2/F3 and deferred RQ-R2 closed, including advanced protection, history custody, governance, deletion signing, export and erasure. Preserve FR-34 and all existing data obligations.

## References

- Parent — [Platform initiative](../../initiative-platform.md), R4/R5 and C3–C5
- Contract — [Operational cases, source reconciliation and owner records](operational-control-plane.md)
- Existing host — [Composition and verification modes](../../../../docs/ext-host-1-agents-composition.md)
- Historical scope — [v6 breakdown](../../archive-v6/epics.md), AR-51 and the withdrawn coupled outcome

## Notes

- Dropped: 12.2, coupled EXT-HOST-1 and EXT-SECRETS-1 Live delivery, on 2026-12-08. Keep its entry, receipt and old qualification evidence as history. It never passed or supplied either base record.
- Source conflict: The former epic outcome, deployment profile checks and Full verifier require the original protection cohort. The canonical form also retains custody coupling for Human evidence. Neither route proves a base dependency.
- Decision: 2026-12-27. Apply the approved base scopes on separate paths. Preserve the legacy contract unchanged. Only the new Parties identity contract may supply fresh Human evidence independently of history. No upstream product or screen change is needed.
- Decision: 2026-12-27. Keep completed Epics 1 and 2 as declaration and real-service prerequisites. Keep the whole Epic 3 gate on 12.1 and thus on Host composition. Independent Secrets work needs no MVP host. No Epic 12 build is in flight.
- Decision: 2026-12-27. Split manifest authentication from operational access so the missing key purpose can be tested now. Keep replay ahead of denial recovery because they share admission. Each component needs its own executable verifier before the final comparison. Agents declaration review can proceed alongside Secrets preparation. Only 12.3 is refined for development.
- Decision: 2026-12-27. Treat the EventStore catalog divergence as a target selection issue. Require [package and runtime evidence](operational-control-plane.md#one-installation) before relying on compatibility. No approval, date or receipt transfers from Story 5.4.

## First implementation prompt

```text
$bmad-agent-dev Implement only Platform Story 12.3, “Verify SoloOperatorV1 manifests with a dedicated system key.” Read the refined ticket and Epic 12’s operational-control-plane.md. Use the existing Platform HMAC contracts, synthetic keys and a fixed clock. Verify RFC 8785 bytes excluding HmacTag with the exact reserved-system manifest key and constant-time HMAC-SHA-256 comparison. Run the ticket’s Release checks for M1–M6 and record sanitized results. Preserve pins, all readiness gates, both Uncommitted records and dropped Story 12.2. No live access, deployment, credential or register changes, advanced custody, RQ-R2 work or push.
```
