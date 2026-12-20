---
id: 17
type: story
title: "Witness the protected two-start caller matrix"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md, docs/contracts/candidate-and-attachment-policy-v1.md]
after: [16]
refined: true
hitl: true
risk: high
---

# Witness the protected two-start caller matrix

## Description

**Protected execution release required**

**Repository owner** · Platform · Identity and authorized realm operator with Works and EventStore

The authorized operator and ordinary human exercise the qualified host twice and submit independent evidence for the original caller review.

Requires [13.16 · Qualify the isolated Development infrastructure](story-qualify-the-isolated-development-infrastructure.md).

## Requirements

- **E13-REQ-01 — Permission:** Before provisioning, the service shall authenticate both role decisions and the separate execution release for the qualified selection.
- **E13-REQ-01 — Matrix:** The operator shall demonstrate every original permit and denial on each start with independently confirmed effects.
- **E13-REQ-02 — Renewal:** The confidential server shall demonstrate access rotation and fresh interactive login across one recreated realm.
- **E13-REQ-02 — Closure:** The independent observer shall confirm teardown of every owned resource on all exit paths.
- **E13-REQ-06 — Hold:** IF any case, authority, cleanup or evidence check remains unresolved, THEN the reviewer shall withhold the handoff.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

The board hold and the protected decision are separate. Verify both before acting. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| One protected execution window | Check both decisions, cancellation route and independent recovery. Confirm browser form_post, issuer, host cookie, S256, subject and introspection fields before exercising access. |
| Two healthy isolated starts under one confidential process | Verify one writer and matching catalogs each time, every original matrix row, authorized streams and polls, timed rotation, fresh per-request reads and persisted effects. Zero race invocations. |
| Recreated realm with unchanged issuer URL | Quiesce writer one, confirm old revocation, preserve first scope offline and reject stale access. Observe new key, secret, enrollment and realm at the same path. Sign in again. |
| Failure, interruption or timeout | Stop, invoke independent cleanup, confirm original resource identities and quarantine any uncertainty. Require separate permission for destructive repetitions and fresh access. Never mark an unobserved case passed. |
| Review | Compare two sanitized reports and verified closure with Story 13.1. No automatic completion, deployment, joint acceptance or race permission. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). These commands are gated. New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B eng/verify_works_registry_readiness.py --stage execution --output "$EVIDENCE/execution"
result=0
python3 -B eng/verify_works_host.py --registry-access-only --artifacts-path "$EVIDENCE/access" || result=$?
python3 -B eng/verify_works_registry_readiness.py --stage closure --output "$EVIDENCE/closure"
test "$result" -eq 0
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

**Human gate.** Require the [Identity, realm and execution cards](../../../../../docs/implementation/story-13-1-approval-templates.md), complete component report and matching current source agreement. The authorized operator initiates the protected login and the same ordinary person signs in on each start. Enforce the earliest expiry, 60 minutes maximum, 300-second access maximum and 30-second login and operation limits. Follow [the exact sequence](../../../../../docs/implementation/story-13-1-readiness.md#4-execute-the-standalone-caller-matrix-only-after-release). No elevated negative controls, synthetic issuer or automatic replay.

Run only from the protected host. The operator supplies `WORKS_REGISTRY_TENANT` and `WORKS_REGISTRY_BEARER_FILE` as the sole verifier caller inputs. Only the server creates and reads the access file. Never put protected inputs in a shell command. Independent cleanup runs even if the command fails. Retain the failed attempt and evaluate closure separately. Lift no hold.

High risk. A partial run could look complete. Also reconcile the independent process inventory with both starts and verify no recovery XML exists.
