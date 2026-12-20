---
id: 6
type: story
title: "Connect the confidential host and gateway privately"
parent: epic-qualify-the-works-registry
covers: [E13-REQ-01, E13-REQ-02, E13-REQ-06]
invariants: [INV-1, INV-2, INV-3, INV-4]
context: [docs/implementation/story-13-1-readiness.md, docs/implementation/story-13-1-operator-decision.md, docs/implementation/story-13-1-approval-templates.md, docs/works-host-parity.md, _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md, docs/contracts/realm-contract-v1.md]
after: [5]
refined: true
hitl: false
risk: high
---

# Connect the confidential host and gateway privately

## Description

**Offline engineering only**

**Repository owner** · Platform · Identity and EventStoreHost

The dedicated host authenticates the operator independently and connects current enrollment to the restricted gateway for both starts.

Requires [13.5 · Enroll and revoke the ordinary Registry subject](story-enroll-and-revoke-the-ordinary-registry-subject.md).

## Requirements

- **E13-REQ-01 — Custody:** The confidential host shall authenticate the operator independently before initiating the same-origin login POST.
- **E13-REQ-01 — Peers:** The private listeners shall authorize each mutually authenticated peer only for its assigned calls.
- **E13-REQ-01 — Registration:** The gateway shall install exactly one read-only authority before actor registration.
- **E13-REQ-02 — Currency:** WHEN the gateway presents a token ID, the confidential host shall recheck its publication, direct session and issuer response.
- **E13-REQ-06 — Transport:** IF a peer, endpoint, realm, deadline or response binding fails, THEN the recipient shall deny the request without fallback.

## Invariants & Boundaries

INV-1 — Authority · INV-2 — Deployment · INV-3 — Evidence · INV-4 — Ownership

Use inert fixtures in isolated copies. No provisioning, listeners, live tests, package publication or activation. Keep Story 13.2 and Step 5b on hold.

## Verification

| Input or condition | Required observation |
| --- | --- |
| In-memory authenticated operator → server → gateway cycle | Authorize the exact Origin, client certificate role and antiforgery POST. Verify S256, one-use host cookie, iss/state/code form_post and bounded login. Operator alone gets no Works access. |
| Server → operator, gateway → server and independent start delivery | Compare the same protected start on both processes. Check fresh grant reads, direct sid and issuer introspection. No gateway access to admin, cleanup, secret delivery or session material. |
| Swap peer roles, wrong pins, HTTP, forwarded TLS headers, redirects, stale response, revoked session or missing authority | Deny before access. Zero public decision routes, shared bearer forwarding or sensitive trace fields. |
| Rotate during a gateway check, then switch starts | Withdraw old publication immediately. No stale response or deadlock during authenticated callback within the 30-second operation deadline. |

Verify by running the following checks from Platform under the [verification conventions](../epic-qualify-the-works-registry.md#verification-conventions). New commands and suites are deliverables of this ticket or its prerequisites.

```bash
python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_peers.py' -v
dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/host" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1
```

## References

- Parent — [Epic 13 requirements](../epic-qualify-the-works-registry.md#requirements), Platform AD-6 and AD-14
- Acceptance — [Story 13.1 verification](story-authorize-a-development-ui-caller-across-works-restarts.md#verification)
- Scope — [Proposal 1](../../../../../docs/implementation/story-13-1-operator-decision.md) and [readiness checks](../../../../../docs/implementation/story-13-1-readiness.md)

## Notes

Host the existing ASP.NET `WorksRegistryServer.BindAsync` once in a dedicated Development executable. Use a protected same-origin antiforgery form submission from the authenticated browser context without a new product screen. Require direct TLS at the two approved hosts. Keep internal workload authentication separate. Implement role-pinned mutual TLS on private loopback endpoints with independent operator, server and gateway identities, no proxy, redirects or public forwarding. Use in-memory transports and test trust fixtures only here.

Wire `ForServer` to the operator reader and fenced revocation. Deliver the per-start client secret only to the confidential process through separate protected bootstrap. Deliver the selection independently to the gateway. Wire `ForGateway` to `ReadForGatewayAsync(enrollment, realm, tokenId)` on the confidential process. A null token ID checks readiness only. Never return credentials on the decision channel. Register before `WorksRegistryActorServices.Register`. Keep issuer introspection and refresh local, without reacquiring the held request lock. Cover role checks and exact TLS validation in both runtimes. Include an in-memory composition test using the inspected owner source revisions from the epic. Keep concurrent owner changes isolated until package rehearsal. The owner-aware startup suite runs in 13.11.

High risk. Crossed peers could expose a session. Also probe an authenticated gateway identity against the operator-only removal method.
