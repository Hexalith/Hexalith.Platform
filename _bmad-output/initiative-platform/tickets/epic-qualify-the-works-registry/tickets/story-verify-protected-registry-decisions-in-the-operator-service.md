---
id: 4
type: story
title: "Verify protected Registry decisions in the operator service"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md]
after: [1]
refined: true
hitl: false
risk: high
---

# Verify protected Registry decisions in the operator service

## Description

**Offline engineering only**

**Repository owner** · Platform · Identity and operator infrastructure

The operator service authenticates one bounded selection for realm enrollment, private clients and readiness using the built caller contract.

Requires [13.1 · Existing caller adapters](story-authorize-a-development-ui-caller-across-works-restarts.md).

## Requirements

- **E13-REQ-01 — Selection:** WHEN all protected decisions agree, the operator service shall resolve one immutable WorksRegistryRun for the approved Development selection.
- **E13-REQ-01 — Role:** The service shall verify each decision against independently enrolled principals for its exact purpose.
- **E13-REQ-01 — Window:** The service shall intersect all current validity intervals with the sixty-minute execution limit.
- **E13-REQ-06 — Currency:** WHEN a client requests authority, the service shall reread the current protected decision and revocation records.
- **E13-REQ-06 — Denial:** IF any binding or role check fails, THEN the service shall withhold the run before provisioning.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Signed fixture records for one candidate and run | Match every run field, exact endpoints, tenant, protected subject mapping, distinct IDs and maximum access lifetime of 300 seconds. |
| Same principal authorized for two roles versus one reused decision | Separate purpose signatures pass only for assigned roles. Reuse, swapped namespaces and request-provided trust fail. |
| Changed digest, subject, redirect, tenant, controls, source, release or expired clock boundary | No selection. Reject blank, duplicate, nonfinite, unexpected or malformed fields and the unsigned worksheet. |
| Withdraw approval after a valid read, restart the service or lose the register | Next read fails closed. No stale success, raw decision bytes, subject or filesystem path in output. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B infrastructure/works-registry/operator_service.py --verify-only --fixture-check
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_decisions.py' -v
dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/identity" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Deliver a runnable Linux operator service under `infrastructure/works-registry/` using Python 3.11+ standard library and the existing OpenSSH verification pattern in `eng/admin-exposure/prepare.py` (`signed_input`). Implement a callable request handler and a non-listening verification mode. Use private files with pinned trust and a protected current decision index outside the checkout. Verify exact bytes before parsing, bounded input, ownership, no links, UTC, supersession, monotonic revocation and unique IDs. Never import another environment's signers or grant trust on first use.

Use the [request cards](../../../../../docs/implementation/story-13-1-approval-templates.md) for role-specific inputs. Check authenticated source and component references against the expected selection. Only Identity, realm and separate execution decisions together yield the run. Resolve the opaque subject reference inside protection. Match the existing Identity record through a private serialization test. No invented provider interface, mock-only executable, Keycloak operations, listener, signer enrollment or activation. Use inert test-only signed vectors outside operational trust. The fixture check must exercise the actual parser and verifier, emit only a nonqualifying test result and refuse operation with real inputs. No fixture trust can reach the operational path.

High risk. A false positive releases authority. Also replace the decision index mid-read and require refusal of mixed generations.
