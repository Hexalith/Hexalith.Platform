# Private Keycloak HTTPS

**HOLD for new live actions.** [Backlog 2](../../_bmad-output/backlog/story-restrict-keycloak-https-administration-to-the-main-lan.md)
covers the main wired and Wi-Fi LAN. These tools prepare a review packet and test a
disposable example. They cannot authorize or activate a route. Keep the
[existing private access and public closures](README.md#live-state-after-the-2026-10-0607-execution-and-kubesphere-retirement)
in place. Previous inspection decisions cannot be reused.

## Reuse the HTTPS address

The current review uses the existing IPv4 address and TCP 443 for both names.
Keep a dedicated private origin, TLS terminator and backend identity. The
standalone listener example below remains available for isolated tests.
The shared design requires no second LAN address or host port.

1. Keep the existing public HTTPS entry point and application routers. Use
   an [IngressRouteTCP](https://doc.traefik.io/traefik/reference/routing-configuration/kubernetes/crd/tcp/ingressroutetcp/)
   on `websecure` matching only the private name via `HostSNI`. Pass TLS through.
   Never add an HTTP administration route, wildcard match, default certificate
   or private key to the public controller. Review existing TCP router precedence
   and confirm the controller watches the intended namespace.
2. Before forwarding, use a [TCP IP allowlist](https://doc.traefik.io/traefik/reference/routing-configuration/tcp/middlewares/ipallowlist/)
   on the original connection peer. Verify that every upstream path preserves
   the peer and that no excluded client appears as an allowed LAN source.
   Keep independent filtering at guest, VPN and forwarding boundaries. Private
   DNS alone cannot prevent a client from selecting the private TLS name.
3. Use a private, cluster-only service on 9443 for the dedicated proxy. Limit
   its ingress to the verified edge workload. Send PROXY protocol v2 over
   that link only. Trust precisely the verified edge peer on the private
   listener and recheck the client allowlist there. Never enable insecure
   PROXY protocol or trust an entire pod subnet. Withhold the route if the
   peer can be reassigned without fencing or cannot be pinned. Invalidate
   the plan on address, policy or controller drift.
4. Terminate TLS for the exact private name on the private proxy. Keep the
   existing HTTPS transport verification to Keycloak on 8443. Keep the private
   certificate, public certificate and backend certificate separate.

For a protected shared-address review, use the owner records described below.
`network.listener` is the existing LAN address. Add a top-level `edge` object
with `peer` (the internal source IPv4 address seen by the private listener)
and `privateListener` (the internal IPv4 address the private proxy can bind).
The Network owner must confirm these separately. Neither internal address
may overlap a client network or a listed forwarder. Both browser origins
use 443. Preserve the hostname and public issuer throughout.

For a guest network with verified Internet-only isolation or a VPN with
no incoming LAN access, there may be no routed client range to enter.
In shared mode only, replace the relevant `network.guest` or `network.vpn`
list with a record like this synthetic guest example. Use `no-inbound`
for the VPN. Keep actual CIDRs for any routed sources.

```json
{
  "mode": "internet-only",
  "installationSha256": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
  "origin": "https://admin.lan.test",
  "listener": "10.218.76.10",
  "gateway": "10.218.76.33",
  "networkIsolationSha256": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
  "observedUtc": "2026-01-01T10:00:00Z",
  "validUntilExclusiveUtc": "2026-01-01T11:00:00Z"
}
```

Use the digest of the independently verified network isolation record for
the installation and origin. Include the gateway in `forwarders`. Account
for connections returning through the public address, translation, other
VPN endpoints and IPv6. Establish that excluded clients cannot arrive with
an allowed LAN source. A router setting alone cannot establish this.
Empty lists, missing proof and expired observations still block rendering.
The [release comparison](keycloak_release.py) requires the same digest in
both sets of release evidence and validity through the maximum workflow.

```bash
python3 -B eng/admin-exposure/keycloak_https.py --shared-edge "$PRIVATE/records.json" "$PRIVATE/shared-review.json"
```

`sharedEdgeReview` records the TCP routing requirements for owner review.
The two file-provider objects belong only to the private proxy. Check the
effective service endpoints, exact middleware, PROXY protocol sender and
receiver, source identity, network policies and independent public closure
before activation. Test both names on the same address, including mismatched
SNI and HTTP Host, client exclusions, public sign-ins and removal of the
private route. Containment must isolate only the private TCP route and proxy,
leaving the shared port, public certificate and application routes intact.

### Rehearse address reuse

The [offline guard](keycloak_proxy_guard.py) compares both ready pods and
the private EndpointSlice against a pinned observation. A missing read,
replacement or version change latches withdrawal. In a disposable cluster,
bind each authenticated observation to the pinned proxy pod UID with
`proxy_pulse`. Supply the receiving process with its own `metadata.uid`
through the Downward API. Read one bounded line per mutually authenticated
connection. Measure the lifetime from before the observer reads Kubernetes.
Start the private listener only after confirmation and terminate it on
refusal or expiry. Keep the latch across process restarts in the same pod.

Replace the receiver with the same labels and address. Deliver a delayed
observation for the original UID. Require rejection before the new listener
starts, continued private refusal with the old route still present, and
successful public checks. The UID binds the destination. It does not
authenticate a sender or prove isolation if the edge address is reassigned.

## Run the offline example

Use a trusted Linux amd64 workstation with Python 3.11+, OpenSSL, NSS `certutil`,
npm, `run-with-temp` and local Docker with multi-network support. Cache
`playwright-core@1.64.1` and the images pinned in
[the launcher](keycloak_https_lab.py) and [the existing lab](../staging-realm-rehearsal/lab.py)
before running. The example uses Keycloak 26.7.4, PostgreSQL 15.15, Traefik 3.7.13
and the Playwright 1.60.0 image. The shared example reserves three **synthetic**
Docker subnets on the test host, `10.218.76.0/24`, `10.218.77.0/24` and
`10.218.78.0/24`. The launcher checks IPv4 routes using `ip` and checks
Docker networks before creating the bridges. Use a private scratch parent
outside any Git tree.

```bash
TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure
TMPDIR="$HOME" run-with-temp bash -eu -c '
  umask 077
  npm install --prefix "$TMPDIR" --offline --ignore-scripts --no-audit --no-fund --no-save playwright-core@1.64.1
  python3 -B eng/admin-exposure/keycloak_https_lab.py --shared-edge "$TMPDIR/node_modules/playwright-core"
'
```

The launcher accepts only the pinned example. In shared mode a second
Traefik instance relays the selected TLS connection over the third internal
bridge. Removing `--shared-edge` runs the two-bridge standalone example.
No port is published. The
database starts empty on tmpfs. With Keycloak stopped, the fixture seeds the
master frontend URL in that disposable database. **Never use fixture SQL on a
shared database.** No account, admin credential or application realm is needed.
Each pilot uses the bridge resolver and a fresh Chromium trust store containing
the disposable CA. The host trust store stays untouched.

Expect two visible login forms and four excluded clients denied before the
backend. [The shared checks](keycloak-lab/shared.py) compare both served
leaves, public path closures and a synthetic public ping. The launcher
rotates the private key and leaf, restores the original pair and tests an
incorrect backend CA. For containment, withdraw the private TCP route
first. Confirm private SNI refusal and the public certificate and ping
while the proxy still listens, then remove the proxy and verify again.
This tests file-provider behavior only. The ping cannot prove application
sign-in or live Kubernetes routing.

[The browser](keycloak-lab/pilot.cjs) checks the origin, callback,
form and page errors without submitting credentials. [The HTTP checks](keycloak-lab/check.py)
exercise the master issuer, untrusted chain, anonymous API refusal, host and
path restrictions. The lab correlates denials with a backend request counter
and verifies removal of its labelled containers and networks. If interrupted,
confirm cleanup using the printed session label. Never prune unrelated resources.

## Prepare a protected proposal

Use only records the owners have released for offline review. Copy the
[synthetic schema](keycloak-https.example.json) into a private directory outside
Git. Replace every example value. Keep the input owner-only, use a fresh output
path and keep records, raw observations and rendered files private. Supply no
keys, credentials, personal data or session material.

```bash
umask 077
python3 -B eng/admin-exposure/keycloak_https.py "$PRIVATE/records.json" "$PRIVATE/candidate.json"
```

The renderer accepts up to 64 KiB, refuses duplicate or unknown fields and
writes one create-only packet with disposition `HOLD`. It compares supplied
records locally. The owners must authenticate the originals and establish
currency, completeness and absence of drift separately.

- **Administrator and Network owner** independently transcribe the exact
  HTTPS origin, backend origin and SHA-256 of the same protected installation
  record. Use lowercase DNS names, an optional decimal port and no path.
  Confirm the private name against the protected access brief v9. Bind the
  service and backend certificate to the existing public issuer's installation.
  A second reviewer must reconcile the dated records. For the two tickets
  covered by the [offline review procedure](#evidence-for-story-434), Codex
  performs that comparison. Supply the original public origin separately.
  Never infer the listener from the DNS server.
- **Network owner** supplies the selected IPv4 listener, the complete
  wired and Wi-Fi CIDRs (they may coincide), guest and VPN CIDRs and all private
  router, proxy and NAT exit addresses. Use `direct-preserved` only with evidence
  of the original TCP peer at the listener. The [IP allow list](https://doc.traefik.io/traefik/reference/routing-configuration/http/middlewares/ipallowlist/)
  uses the peer and subtracts forwarders. Reject ambiguous forwarding, alternate
  paths or overlapping excluded sources. Require a separate default-deny network
  boundary, original-source preservation, no public admin mapping or access and
  backend access limited to reviewed proxies and independent management.
- **Certificate owner** supplies the exact SAN hostname, SHA-256 of the approved
  trust anchor's DER bytes and renewal owner reference. Review the saved chains,
  SAN, expiry, renewal and ordinary pilot trust independently. The renderer
  checks reference shape and name agreement only.

The packet contains two JSON objects usable as YAML in a **dedicated** Traefik
file provider. The static object binds one listener. The dynamic object at
`/private/routes.yml` requires SNI and TLS, routes only the console, Admin API,
master and resources, and redirects the bare origin to the console. The reviewed
mounts are `/private/chain.pem`, `/private/key.pem` and `/private/backend-ca.pem`.
The [backend transport](https://doc.traefik.io/traefik/reference/routing-configuration/http/load-balancing/serverstransport/)
verifies TLS to the backend name. Hold if only an HTTP backend exists. Keep the
public controller separate. Never add an HTTP admin router to its entry points.

The Keycloak section pairs [KC_HOSTNAME_ADMIN](https://www.keycloak.org/server/hostname)
with the master realm's `attributes.frontendUrl`. The current loopback values
would send the browser away from the new origin. Preserve the public hostname,
application issuers, realms, clients, roles, providers and grants. Confirm
[proxy header handling](https://www.keycloak.org/server/reverseproxy) on **every**
replica, including explicit trusted proxy peers for existing flows. The lab
uses `xforwarded` with its private proxy peer only. Any server or master change
requires its own decision. No shared settings are written here.

The DNS section describes a separate exact-name proposal for the DNS owner.
Require the private A answer, empty AAAA and HTTPS answers and no public
fallback. Do not edit the [46-name inventory](../lan-dns/README.md), publish
the name, change DHCP, disable IPv6 or change workstation overrides. Hold if
ordinary resolvers, IPv6 or service hints could select another destination.

## Compare a saved route decision

[The offline comparison](keycloak_release.py) covers one proposed activation
of the private TCP route. Authenticate the owner records independently.
Use a private directory outside Git with owner-only files, each at most
64 KiB. Supply the following inputs.

- `records.json` contains the shared-edge owner inputs above.
- `browser.pem` and `backend.pem` each contain one public server certificate.
  Supply the corresponding single approved roots in `browser-root.pem` and
  `backend-root.pem`. Supply any browser intermediates in
  `browser-intermediates.pem`.
- For the dedicated backend signing role, include its single approved
  intermediate in `backend-intermediates.pem`. Bind the SHA-256 digest of
  that certificate's DER bytes in `scope.backendIntermediateSha256`
  in both projections. Confirm the role binding and the two CA identities
  against independent owner evidence. A public chain observation alone
  cannot establish approval. The comparison verifies the full chain to
  the approved root and separately checks that the leaf chains directly
  to the pinned intermediate. Only a separately reviewed direct-root
  profile can omit both the intermediate file and digest.
  Never supply keys. OpenSSL checks the exact single DNS SAN, server-only
  extended usage, hostname and chain now and at the workflow limit. This
  comparison requires distinct public keys for both server certificates,
  both trust anchors and the pinned backend intermediate when present. Verify
  revocation, actual served certificates, custody and renewal separately.
- `decision.json` and `observed.json` contain separate projections of
  the reviewed action and the latest verified observations. See the
  [synthetic schema and refusal cases](test_keycloak_release.py). Use
  UTC times ending in `Z`. Intersect the decision interval with the
  maintenance window. Use the earliest exclusive expiry of any evidence
  for `validUntilExclusiveUtc`. Include the recovery point's freshness limit.
  The maximum workflow must fit inside both intervals.
- Use lowercase SHA-256 hex of the exact reviewed workflow, artifact
  manifest and evidence records. Hash certificates in DER form. Use the
  exact output bytes from `--shared-edge` for `routeSha256`. For each
  environment compare the verified holder's signed envelope digest,
  executor, head revision, epoch, outcome and stop state with the
  [attempt store](../../docs/contracts/attempt-store-v1.md). Bind the
  corresponding fence receipt and epoch separately. Supply four distinct
  digests for the two attempts and their two environment-specific receipts.
  Revisions and epochs must fit the store's signed 64-bit counters.
- `holders.json` is required for this pre-mutation comparison. Obtain it
  from the [verified store read](../../src/Hexalith.Platform.AttemptStore/AttemptStore.SharedInfrastructure.cs)
  under the same approved operation. Protect its provenance alongside the
  decision. Never fill it from the decision itself. Earlier packets without
  this file must be refreshed before comparison.

The authorized reader can produce the JSON bytes as follows. Keep each
reader scoped to its own environment and use the enrolled trust policies.

```csharp
var holders = await AttemptStore.ReadPendingSharedInfrastructureAsync(staging, production, cancellationToken);
byte[] content = JsonSerializer.SerializeToUtf8Bytes(holders, JsonSerializerOptions.Web);
```

Each entry identifies the environment, signed writer, signing-content
digest without its `sha256:` prefix, head revision and epoch. The observation
must be at or after both recorded times. The workflow must finish strictly
before both pre-mutation and maximum-lifetime deadlines. The reader rounds
these bounds inward to whole Unix seconds. Re-read after drift or a stop.
The comparison digest covers canonical JSON. The file itself is unsigned.

```bash
python3 -B eng/admin-exposure/keycloak_release.py "$PRIVATE" "$PRIVATE/comparison.json"
```

Inconsistent or missing data produces no comparison. A match still
returns `HOLD`. The tool compares supplied projections and local public
certificates. It cannot authenticate signatures, acquire or renew locks,
fence writes, issue certificates or authorize a change. The executor must
recheck authoritative state and enforce both fences at each effect.

In an isolated rehearsal, advance each environment independently while an
old writer holds a pending change. Require the write to fail with its old
resource version and again after the writer refreshes the object. Confirm
that only the new holder can write and that a stop blocks all holders.
Check the stored object after every refusal. An admission check against
synthetic revisions on one route does not establish synchronization with
the signed attempt store or cover DNS, certificates or other resources.

## Shared change decision and stop rehearsal

Before **each** live action require a current Administrator decision naming the
operator, target, exact scope, UTC interval and protected evidence destination.
Require separate decisions for the route, server or master settings, DNS, sign-in
and each measurement. The change owner must hold the reviewed procedure and
artifact digests, isolated rehearsal, complete current recovery point, verified
restore, both environment locks, fencing, audit, authorized window and approved
containment and rollback. Check target and configuration drift immediately
before each action. Preserve native management and independent recovery throughout.

For the Keycloak database, the sole Administrator may operate both backup and
verification under the [single-operator custody contract](../../docs/contracts/recovery-inventory-v1.md#single-operator-backup-custody).
Enroll separate writer and read-only verification access. Bind the
[isolated restore receipt](../../docs/contracts/recovery-point-v1.md#single-operator-restore-evidence)
to the selected backup versions, complete WAL chain and recovery boundary.
Keep the change on hold until the current evidence verifies.

For an isolated restore, verify these dependencies before retrieving the backup.

- Match the deployment's Keycloak image and external configuration to the
  recovery point. A realm can reference a password denylist stored outside
  PostgreSQL. Verify the approved configuration source, key, file name and
  mount path. Reproduce the file in the isolated target and compare its digest
  before startup. Stop if unavailable. Never remove the realm policy or supply
  an empty substitute.
- Identify the source system, timeline and required WAL range. For an isolated
  test ending at the base backup's first consistent state, PostgreSQL's
  [`current` timeline](https://www.postgresql.org/docs/15/runtime-config-wal.html#GUC-RECOVERY-TARGET-TIMELINE)
  follows the timeline of the base backup. Verify the control file against the
  source, then verify the replay position and the child timeline's parent and
  fork position. A later recovery point requires its own WAL and history coverage.
- For a later cut, check every required segment for continuity, version,
  retention and source identity. Allow enough space for decompressed WAL.
  Wait for recovery to finish before checking the final replay position.
  Confirm that PostgreSQL consumed the required segments and reached the
  selected boundary. Record the measurement time and the source transaction
  timestamp from [`pg_last_xact_replay_timestamp()`](https://www.postgresql.org/docs/15/functions-admin.html#FUNCTIONS-RECOVERY-INFO-TABLE).
  This measures the age of the last replayed commit or abort. An idle source
  can have an older timestamp. Missing, future or stale timestamps require
  independent source evidence before claiming the recovery objective. Never
  infer the cutoff from an archive upload time or a successful server start.
- Record database recovery, Keycloak readiness, discovery, sign-in and cleanup
  separately. Keep the recovered copy isolated from production. Remove it on
  completion, refusal or timeout and verify its absence. A successful database
  replay alone leaves application recovery unproven.

| Isolated tabletop input | Decision to record | Responsible owner |
| --- | --- | --- |
| Window ends at the proposed action time | HOLD before any request | Administrator |
| Either lock missing or stale, all other prerequisites current | HOLD before any change | Change owner |
| Recovery point expired, both locks held | HOLD before any change | Recovery owner |
| Forwarding obscures a source or a prerequisite cannot be demonstrated | HOLD before activation | Network or prerequisite owner |
| Isolation, trust, application sign-in or recovery fails after activation | Stop rollout, invoke the approved containment plan and retain failed evidence | Change owner |

For containment, isolate the new listener under the approved procedure, preserve
the public closures and use the independent recovery path. Reconcile concurrent
changes before restoring the saved private settings. Coordinate any exact-name
reversal with DNS. Verify recovery, native administration, public sign-ins and
unchanged realm set and production authorization policy digests with a second
reviewer. Keep the hold until the owners accept the evidence. Never reopen the
historical public catch-all.

## Evidence for Story 4.34

For the [27 December 2026 sole-contributor decision](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#sole-contributor-review),
the Administrator also owns the network route. For saved evidence in Backlog 2
and Story 4.34 only, Codex performs the technical comparison in place of a
second human reviewer. Record the sources, observation period, findings and
limitations. The Administrator authenticates the final decision on those
findings and the residual risk. An automated comparison supplies no human
signature. Keep the existing release checks, separate live authorizations,
containment and shared realm creation requirements intact.

Use saved records for the same installation and observation period.
Any new observation requires separate authorization.

1. Compare complete segment coverage and ordinary browser resolution from a
   wired and a Wi-Fi pilot. Compare both address families, the 46 original
   names and unrelated answers. Correlate denials for guest, VPN and Internet
   clients, including known destinations, with effective firewall and routing
   records for console, API and master. Reconfirm public closure on all aliases.
2. Check both pilots' saved TLS validations and every console, iframe, master
   and authentication redirect against the exact private origin. Reject warnings,
   exceptions, loopback and public master redirects.
3. Match the named human's successful phishing-resistant MFA audit to the same
   admin session and time. Enrollment and OTP alone are insufficient. Check
   console and API denial both without the required factor and without admin rights.
   Compare each public application's complete sign-in and issuer before and after.
   Verify independent recovery with ordinary access unavailable to that isolated
   client, preserving access for everyone else.

Return one authenticated, redacted receipt privately to the
[Administrator request](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-inventory-the-existing-keycloak-server-for-staging.md#request-for-the-administrator).
Use protected references for the Administrator decision, reader, technical review, target,
observation UTC, validity, drift, change record, read ledger and each of checks
1–3. Report each missing proof as **HOLD** with its owner and containment status.
Separate the shared change ledger from the later records-only review with zero
new reads and changes. Preserve the existing absence attestation. Check 4,
realm lookup, staging creation and Zot remain outside this procedure.
