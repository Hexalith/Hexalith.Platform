---
title: 'Connect the confidential host and gateway privately'
type: feature
ticket: '6'
created: '2026-12-20'
status: draft
baseline_revision: ''
route: full
route_source: auto
risk: high
review: ''
review_source: ''
lenses_ran: []
review_loop_iteration: 0
context:
  - docs/implementation/story-13-1-readiness.md
  - docs/implementation/story-13-1-operator-decision.md
  - docs/implementation/story-13-1-approval-templates.md
  - docs/works-host-parity.md
  - _bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md
  - docs/contracts/realm-contract-v1.md
  - _bmad-output/initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
---

<frozen-after-approval reason="human-owned intent — do not modify unless human renegotiates">

## Intent

**Traces:** E13-REQ-01, E13-REQ-02, E13-REQ-06, INV-1, INV-2, INV-3, INV-4

**Problem:** Platform has in-process Registry caller primitives (`WorksRegistryServer.BindAsync`, `WorksRegistryRunAuthority.ForServer`/`ForGateway`, `WorksRegistryUiGateway`), but lacks a dedicated Development confidential host executable, role-pinned mutual TLS peer channels between operator, confidential host, and gateway, independent start/secret bootstrap wiring before `WorksRegistryActorServices.Register`, and direct-TLS/forwarded-header enforcement across both Python and .NET runtimes.

**Approach:** Add a dedicated Development host executable binding `WorksRegistryServer.BindAsync` once with independent operator client-certificate authentication, wire role-pinned mTLS private loopback peer contracts in both .NET (`Hexalith.Platform.Identity`, `Hexalith.Platform.EventStoreHost`) and Python (`infrastructure/works-registry/`), and verify the full authenticated operator → server → gateway call chain and denial matrix offline using in-memory TLS/HTTP transports and inert test trust fixtures.

## Boundaries & Constraints

**Always:**
- **INV-1 — Authority:** Preserve issuer, audience, surface, tenant, permission, workload, and delegation enforcement; keep internal workload authentication separate from human UI bearer auth; authorize each mTLS peer (`operator`, `server`, `gateway`) strictly for its assigned endpoints; operator authentication alone confers zero Works access.
- **INV-2 — Deployment:** Preserve single-writer Development boundaries, all eight guard hashes in `docs/implementation/story-13-1-readiness.md` (no edits to `WorksPreviewModel.cs`, `WorksRegistry.props`, `eng/verify_works_host.py`, or the five Dapr YAML files), LF line endings on `Hexalith.Platform.EventStoreHost.csproj`, and default-off activation stops.
- **INV-3 — Evidence:** Exclude credentials, client secrets, cookies, tokens, private keys, raw receipts, payloads, and sensitive trace/error fields from decision channels, logs, headers, and test outputs.
- **INV-4 — Ownership:** Keep topology decisions in Works and receipt enforcement in EventStore; isolate concurrent owner source revisions (`../works-registry-13-1`, `../eventstore-registry-13-1`) to offline joined tests only.
- **Decisions (2026-12-20):**
  - Classify `src/Hexalith.Platform.WorksRegistryHost/Hexalith.Platform.WorksRegistryHost.csproj` under `PLATFORM_CONSUMERS` (updating `Hexalith.Platform.slnx`, `eng/current_catalog_view.py`, and `eng/test_current_catalog_view.py` count `33 → 34`), referencing only `Hexalith.Platform.Identity` and referenced directly by `tests/Hexalith.Platform.Identity.Tests` so `WorksRegistryServerTests` tests the real executable in Release package mode.
  - Execute Epic 13 prerequisites in strict dependency order (`13.4` → `13.5` → `13.6`) so 13.6 mounts its mTLS peer layer directly onto the concrete `infrastructure/works-registry/operator_service.py` decision and enrollment handlers rather than an interim stub.

**Never:**
- Never provision real resources, bind live OS TCP listeners, run live qualification tests, publish packages, or lift activation stops; keep Story 13.2 and Step 5b on hold.
- Never allow HTTP fallback, HTTP redirects, proxy usage, forwarded TLS/proxy headers (`Forwarded`, `X-Forwarded-*`, `X-Client-Cert`, etc.), public decision routes, or shared bearer forwarding.
- Never return client secrets, bearer tokens, refresh tokens, or session material on the gateway decision channel, or grant the `gateway` peer access to admin, cleanup/removal, or secret-delivery routes.
- Never reacquire `WorksRegistryServer`'s held request lock during issuer introspection, refresh, or gateway `ReadForGatewayAsync` callbacks.
- Never reach into **13.7** (durable cleanup inventory, systemd timers, PID/container ownership, full 9-flag removal), **13.8** (`WorksPreviewModel` / Aspire / two-start host/DNS/Redis provisioning), or **13.11** (package-mode `WorksRegistry.props`, disposable NuGet feed, owner-aware `WorksRegistryStartupTests`).

## I/O & Edge-Case Matrix

| ID | Scenario | Input / State | Expected Output / Behavior | Error Handling |
|----|----------|--------------|---------------------------|----------------|
| E13-REQ-01 | Authenticated operator login | Direct TLS, exact `Origin`, `operator` client cert role, valid antiforgery `POST /login`, then `form_post` callback (`iss`, `state`, `code`, one-use `__Host-WorksRegistryLogin` cookie, PKCE S256) | Completes bounded login within 30s; publishes access file; operator identity alone has no Works access | Any missing/mismatched factor returns `403` (`no-store`, `no-referrer`) |
| E13-REQ-01 | Private peer wiring & start delivery | `server` fetches per-start secret + `ReadRegistryStart` + fenced revocation from `operator`; `gateway` independently receives same `WorksRegistryStart` (no secret) and registers sole `IWorksRegistryAuthority` before `WorksRegistryActorServices.Register` | Both processes pin the same start; `gateway` calls `ReadForGatewayAsync(enrollment, realm, tokenId)` (null checks readiness only) | Missing/duplicate authority or mismatched start denies before actor registration |
| E13-REQ-02 | Concurrent rotation & start switch | Gateway checks token while server rotates via `RenewAsync`, then transitions start 1 → start 2 via `RestartAsync` | Old publication withdrawn immediately; no stale positive response and no lock deadlock within 30s deadline; start-1 gateway denied after switch while start-2 succeeds | Stale token/start returns `null`/denial without fallback |
| E13-REQ-06 | Peer & transport denials | Swapped peer roles (`gateway` calling operator-only removal/secret/admin, `server` impersonating `operator`), wrong SPKI/CA pin, plaintext HTTP, forwarded TLS/proxy headers, 3xx redirect, stale/tampered response, revoked session, expired deadline | Denied before resource access in both Python and .NET runtimes; zero public decision routes or leaked secrets/trace fields | Constant fail-closed refusal; session/check rejected without fallback |

</frozen-after-approval>

## Code Map

- `src/Hexalith.Platform.Identity/WorksRegistryServer.cs` -- Core confidential server (`BindAsync`, `RestartAsync`, `RenewAsync`, `SubmitAsync`, `StatusAsync`, `ReadAsync`). Reuse `_gate`/lock-free `IntrospectAsync`; add single-bind guard, pluggable pinned `HttpMessageHandler`/TLS factory, and lock-free (`Volatile.Read`) active `ReadForGatewayAsync` exposure across starts.
- `src/Hexalith.Platform.Identity/WorksRegistryRunAuthority.cs` -- `WorksRegistryRun`, `WorksRegistryStart`, `WorksRegistryObservation`, `ForServer`, `ForGateway`, `ReadForGatewayAsync`. Reuse as the wire contract; do not relax validation or add credential fields.
- `src/Hexalith.Platform.Identity/WorksRegistryBrowserLogin.cs` -- Same-origin `POST /login` and `form_post` callback. Reuse cookie/PKCE/antiforgery checks; add strict forwarded-header rejection and operator client-cert role verification hook.
- `src/Hexalith.Platform.Identity/P1ReceiptHttpTrust.cs` -- Existing C# role-pinned mTLS reference pattern (custom CA, EKU, SPKI SHA-256 pin, strict loopback checks). Reuse its validation rigor without coupling to P1 receipt types.
- `src/Hexalith.Platform.Identity/WorksRegistryPeerTransport.cs` (new) -- Role-pinned mTLS validator (`operator`/`server`/`gateway` roles, SPKI pin, EKU, no redirects/proxies/forwarded headers), wire DTOs, private loopback HTTP/in-memory `SslStream` clients/endpoints for operator reader, fenced revocation, server-only secret bootstrap, gateway start bootstrap, and `ReadForGatewayAsync`.
- `src/Hexalith.Platform.WorksRegistryHost/` (new) -- Dedicated Development executable hosting `WorksRegistryServer.BindAsync` once, configuring direct-TLS operator client-cert auth, antiforgery, same-origin login POST, private gateway decision endpoint, and operator peer wiring (non-listening builder/composition entry for offline tests; added to `Hexalith.Platform.slnx` and `PLATFORM_CONSUMERS`).
- `src/Hexalith.Platform.EventStoreHost/Program.cs` & `WorksRegistryUiGateway.cs` -- Register sole `IWorksRegistryAuthority` (`ForGateway` backed by private peer bootstrap + `ReadForGatewayAsync` client) before `WorksRegistryActorServices.Register`; reject forwarded TLS/proxy headers in `WorksRegistryUiGateway.Register`. Keep `WorksRegistry.props` and `Hexalith.Platform.EventStoreHost.csproj` untouched.
- `infrastructure/works-registry/` (from 13.4/13.5, extended here) -- Python 3.11+ stdlib role-pinned mTLS (`ssl.MemoryBIO` in-memory TLS validation + loopback peer endpoint policy), operator/server/gateway peer authorization wired to 13.4/13.5 `operator_service.py` and enrollment handlers, server-only secret delivery, gateway start delivery, operator-only removal guard, and `test_peers.py`.
- `tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj` & `WorksRegistryServerTests*.cs` -- Existing 118 standard + 2 joined (`#if HEXALITH_WORKS_REGISTRY_UI`) tests. Reference `Hexalith.Platform.WorksRegistryHost` directly and extend with in-memory `SslStream` mTLS peer tests, dedicated host binding/login/gateway tests, rotation-during-check + start-switch deadlock tests, and joined owner composition test (`../works-registry-13-1`, `../eventstore-registry-13-1`).
- `Hexalith.Platform.slnx`, `eng/current_catalog_view.py`, `eng/test_current_catalog_view.py` -- Closed `.csproj` inventory check; add `Hexalith.Platform.WorksRegistryHost` to `Hexalith.Platform.slnx` and `PLATFORM_CONSUMERS` (`33 → 34`).

## Tasks & Acceptance

**Execution:**
- [ ] `src/Hexalith.Platform.Identity/WorksRegistryPeerTransport.cs` -- Implement role-pinned mTLS validation (`operator`/`server`/`gateway` EKU + CA + SPKI pin), forwarded-header/HTTP/redirect refusal, wire codecs (strict allowlist, no credentials on decision channel), and in-memory `SslStream`/loopback clients & endpoint handlers for operator observation, fenced revocation, server-only secret delivery, gateway start delivery, and `ReadForGatewayAsync`. -- Satisfies E13-REQ-01, E13-REQ-02, E13-REQ-06 in .NET without live sockets.
- [ ] `src/Hexalith.Platform.Identity/WorksRegistryServer.cs`, `WorksRegistryBrowserLogin.cs` -- Enforce single `BindAsync` per host, reject forwarded TLS/proxy headers on `/login` and callback, expose lock-free `ReadForGatewayAsync` across start switches, and wire pinned peer transport cleanly into `WorksRegistryServer`. -- Prevents deadlocks, double-binding, and header spoofing.
- [ ] `src/Hexalith.Platform.WorksRegistryHost/Program.cs` & `.csproj` (+ `Hexalith.Platform.slnx`, `eng/current_catalog_view.py`, `eng/test_current_catalog_view.py`) -- Add dedicated Development host executable that configures direct TLS, independent operator X.509 client-cert auth, antiforgery, single `WorksRegistryServer.BindAsync`, `ForServer` operator reader/revocation wiring, and private `ReadForGatewayAsync` endpoint; classify under `PLATFORM_CONSUMERS` (`33 → 34`) and add to `Hexalith.Platform.slnx`. -- Delivers the dedicated Development confidential host without new UI screens or live listeners, tested directly in Release package mode.
- [ ] `src/Hexalith.Platform.EventStoreHost/Program.cs`, `WorksRegistryUiGateway.cs` -- Wire independent gateway start delivery + `WorksRegistryRunAuthority.ForGateway` installation before `WorksRegistryActorServices.Register` when `RegistryUi` is enabled, and reject forwarded TLS/proxy headers on the human bearer scheme while preserving separate workload auth. -- Satisfies E13-REQ-01 registration and E13-REQ-06 transport guards.
- [ ] `infrastructure/works-registry/peers.py` & `test_peers.py` -- Implement Python stdlib role-pinned mTLS (`ssl.MemoryBIO` + ephemeral test CA/role certs), peer endpoint authorization (operator/server/gateway) wired to the concrete 13.4/13.5 operator decision and enrollment handlers, server-only secret bootstrap, gateway start delivery, and explicit refusal of authenticated `gateway` peer calling operator-only removal/admin/secret methods; cover all positive and negative peer/TLS cases in `test_peers.py`. -- Covers Python runtime role checks and exact TLS validation offline against real operator/enrollment handlers.
- [ ] `tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Peers.cs` & `WorksRegistryServerTests.Gateway.cs` -- Add comprehensive offline tests covering the full I/O & Edge-Case Matrix in-memory (direct TLS + operator cert + antiforgery + exact Origin + S256 + `form_post`, real `SslStream` mTLS role/pin/HTTP/forwarded-header/redirect/stale/revoked/missing-authority denials, concurrent rotation during gateway check + start-1 → start-2 switch within 30s without deadlock, gateway peer denied on operator-only removal, and joined owner-source composition test using `../works-registry-13-1` and `../eventstore-registry-13-1`). -- Proves all E13-REQ-01, E13-REQ-02, E13-REQ-06 criteria in Release package mode and joined source mode.

**Acceptance Criteria:**
- E13-REQ-01: WHEN an authenticated operator submits a direct-TLS same-origin antiforgery `POST /login` to the dedicated host, the host shall authenticate the operator's client-certificate role independently before starting PKCE S256 login, and operator authentication alone shall confer no Works gateway access.
- E13-REQ-01: WHEN a mutually authenticated peer calls a private loopback endpoint, the listener shall authorize only endpoints assigned to that peer's pinned certificate role (`operator`, `server`, or `gateway`), denying an authenticated `gateway` peer on secret delivery, admin, and operator-only removal endpoints.
- E13-REQ-01: WHEN `EventStoreHost` configures `RegistryUi`, it shall install exactly one read-only `IWorksRegistryAuthority` instance via independent start delivery before `WorksRegistryActorServices.Register` runs, without receiving client secrets or modifying workload authentication.
- E13-REQ-02: WHEN the gateway invokes `ReadForGatewayAsync(enrollment, realm, tokenId)` (null `tokenId` for readiness only), the confidential host shall recheck active publication, direct session, and local issuer introspection without reacquiring the held request lock or returning credentials, and rotation/start switching shall withdraw prior publication immediately without deadlock within the 30-second deadline.
- E13-REQ-06: IF any peer role, certificate/SPKI pin, direct TLS requirement, forwarded header ban, redirect ban, realm, enrollment, deadline, or response binding fails, THEN the recipient shall deny the request without fallback or sensitive field leakage.

## Implementation Notes

## Plan Change Log

## Review Triage Log

## Design Notes

- **In-memory genuine TLS (zero listeners):** Both runtimes run real cryptographic mutual-TLS handshakes entirely in memory during tests — Python via `ssl.SSLContext.wrap_bio(ssl.MemoryBIO(), ssl.MemoryBIO())` and .NET via `SslStream` over an in-memory duplex `Stream` — using ephemeral test CA and per-role certificates generated in `$TMPDIR`. This validates exact TLS versions, CA trust, EKU (`ServerAuth`/`ClientAuth`), SAN/CN, and SPKI SHA-256 role pins while strictly obeying "No provisioning, listeners, live tests."
- **Lock-free gateway reads during active server operations:** `WorksRegistryServer` exposes `ReadForGatewayAsync` by reading the current `WorksRegistryRunAuthority` via `Volatile.Read` without acquiring `_gate`; `WorksRegistryRunAuthority.IsCurrentAsync` already invokes `IntrospectAsync` lock-free and checks `ReferenceEquals` against `Withdraw()` on rotation/restart.
- **Two-start gateway model:** One confidential host process spans start 1 and start 2 via `RestartAsync`; each Development start gets its own `EventStoreHost` gateway instance bound once at startup to that start's independently delivered `WorksRegistryStart`. Switching starts in the confidential host immediately causes start-1 gateway checks to return `null` while start-2 checks succeed after start-2 login.
- **Keep `Platform:Works:RegistryUi` closed:** `WorksRegistryEnrollment.RequireSettings` forbids extra keys under `Platform:Works:RegistryUi`; private peer bootstrap wiring in `EventStoreHost` and `WorksRegistryHost` uses separate private bootstrap options/providers, leaving `RequireSettings` intact.

## Verification

**Commands:**
- `python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_peers.py' -v` -- expected: all tests discovered and passed, 0 skips.
- `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/host" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1` -- expected: all standard package-mode tests pass (0 skips).
- Joined owner-source verification in isolated copy (`UseHexalithProjectReferences=true`, `HexalithEventStoreRoot=$EVENTSTORE_ROOT`, `WorksRegistryOwnerBin=<Release Works UnitTests output>`, `HexalithBuildsRoot=<pinned Builds>`): `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/host-joined" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1` -- expected: standard + joined owner composition tests pass (0 skips).
- `python3 -B -m unittest discover -s eng -p 'test_current_catalog_view.py' -v` -- expected: closed project inventory check passes.
- Guard hash verification from `docs/implementation/story-13-1-readiness.md` -- expected: all 8 SHA-256 guard hashes unchanged.

## Open Questions

1. **Prerequisite gate — awaiting Stories 13.4 and 13.5**
   Paused by human decision (`2026-12-20`) until [13.4](story-verify-protected-registry-decisions-in-the-operator-service.md) (`infrastructure/works-registry/operator_service.py`) and [13.5](story-enroll-and-revoke-the-ordinary-registry-subject.md) (Keycloak enrollment/observation/revocation) land on `main`. When resuming this draft, refresh the `infrastructure/works-registry/` Code Map entries against the landed 13.4/13.5 symbols, remove this open question, and proceed to Checkpoint 1.
