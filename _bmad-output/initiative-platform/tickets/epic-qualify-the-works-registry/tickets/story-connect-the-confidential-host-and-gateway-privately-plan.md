---
title: 'Connect the confidential host and gateway privately'
type: feature
ticket: '6'
created: '2026-12-20'
status: built
baseline_revision: '7db175c3a20560293d90ef14afc20f679b8c1f58'
route: full
route_source: auto
risk: high
review: quick
review_source: pinned
lenses_ran: [quick]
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

- `infrastructure/works-registry/enrollment.py` calls `operator_service.read_run` in `_current`. The two prerequisites landed together on main at `7db175c3a20560293d90ef14afc20f679b8c1f58`. Reuse the active entry checks from `read_registry_start`, fresh `_observation` and `_bound` under one non-reentrant `_inventory` lock. Keep `KeycloakAdmin` private.
- `src/Hexalith.Platform.Identity/WorksRegistryRunAuthority.cs` defines the shared selection, fresh observation and publication checks. Use `WorksRegistryCleanup.RevokeAndVerifyAsync` with `observe`, fenced `remove` and independent readback by run, enrollment and realm. Retain retired records for restart.
- `src/Hexalith.Platform.Identity/WorksRegistryServer.cs` currently claims one authority, not one host. `RenewCoreAsync` awaits validation before withdrawal. Preserve private test transport injection and `IntrospectAsync` with its captured start.
- `src/Hexalith.Platform.EventStoreHost/WorksRegistryActorServices.cs` calls `WorksRegistryUiGateway.Register` under `HEXALITH_WORKS_REGISTRY_UI`. Keep gateway code in the existing linked file for the closed fixture inventory. Preserve Program.cs CRLF and the settings allowlist in `WorksRegistryEnrollment.RequireSettings`.
- `tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.Gateway.cs` supplies an in-memory MVC pipeline. The existing suite has 120 standard cases and two additional joined cases. Use `enrollment_fixtures.simulation()` in Python.

## Tasks & Acceptance

**Execution:**
- [x] `infrastructure/works-registry/{enrollment,peers,test_peers}.py` — Deliver the current selection independently to both roles. Separate server-only secret bootstrap, observation by direct session ID and fenced revocation. Test both starts, expired authority and authenticated gateway denial on removal, admin and secret methods.
- [x] `src/Hexalith.Platform.Identity/WorksRegistryPeerTransport.cs` — Implement private role-pinned TLS, exact endpoint validation and bounded request and response codecs shared with Python. Use `P1ReceiptHttpTrust.cs` as a reference. Bind responses to operation, fresh request ID, selection and deadline. Exclude credentials from decisions.
- [x] `src/Hexalith.Platform.Identity/WorksRegistry{Server,RunAuthority,BrowserLogin}.cs` — Guard against a second bind, reject forwarded headers and ambiguous paths, and expose the ready authority without taking the request lock. Detach the old publication before renewal validation and validate the captured session before exchange.
- [x] `src/Hexalith.Platform.WorksRegistryHost/{Program.cs,Hexalith.Platform.WorksRegistryHost.csproj}` — Compose the Development executable with independent operator certificate authentication, antiforgery issuance and validation, one server binding and a separate private gateway handler. Add it to `Hexalith.Platform.slnx`, `eng/current_catalog_view.py`, `eng/test_current_catalog_view.py` and the Identity test project.
- [x] `src/Hexalith.Platform.EventStoreHost/{Program,WorksRegistryUiGateway}.cs` — Before actor registration check Development, admission and opt-in, reject duplicate authority, verify independent selection with a null-ID readiness call and install one gateway instance. Reject forwarding on the human scheme. Preserve workload validation and absent or disabled UI behavior.
- [x] `tests/Hexalith.Platform.Identity.Tests/WorksRegistryServerTests.{Peers,Gateway,Authority,Browser}.cs` — Exercise the matrix through the real host, peer transports, Python wire fixtures and joined owner gateway. Pause validation through renewal and restart, including a callback during a held request. Check redaction and zero public decision routes.

**Acceptance Criteria:**
- E13-REQ-01 — WHEN login starts, the host shall require the authenticated operator, approved origin, direct TLS and a valid antiforgery POST together.
- E13-REQ-01 — WHEN a peer authenticates, the recipient shall allow only the methods assigned to its pinned role.
- E13-REQ-01 — WHEN the gateway enables Registry UI, exactly one matching read-only authority shall be installed before actor registration.
- E13-REQ-02 — WHEN a token ID is supplied, the host shall confirm its current publication, fresh direct session and issuer response within the shared 30-second budget.
- E13-REQ-02 — WHEN rotation or restart begins, the old publication shall no longer authorize access.
- E13-REQ-06 — IF any transport, selection, session, response or deadline check fails, the recipient shall deny without fallback or sensitive output.

## Implementation Notes

The private peers use TLS 1.3 and a closed HTTP/1.1 request per connection. The browser operator and operator service use distinct certificate pins. Python uses cryptography for SPKI extraction. The executable does not open listeners. The protected host still owns external trust deployment.

The baseline had 120 Release Identity cases and 122 with joined sources. The implementation passed 135 and 138 respectively, including the browser login, Python interoperability, private route denial, renewal, paused restart, joined MVC and bootstrap cases. All 59 operator tests including five peer tests, eight catalog tests and 12 Works policy cases passed with zero skips. The eight guards, historical bundle, 18 direct checkouts, pinned Builds tool and inert refusal passed. Local verification supplies no candidate or runtime acceptance.

After review, all eight findings were corrected. The focused run passed 56 .NET cases and seven Python peer cases. The full isolated run passed 140 Release Identity cases, 143 with joined owners, 61 Python operator cases including the seven peer checks, 12 Works policy cases and eight catalog cases. The joined and package totals overlap. Individual xUnit reports confirmed the extra MVC, owner policy and bootstrap cases with zero skips. The denial path returned 1 and created no evidence.

The cross-runtime fixture uses one .NET to Python TLS connection per operation over anonymous pipes. It translates only the inert test window to the consuming clock and checks confidential selection, secret bootstrap, the direct session and verified revocation. The operator dependency is recorded in `infrastructure/works-registry/requirements.txt` and matched the isolated Python interpreter. Production trust, browser delivery and runtime acceptance remain outside these checks.

The additional source-bound EventStoreHost Release build passed with zero warnings and zero errors using the full pinned Builds exports. Reading the compiled startup method confirmed ConnectGatewayAsync and BootstrapAsync precede actor registration. No listener or live realm was started. Story 13.1 remains open, with Story 13.2 and Step 5b on hold.

## Plan Change Log

## Review Triage Log

Quick review raised eight findings. Four high and four medium findings went to local corrections within the existing contracts. No findings were deferred or rejected.

| Finding | Verdict | Route and evidence |
|---|---|---|
| Browser form policy | High | Patch. The form suppressed referrer information even for the same-origin POST and allowed only self for an issuer redirect. Preserve Origin for the form and allow the approved authorization target. |
| Preparation entry point | High | Patch. A configured invocation could reach BindAsync and then revoke during immediate disposal. Refuse before loading trust or contacting the operator. |
| Bootstrap order | High | Patch. ServerAsync fetched the secret before BindAsync checked the local settings. Check the selection and expected start before secret delivery. |
| Pending reply | High | Patch. Publication checks preceded the asynchronous response write. Cancel a pending write on withdrawal or retirement. |
| Private operation budget | Medium | Patch. The peer checked expiry around dispatch but KeycloakAdmin created a new 30-second budget. Cap operator work at the peer deadline. |
| Callback budget | Medium | Patch. Reading the form after consuming a cookie received another 30 seconds. Carry the original login budget through parsing and lock acquisition. |
| Explicit certificate usage | Medium | Patch. The chain checks alone permit absent EKU. Require the applicable explicit leaf usage in both runtimes. |
| Confidential wire coverage | Medium | Patch. The Python exchange exercised selection only. Use the same UUID session format and check the remaining protected operations through the in-memory connection. |

## Design Notes

Use genuine TLS over `SslStream` and `ssl.MemoryBIO` in memory with disposable trust. Share the direct TLS and forwarding checks across handlers. Keep the approved loopback issuer separate from peer transport. The gateway submits a token ID only to the server. Only the server asks the operator about the published session ID. A null token ID checks readiness alone. One confidential process spans both starts. Each gateway receives a fresh selection. Recheck authority identity and shutdown after awaits.

## Verification

Use [Epic 13 verification conventions](../epic-qualify-the-works-registry.md#verification-conventions) with isolated direct copies, cached dependencies and SDK 11.0.100. Check all eight readiness hashes and the inert standalone refusal. Require actual discovery and zero skips.

- `python3 -B -m unittest discover -s infrastructure/works-registry -p 'test_peers.py' -v` and repeat with `test_*.py` for decision and enrollment regressions.
- `dotnet test --project tests/Hexalith.Platform.Identity.Tests/Hexalith.Platform.Identity.Tests.csproj -c Release --artifacts-path "$TMPDIR/host" -- --filter-class Hexalith.Platform.Identity.Tests.WorksRegistryServerTests --minimum-expected-tests 1`
- Repeat the Identity command under `$TMPDIR/host-joined` with `UseHexalithProjectReferences=true`, `HexalithEventStoreRoot=$EVENTSTORE_ROOT`, pinned Builds and `WorksRegistryOwnerBin` from the inspected Works Release UnitTests build. Verify the additional joined cases run.
- `python3 -B -m unittest discover -s eng -p 'test_current_catalog_view.py' -v` must recognize 34 Platform consumers.
