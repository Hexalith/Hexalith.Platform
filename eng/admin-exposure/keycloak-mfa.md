# Administrator MFA rehearsal and recovery alerts

**HOLD.** This fixture cannot reach a shared installation. Keep the existing
backfill disabled. The rehearsal grants no authority for a live operation,
custody change, or notification delivery outside the local outbox.

## Run offline

Use the [private HTTPS fixture prerequisites](keycloak-https.md#run-the-offline-example).
The four pinned Linux amd64 images and the npm package must already be cached.
Use an owner-only output directory outside every Git tree. For example, from
the repository root run

```bash
umask 077
export EVIDENCE="$(mktemp -d "$HOME/hexalith-mfa.XXXXXXXX")"
TMPDIR="$HOME" run-with-temp bash -eu -c '
  env -i HOME="$TMPDIR" PATH="$PATH" npm install --cache "$HOME/.npm" --prefix "$TMPDIR" --offline --ignore-scripts --no-audit --no-fund --no-save playwright-core@1.64.1
  chmod -R a+rX "$TMPDIR/node_modules/playwright-core"
  python3 -B eng/admin-exposure/keycloak_mfa_lab.py "$TMPDIR/node_modules/playwright-core" "$EVIDENCE/receipt.json"
'
```

The [launcher](keycloak_mfa_lab.py) accepts only a Playwright package directory
and a fresh receipt path. The local Docker socket runs with a clean client
configuration and pulls disabled. Three internal bridges carry the fixture
traffic. No ports are published. The database starts empty on tmpfs. The lab
checks the PostgreSQL version and the two-member Keycloak cluster view.
The fixed shared-edge example supplies TLS passthrough, PROXY v2, the private
Traefik proxy, two independent disposable CAs and Chromium NSS trust.
Generated accounts and keys exist only for this run. Keep receipts private.
They include flow execution IDs. The launcher prints a digest after cleanup.
A nonzero exit with a receipt means the named evidence gaps remain. A nonzero
exit without a receipt means the run did not complete.

### What the checks establish

- The RP is exactly the fixture hostname `admin.lan.test`. Chromium emulates
  two independent USB CTAP2 authenticators. The pilot checks the authenticator
  data UP and UV bits on registration and assertion, and the required UV
  option. No physical key, production RP, attestation or AAL classification
  follows from this test.
- The [scenario](mfa_scenario.py) copies the browser flow, removes the
  conditional subtree and checks the complete execution order. It retains
  the SSO cookie alternative and uses clean profiles for each sign-in.
  A valid password and TOTP grant succeeds before closure. The token endpoint
  must return 400 with `unauthorized_client` afterwards on each node.
- The built-in mapper uses `default.reference.value` of `pwd` and
  `webauthn` with a 120-second reference lifetime and `lightweight.claim`.
  The pilot checks both the ID and access tokens in memory. The labels come
  from execution configuration. The UV bit and Keycloak event supply
  independent evidence. Keycloak masks execution values on readback and in
  admin events. The receipt binds the submitted settings to execution IDs,
  aliases and their configuration IDs. The pilot caps the read window at
  120 seconds from authentication. This does not independently measure the
  server’s AMR expiry behavior.
- The [approved offline Record D rule](../../docs/decisions/decision-record-s434-administrator-mfa-record-d.md#revised-acceptance-criteria)
  applies only to the fixture’s two explicit master reads per fresh sign-in.
  Keep native user and mutation events. Refuse a full 500-event page because
  this fixture cannot prove coverage from a truncated export.
- The pilot validates signed ID and access tokens with the fixture issuer’s
  keys over trusted HTTPS. The lightweight access token omits subject and
  audience. Check the ID token’s subject, audience and `at_hash`, both tokens’
  issuer, client, session, expiry and AMR, and the exchange’s `token_id`
  against the issued access token’s `jti` when present. Match the login’s
  WebAuthn credential and UV with enrollment and the browser assertion.
- Playwright observes each outgoing request and its own response. The pilot
  compares the original bearer in memory and rejects cookies, redirects,
  service workers, repeated requests and wrong replica markers. Require both
  200 responses and the bound master realm and flow values. The fixture
  routes each marked request to a distinct single backend. A native READ
  can be absent. Reject conflicting events. Never issue a PUT to witness a
  GET. The capture and route mapping require independent review.
- A zero-role master user signs in with WebAuthn and is deleted after
  denial. A separate disposable realm supplies the cross-realm caller.
  No shared realm or application continuity claim follows.
- Each loopback helper shares only its node's network namespace. The
  fixture explicitly disables HTTP. An 8080 connection must be refused
  before sending any data. HTTPS connects to loopback on 8443 with
  `server.lan.test` as the verified backend TLS name. This measures the
  fixture settings only. It cannot determine the actual Service ports,
  backend certificates or listener settings after 26 December.
- The [recovery checks](mfa_recovery.py) have a separate decision for each
  phase. Treat each outcome as HOLD. Reuse the [accepted P2 receipt](../../_bmad-output/initiative-platform/decision-record-s434-administrator-mfa-record-d-result.md)
  for Record D. Acceptance applies to that run alone.

### Recovery order and write limits

Seed an empty disposable installation, including event capture, a second
realm, synthetic people and the service account. Start the before-state
comparison here. Use fixture-only authority, expiry and distinct staging
and production fences. Never acquire real locks.

| Stage | Allowed fixture changes and checks | Stop rule |
| --- | --- | --- |
| Tier 0 | Compare both replicas around independent omissions of recovery, alert, authority, time or either fence. Dispatch no writes in these cases. | Record the gate and equal digests. Count an uncertain dispatch as a possible mutation. |
| Independent proof | Before policy preparation, use only the recovery client on loopback. Verify the fixture master admin role, management reads and actual client updates. Check an unrelated synthetic sign-in, discovery issuer, realm list, other-realm digest, public ping and closures. | Require all local notices, withdrawal, rotation and simulated reseal before the first policy write. A partial custody write also requires reconciliation. |
| Preparation | Configure the fixture origin, WebAuthn policy, copied flows, mapper, required action and registrations. Temporarily bind the already enabled account console. Check the actual enrolled primary assertion and native UV. Clear the override and read it back. | Missing UV or proof blocks both switches. Preserve the built-in flows. Uncertain preparation or unexplained drift goes to containment. |
| Early Tier 1 | Freeze the prepared state. Disable the CLI grant and bind the copies. Break the RP and require a browser SecurityError. Restore the original bindings, prepared WebAuthn policy and client flag with the recovery service. Compare both nodes and require a fresh password and TOTP login. | This target retains OTP, enrolled keys, audit configuration and the unbound copies. It cannot restore a deleted factor. |
| Cleanup | Keep that exact session and profile A open across the new switch, fresh V1 and V2, V3–V5, temporary caller deletion and audit checks. Then close A, revoke sessions, remove OTP and repeat V1. | Any missing prerequisite withholds cleanup. Never use an OTP rollback after removal. |
| Late Tier 1 | Freeze the working post-removal policy on both nodes. Inject only an unrelated RP. Use only the service to restore the full frozen WebAuthn policy. Leave the protected bindings, closed grants and original flows untouched. | Require fresh primary UV, both same-token GETs, password-only challenge cancellation and grant denial on each node, both policy comparisons and unrelated controls in **less than 300 seconds** from detection. A successful PUT alone cannot pass. |
| Tier 2 | Freeze dispatch and retain the private receipt. Check public closures and ping. Escalate to the Administrator. For suspected exposure identify only the private route for separately authorized withdrawal. | No blind retry, database rewind, automatic restore, deletion or reimport. The fixture always tears down its own resources. No route withdrawal or notification is executed. |

The service has broad synthetic admin rights. It can change realm policy,
flows, required actions, user sessions, credentials and client settings.
Only the phase-specific writes above are exercised. The setup identity
seeds the fixture, drives planned changes and injects faults. Its audit
export after service withdrawal cannot authorize restoration. The recovery
path needs no human factor, profile A, workstation configuration, LAN DNS,
private proxy, public OIDC or Rancher. A fresh browser and an unrelated
synthetic client independently test the result. The application control
is a fixture token grant with an ID token and issuer comparison. Real
application owners still owe completed sign-ins.

For each service use, collect a local simulated unseal, successful and
failed client logins and native mutation events. Compare each notice by
event reference and UTC time within 60 seconds. Advance only the recovery
client's `notBefore` cutoff and check the issued tokens return 401 on
**each** replica. Obtain a fresh rotation token, rotate once, require
retired secret 401 and replacement 200 with a privileged read per node.
Withdraw the rotation and probe tokens too. Simulated reseal retains only
the new synthetic secret in process until the next exercise or teardown.
No live custody, independent alert acknowledgment or recovery GET audit
exception follows. The [Story 4.41 packet](../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prepare-phishing-resistant-administrator-mfa-on-shared-keycloak-result.md)
records the measured bounds and owners.

### Review a completed receipt

Keep the launcher’s SHA-256 reference separately from the private receipt.
The launcher checks the capture source digests at startup and completion.
The private `native` section contains user and admin event counts and
allowlisted projections. Check each count against its array and the 500
limit. Match the user, realm, client, session, code and credential references
to the corresponding sign-in. Check the mutation times, actors and targets.
Recompute the digest before review. Verify the capture revision, image pins,
route references, policy and effective binding time. For each of the two
`signIns` and `postRemoval` entries, compare the login and exchange projections
and their digest, then the two ordered `recordD.reads` and their digest.
Check three different sessions and two enrolled keys. The final login must
follow revocation. Keep event and claim projections private. The comparison
of actual outgoing bearer bytes exists only in the trusted pilot. Neither a
digest nor synthetic results establish a server-side READ event.

A zero exit establishes the disposable checks only. Keep the shared
operation on HOLD. Do not copy fixture routing, capture or credentials to a
shared installation. The original failed receipt remains historical evidence.

## Watch a private export

Schedule the following one-shot reader every minute with an existing
private scheduler. Use a pre-created 0700 outbox. Call the second command
once for a custody-unseal notice. It only emits a notice.

```bash
python3 -B eng/admin-exposure/recovery_watcher.py --export "$PRIVATE/master.json" "$PRIVATE/outbox"
python3 -B eng/admin-exposure/recovery_watcher.py --unseal "$PRIVATE/outbox"
```

Supply one atomically replaced 0600 JSON file in a 0700 private directory.
Set `realm` to `master`, `realmId` to the verified master ID and
`recoveryClientUuid` to the verified internal ID for `hexalith-recovery`.
Include `events` and `adminEvents` arrays from the respective native master
event exports. Cover all pages since the last successful poll with overlap.
Use a trusted exporter. Monitor its freshness and watcher failures separately.
The watcher has no Keycloak credentials or network client.

Each matching event creates one atomic 0600 JSON notice with a hashed
reference and millisecond event and receipt times. Keep notices through
the overlap period for restart deduplication. The local outbox is the
delivery boundary tested here. A private notification relay and its
independent acknowledgments remain P6 work. Never publish raw exports or
use this rehearsal to mark a live delivery successful.

Run the browser-boundary tests with `node --test eng/admin-exposure/keycloak-lab/mfa.test.cjs`.
Run the offline Python tests with
`TMPDIR="$HOME" run-with-temp python3 -B -m unittest discover -s eng/admin-exposure`.

### Review the recovery supplement

Compare the saved SHA-256 with the private receipt before evaluating
individual fields. Verify the source digests, all image pins and cleanup.
For each of `preflight`, `recovery` and `late.recovery`, join the recovery
audit projections to the final timeline and each `noticeRef` to exactly
one outbox receipt. Check event types, UTC times, actor and target,
the one-minute bound, both withdrawal matrices and the rotation order.
Confirm both baseline hashes agree before each fault and match after repair.
For the fourth sign-in under `late`, use the new rebind and convergence
time in the policy and read checks. Compare with the detection timestamp
through confirmation on the second node. Keep the final custody timestamps
separate from the restoration clock.

The six Tier 0 cases use the seeded before and after hashes. The nine
Tier 2 cases simulate the first write locally and exercise the real guard
and public fixture checks. An actual failed run retains a HOLD result
with its stop code, dispatch count and available partial evidence when
the launcher can complete teardown and write the receipt. An absent
receipt, failed public verification or incomplete recovery is a gap.
Never infer restoration from a successful containment check.

On 27 December 2026 receipt `7bbf81b9e5e51caa` measured 20.687 seconds
with OTP intact and **12.858 seconds after removal**, including the fresh
sign-in, both reads, denials and continuity. The latter reached simulated
reseal in 16.541 seconds from detection. The slowest of 42 local notices
took 19.245 seconds. These timings apply only to this fixture.
