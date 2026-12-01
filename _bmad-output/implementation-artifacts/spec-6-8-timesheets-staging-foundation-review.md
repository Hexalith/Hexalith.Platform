---
title: 'Prepare the Timesheets Story 6.8 staging foundation approval package'
type: 'chore'
created: '2026-12-01'
status: 'done'
route: 'oneshot'
review_loop_iteration: 1
context: []
---

<frozen-after-approval reason="human-owned intent">

## Intent

**Problem.** Timesheets Story 6.8 requires an accepted Platform staging foundation on `jpiquot@local` and an EventStore production catalog binding. The staging namespaces and Gateway API are absent.

**Approach.** Start from freshly fetched Platform main in a clean worktree. Bind a read-only inventory and the existing candidate assessment to the observed target, pin available artifacts, record owner inputs, and specify the ordered validation and forward recovery procedure. Stop at infrastructure approval with deployment and qualification pending.

</frozen-after-approval>

## Implementation Notes

The deliverable is an evidence package for the infrastructure checkpoint. Unresolved live inputs are recorded as owner dependencies. This work has no cluster effects and does not change Platform or Timesheets story tracking.

The package is in [the approval checkpoint](evidence/timesheets-6-8/staging-foundation-20261201/APPROVAL-CHECKPOINT.md). It records a TLS-verified target census, new dependency observations, exact upstream and repository hashes, the 42 candidate refusals, both offline suites and the forward recovery sequence. The proposed edge uses the observed Traefik entry point conditional on owner qualification of its chart, image and provider change. Approval and live acceptance remain false.

## Review Triage Log

- High, patched. The limited independent foundation checks now precede provider bootstrap.
- High, patched in the proposal. Each proposed stage requires its own approved credential receipt and uses the common cluster identity. The candidate plan is kept as an offline proposal.
- High, patched. Supplemental cross-namespace and external network allowances require separate owner-reviewed bytes before the relevant dependent stage.
- Medium, patched. The private HTTPS proxy has explicit ownership, namespace, selector and authentication requirements.
- Medium, patched. The EventStore Gateway Erasure Root binding and receipt are named at the deployment checkpoint.
- Medium, patched. The CNI attempt namespace and its grants have separate authorization, finite deadlines and an explicit cleanup disposition.
- High, patched. Story 4.14 limited bootstrap credentials and acceptance precede separately approved Story 4.15 secret delivery and Story 4.16 Dapr qualification.
- High, patched. The existing Traefik native HTTP and TCP route inventory and regression checks are retained.
- Medium, patched. The restricted HTTPRoute canary requires withdrawal, detachment and public absence on successful and failed paths.
- Medium, patched. The exact local Timesheets ref, commit, handoff blob digest and both chart trees are recorded and verified.
- Medium, patched. The target receipt records the before and after UID reads and public fingerprint comparison. Discovery, absence and both DNS resolver results are retained.
- Medium, patched. The documented offline time seam reproduces the archived assessment and verifies stale/expired target refusal.
