---
id: 8
type: story
title: "Prepare two isolated Development starts"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md, docs/works-development-catalog-profile.md]
after: [7]
refined: true
hitl: false
risk: high
---

# Prepare two isolated Development starts

## Description

**Offline engineering only**

**Repository owner** · Platform · composition and Linux infrastructure

The run owner can prepare two isolated starts with the protected hosts and independent cleanup armed before allocation.

Requires [13.7 · Recover abandoned Registry resources independently](story-recover-abandoned-registry-resources-independently.md).

## Requirements

- **E13-REQ-01 — Isolation:** The preparation tool shall render only the approved single-writer Development topology.
- **E13-REQ-01 — Trust:** Before resource creation, the tool shall verify the selected host, private names, trust chain and port reservations.
- **E13-REQ-02 — Scopes:** For each start, Platform shall select a distinct empty fleet with its own catalog custody.
- **E13-REQ-02 — Lifecycle:** The preparation tool shall register reversible changes with independent recovery before applying them.
- **E13-REQ-06 — Prevention:** IF approval, recovery, isolation or identity checks fail, THEN the tool shall stop before the affected action.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| Plan twice from the same fixture | Same value-free plan, no sockets, writes outside scratch, certificate generation or machine changes. Detect DNS, trust, port, time or tenant conflicts before apply. |
| Simulated infrastructure-only approval | Restrict to listed VM changes and isolated component tests. Refuse selected realm, subject, writer and UI provisioning until execution release. |
| Two authorized simulated starts | Same loopback context and tenant, depth 32, quota one, distinct private profile, digest ring, storage, messaging, discovery and Scheduler. First fleet offline and preserved. |
| Missing approval, external Redis, shared volumes, public listener, conflicting profile or interrupted apply | No fallback. Reverse only owned DNS, trust, files and resources. Preserve default refusals. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B infrastructure/works-registry/prepare.py --plan-only
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_prepare.py' -v
python3 -B -m unittest discover -s eng -p 'test_works_toolchain.py'
dotnet test --project tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj -c Release --artifacts-path "$TMPDIR/composition" -- --filter-class Hexalith.Platform.Composition.Tests.PlatformLocalRealmTests --minimum-expected-tests 1
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Extend the existing Aspire lifecycle, `WorksPreviewModel`, `PreparedRealm.AddResource` internals and `eng/works_toolchain.py`. Add a restricted entry for the standalone host, gated at every side effect. Keep ordinary opt-in blocked. Supply idempotent plan, authorized apply, verify and rollback operations on the selected Linux VM. Use private host resolution for both approved non-loopback DNS names, trusted SAN certificates including browser trust, independent peer identities, private gateway HTTPS and the exact loopback Keycloak 26.6.4 issuer on 19090. Reserve endpoints through handover. Check actual discovery and certificate expiry on both starts. Disable proxy and request capture.

Use the [private profile](../../../../../docs/works-development-catalog-profile.md), `DaprSelfHostedMtls`, catalog-pinned runtime hash, isolated SQLite discovery and per-start copies of `statestore`, `pubsub` and `configstore` bound to owned Redis. Preserve ACLs, both subscriptions and actor state role. Mount private server tmpfs and protected bootstrap outside checkouts and evidence. Automate the separate role certificates, protected run secret delivery and operator administration bootstrap within the appropriate signed scope. Preserve the exact read-only attribute prefix. Keep provider actions under infrastructure. Test with inert adapters for external commands only. Do not apply. Implement `--components-only` as a separately authorized operation for 13.16. Include rollback on every exit and integrate recovery with the independent supervisor.

High risk. A reused store could corrupt earlier evidence. Also inject an existing private profile pointing at the other start's Redis.
- Story 13.7 — Wire the protected works-registry-observe and works-registry-retire providers into recovery.py for one-use allocation fencing, drain confirmation, independent revocation and retained inode proofs. Provide Linux O_TMPFILE support and the recovery peer. Verify arming before allocation and the first server read within 30 seconds.
