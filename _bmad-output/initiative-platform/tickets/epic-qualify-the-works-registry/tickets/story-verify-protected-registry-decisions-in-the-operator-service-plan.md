---
title: 'Verify protected Registry decisions in the operator service'
type: feature
ticket: 4
created: '2026-12-20'
status: built
baseline_revision: '1c9481ea230458343e00eda42349faf972236b0b'
route: full
route_source: pinned
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
review_loop_iteration: 0
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md, _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md]
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

The confidential caller needs a current, independently verified run selection. A local Linux operator handler will validate the three protected approvals on each request and privately return the existing Identity record only on agreement.

## Boundaries & Constraints

**Always:** Preserve INV-1 role, issuer, subject, tenant and grant restrictions, INV-2 Development isolation and all activation guards, INV-3 value-free diagnostics and INV-4 owner boundaries. Use only inert fixtures in isolated verification.

**Never:** No signer enrollment, real inputs, Keycloak operations (13.5), channels or listeners (13.6), provisioning, workloads, publication, writer, deployment or race. Keep 13.1 open, 13.2 and Step 5b held. Leave other plans, owner inputs, bindings and locks intact.

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected behavior | Failure handling |
|---|---|---|---|---|
| E13-REQ-01, INV-1 | Protected selection | Three separate signatures, one independently approved selection | Return all twelve WorksRegistryRun fields with distinct IDs and exact proposal 1 scope | Withhold on any drift |
| E13-REQ-01, INV-2 | Shared holder | Same holder enrolled for two purposes | Require each role, signature and namespace | Reject reuse, swapped purpose or caller trust |
| E13-REQ-01, INV-4 | Effective window | Current approvals and evidence | Intersect intervals, cap at 60 minutes from execution decision and 300 seconds per access | Deny future or expired selection |
| E13-REQ-06, INV-1 | Currency | Withdrawal, supersession, restart or register replacement | Require one current protected generation | No stale decision or mixed read |
| E13-REQ-06, INV-3 | Malformed input | Worksheet, unsafe file, unknown, blank, duplicate or nonfinite field | Deny before returning a record | No path, subject, raw bytes or tool output |

</frozen-after-approval>

## Code Map

- `eng/admin-exposure/prepare.py` signed_input supplies the detached ssh-keygen pattern. Use bounded private snapshots and Registry namespaces. Keep admin trust separate.
- `src/Hexalith.Platform.Identity/WorksRegistryRunAuthority.cs` defines the record and limits. `WorksRegistryEnrollment.cs` enforces positive access lifetime and canonical issuer and tenant. Neither needs modification.
- The [cards](../../../../../docs/implementation/story-13-1-approval-templates.md) define envelope, role bindings and release dependencies. The [proposal](../../../../../docs/implementation/story-13-1-operator-decision.md) fixes endpoints, controls and addresses.

## Tasks & Acceptance

- [x] `infrastructure/works-registry/operator_service.py` — implement a callable reader with fixed protected inputs outside source. Validate ownership, physical paths, size, pinned principals and exact signatures before parsing decisions. Bind digests to the expected source, components, policies, ordinary subject mapping and execution dependencies.
- [x] `infrastructure/works-registry/operator_service.py` — recheck current index, revocations and UTC at completion, retain withdrawal and supersession across restarts, and isolate the fixture-only CLI from operational trust.
- [x] `infrastructure/works-registry/decision_fixtures.py` and `test_decisions.py` — exercise the actual verifier using disposable signed inputs, including malformed signed cards, unsafe files, clock boundaries, mid-read replacement, rollback and redaction.
- [x] `tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Decisions.cs` — deserialize an inert private output with the real WorksRegistryRun contract and compare every field.

**Acceptance criteria**

- E13-REQ-01 WHEN only the expected selection and all approvals agree, the handler shall return an immutable run for the approved interval.
- E13-REQ-06 WHEN any protected prerequisite is withdrawn or lost, the next request shall yield no run even in a fresh process.
- E13-REQ-06 IF verification mode receives operational input, it shall refuse with a constant result.

## Implementation Notes

The current Platform baseline includes concurrent plan changes only since initial inspection. Preserve all existing changes and shared indexes. Leave implementation in this checkout, unstaged. No commits, pushes or remote operations. Verification must use run-with-temp, direct-only scratch copies, cached dependencies and SDK 11.0.100 (select the installed patch in a disposable .NET root). The eight current hashes, historical bundle and prerequisite, Platform and Works trees, current Builds comparison, standalone refusal and 118 baseline Identity tests passed.

Implemented the four files above. The only operational argument to read_run is the reserved run ID. It uses root-owned protected selections, a current register and an independent append-only history of up to 64 generations. History durability and rollback protection are operator prerequisites. The isolated fixture namespace uses disposable Ed25519 keys and a fixed UTC clock. No live trust was read or enrolled.

The three ticket checks passed with 21 Python and 119 Release Identity tests, zero skips. The fixture command returned registry-fixture-passed-nonqualifying. Both historical and current guard hashes, the Builds comparison and inert pre-launch refusal passed. Current Works pin 8132a7583f6bd6a84d9ce32a6b2cd400cf35f12e includes the caller baseline and differs from the historical pin c64fd8387379d8ab3fe06978d135f79d5032e7f5. No pin change or candidate qualification.

After review all four findings were corrected. The three ticket checks passed again on Linux with SDK 11.0.100, including 24 Python tests, 119 Release Identity tests and zero skips. The eight guards and pin check still passed, and the standalone access command refused with no evidence directory. All results are offline only.

## Plan Change Log

## Review Triage Log

The quick review identified one high and three medium issues. All four were reproduced with isolated inert inputs and routed to local patches. No low, false, uncertain or deferred findings.

| Finding | Verdict | Evidence and correction |
|---|---|---|
| One holder with separate keys | Medium | Patch. Distinct enrolled keys for the same holder caused denial. Permit separate role keys and keep the restriction against sharing a single key across different principals. |
| Realm environment input | Medium | Patch. The existing client secret variable was absent from the fixture command's refusal list. Refuse Registry realm inputs without reading their values. |
| Pending standard input | Medium | Patch. An open pipe could pass the immediate poll. Require immediate EOF on redirected input. |
| Late register replacement | High | Patch. Replacing the current index during the last history read returned a selection. Recheck protected files and directories after the scan, including the current index and revocations. |

## Design Notes

Use a protected, independently maintained current register and durable generation history. Treat the expected selection as trusted local configuration. Caller input may identify the reserved run only. Keep the fixture namespace separate and compare the private serialized record in memory.

## Verification

Run the [three ticket commands](story-verify-protected-registry-decisions-in-the-operator-service.md#verification) under [Epic conventions](../epic-qualify-the-works-registry.md#verification-conventions) with SDK 11.0.100, pinned Builds and cached dependencies. Require a nonqualifying fixture result, Python success and actual Release Identity discovery with zero skips. Recheck all eight guards and the inert standalone refusal. Local results confer no qualification.
