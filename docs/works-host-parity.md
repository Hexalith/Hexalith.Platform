# Works host parity and rollback

Current Development startup also requires the [private owner catalog profile](works-development-catalog-profile.md).
The canonical proof supplies it before composition; retained state never receives automatically regenerated digest material.

The EventStore receiver withdraws the nested scalar workload-status grant: Dapr 1.18 trie semantics already deny the compiled two-parameter status endpoint under that spelling. Human status and the other finite grants remain; the unmatched one-segment workload prefix is now denied too. This narrows that unmatched path and does not claim identical decisions for every URI.

The explicitly enumerated SDK 4.0.2, 4.0.3 and 4.0.4 capability branches preserve the published trusted-effects controller annotation. The bound published Builds tuple selects the SDK version. Capability branches alone do not select a catalog or grant tuple acceptance; genuine owner publication and fresh canonical full/CI proofs remain required for consumer acceptance.

## Canonical local and CI profiles

All profiles, including preparation, reject unexpected Registry caller
overrides before starting children or creating evidence. With ordinary
inputs, both live profiles retain telemetry and retained-host preflight
before stopping at the Registry access gate ahead of Registry launch.
Preparation and offline checks give no live qualification credit.

`eng/verify-works-host.sh --profile full` is the default local gate. It runs source Debug and public-package Release consumer checks, followed by every explicit live R1–R11 proof and complete-fleet rollback. `--profile ci` runs only the public-package Release consumer configuration. The explicitly accepted test-only source exceptions are unpublished Platform.Identity, Platform.Composition, conditional Platform.Works.Runtime and the eleven linked Parties authority/query sources compiled into Works IntegrationTests. Parties.Client and Parties.Contracts remain catalog-selected public NuGet packages. `linkedFixtureSources` binds the exact linked authority/query bytes from `HexalithPartiesRoot`. The Composition exception is hash-bound from the Platform tree the consumer compiles (`PlatformWorksRuntimeRoot`), including its linked `DaprSelfHostedMtls.cs`. Runtime SDK executables still build in Release from independently qualified exact public producer source with packaged external dependencies.

The Builds catalog (`HexalithDaprRuntimeVersion` and `HexalithDaprCliVersion`) is the single Dapr version authority for the Works fleet: `WorksPreviewModel` composes Sentry, Placement and Scheduler from it through `CompositionToolchainPins`, and `eng/works_toolchain.py` derives the sidecar runtime and CLI from the same catalog, resolved exactly like `HexalithBuildsRoot`. Platform binds the selected version to the SHA-256 of the Linux `daprd` executable. The [1.19.2 record](../config/works-proof-toolchains/1.19.2.json) and the [1.19.1 record](../config/works-proof-toolchain.json) support their corresponding Builds releases. An unrecognized catalog runtime fails the toolchain check. CI reads the derived pins through `eng/works_toolchain.py` for both the parity lane and the ordinary lane (`dapr-version` and `dapr-runtime-version`). The canonical gate checks the installed version and runtime hash, requires that the toolchain came from the same catalog that selects the SDK, and refuses either isolated launcher (live fleet or retained preflight) unless it executes those exact bytes, all before any live lane; the Works CI coordinator independently requires the executed hash to equal the Platform pin. An owned local self-invocation comparison of the exact hosted 1.18.3 binary showed missing caller attribution and preservation of a spoofed `dapr-caller-app-id`; the qualified 1.18.7 binary stamps the actual `works` caller and overwrites the spoof. That probe did not enable mTLS and does not qualify a production deployment. The production profile requires `daprRuntimeVersion >= 1.18.7` as a numeric qualified floor (1.18.8, 1.18.10, 1.19.0 and 2.0.0 admissible; 1.9.0 and 1.18.6 refused), and its JSON schema is tested against the same cases; preview admission remains closed. Hosted run [39674116771](https://github.com/Hexalith/Hexalith.Works/actions/runs/39674116771) passed the Release/package CI profile on the earlier pins; the Builds-derived toolchain, the 3.127.0 producer selection and the changed verifier inputs require fresh complete qualification; the earlier 3.126.1 selection's qualification is recorded with the Works Story 4.9 evidence.

Both profiles execute the same live recovery, callback, historical lifecycle/security, restart, HA, mTLS, shared rebuild and retained-fleet rollback path. Both retain public producer qualification and final source, fixture, archive, runtime and launcher closure. The CI ledger records `profile.name=ci`, only `Release` in consumer configurations, checks and dependency modes, and source conformance as not requested. The deployed Works coordinator still requires the legacy `profile.agentsConfiguration=Release` compatibility field. `--prepare-only` remains nonqualifying in either profile. Both still require status `passed-disposable-synthetic-parity-and-rollback`, all 44 proof kinds and complete rollback.

Platform model tests prepare the selected Works owner through its real build. Their child build inherits the parent test build's selected configuration, SDK source root/version, source/package switches and artifacts root. Parent and child explicitly select the same SDK and serializer source switches, including for a direct `--runtime-sdk-root` invocation with conflicting ambient settings. Reusing that output context preserves the SDK's embedded debug paths and exact loaded assembly bytes; matching version strings alone is insufficient. The SDK's loaded-module and exact-byte checks remain mandatory.

The `host-evidence` job in Platform's tuple CI runs the verifier and component regression suites. It also runs the Agents Full refusal and LocalScaffold build in Release/package mode using the same authenticated Builds checkout and verified published tooling. Platform retains the producer context, signed artifact identity and lane logs. The Agents custody and EventStore guard suites record their exact configuration, dependency mode and command in `command.json`. Release attempt identity includes that mode, and the default Debug attempt identity remains compatible with historical local attempts.

Fixture binding includes the complete IntegrationTests and Testing project inputs, copied golden resources,
and root runner configuration, excluding generated outputs relative to each owning source tree and refusing
symbolic links. The complete consumer output, including copied resources, runner settings and compiled test
dependencies, is bound before supporting tests execute and re-enumerated at final closure. SDK source
exports separately record the selected Builds catalog location, its resolved target and all Props bytes;
these inputs are checked again during producer qualification and final closure. Platform CI exercises the
closure checks for source membership, artifacts, helpers, fixtures and host port reservations. Verifier commands
run in owned POSIX process groups; timeout, cancellation and completion clean surviving members of that group.
Processes that explicitly detach into another session require their caller's separate lifecycle cleanup.
These deterministic controls do not replace a fresh complete live qualification.

The Works-owned CI bootstrap supplies root-declared dependencies and an exact public SDK export to this verifier; it owns no topology or proof implementation. For isolated execution, `works_host_snapshot.create(..., upstream_origin=...)` additionally binds the original owner working overlay to a run-owned Git origin and its execution export. Admission and final closure verify all three ordinary source inventories and selected revisions, while the existing dependency-link/catalog binding remains on the isolated origin/export. Any relevant original-owner, isolated-origin or execution-export drift refuses qualification. Default snapshot callers retain their existing binding contract.

## Registry qualification in Development

The Works coordinator may advance its Platform reference after the reviewed Works product
revision is selected. The deployment reads the committed Platform gitlink and checks out that
exact revision in an ordinary, clean `references/Hexalith.Works` directory. The coordinator
and the deployed owner retain separate revision and source checks. The archived 7.2.0
preflight uses [the retained Works receiver policy](../DaprComponents/retained/accesscontrol.works.yaml)
because its catalog authenticates only the original subscriber. The active Works receiver
keeps both authenticated replay routes.

For the Registry race, the verifier prebuilds one Works writer, the remote Platform
EventStoreHost, Operations and Admin in a separate Release output. Platform and Works
must select the same published SDK, including support for the second subscriber domain and
the `EventStoreSubscriptionProcessed` request feature. SDK 7.2.0 lacks these capabilities.
The single Operations process receives `EventStoreOperations__AdditionalSubscriberDomains__0=work-tree`.
The two data topics use separate subscriber dead-letter actors and the existing replay grants.
The lane rejects proof assemblies, startup hooks, fixture environment callbacks, alternate
identity providers and extra writers.

The Works process receives one Platform `IReminderDelegationTokenProvider` and the
SDK workload assertion issuer. EventStoreHost authenticates the Keycloak assertion
for workload `works`, audience `eventstore` and the trusted-effect operation alone.
The same-user pipe carries one bounded request per connection. Its name confers no
authority. Each attempt, including a retained retry, reads the source actor again
and checks its contiguous committed history. The deployed Works.Server reconstructs
the command from the addressed envelope. Only a Registry `ChildRequested` can
authorize `works.registry-admit` for the original parent and request. Conflict
issuance also replays the Registry prefix through the addressed `EdgeRefused`.
The original request, parent, request ID and both digests must agree. Parent
admission uses the creation and re-estimation history at that position to
verify the inherited Unit. Later changes cannot rewrite the original decision.
Ordinary callers cannot record conflicts.

EventStoreHost signs a fresh 60-second RS256 delegation for `eventstore-gateway`.
Only the delegation verifier trusts this per-process key. The SDK checks the signed
effect, source, causation, target and canonical intent. Platform also verifies the
exact command bytes and derived message and idempotency keys on all seven Registry
commands. The effect identity survives retry. A restart requires fresh issuance.

Before dispatch, the actor requires all 21 live intents, exactly one owner
evidence adapter and the composed authority and retention services. Each start
records the catalog file digest in both processes. Their digests must match.
The race uses a single tenant with depth 32 and quota 1. The verifier compares
the writer's effective settings with that policy on both starts. Keep credentials,
delegations, command bytes and source events out of evidence.

### Registry access handoff for Story 13.2

For Story 13.1 use the [readiness plan](implementation/story-13-1-readiness.md)
and [design approved for preparation only](implementation/story-13-1-operator-decision.md).
The standalone caller has offline coverage only. Keep Story 13.1 open
and Story 13.2 on hold.

**Step 5b remains blocked.** The [reviewed selection](../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md#selection-to-reproduce-before-engineering)
uses Platform `5943841526f68eb754888c7069035d765b874da7`,
Works `c64fd8387379d8ab3fe06978d135f79d5032e7f5`,
Builds 6.22.2 `13b0e048675ee8e3aa2a97eaa9e322d87bad680c` and
EventStore 7.4.0 `713f7c77071133f39b4246d3fc15b7ec63d9880f`.
The Platform changes include the [default-off realm template](contracts/realm-contract-v1.md#development-works-registry-ui-template),
the confidential server component, the verifier and the optional Registry
actor binding. Re-review the guard hashes and all three source revisions
before qualification. The five Dapr guards, owner pins and catalog policies
remain unchanged.

### Server and gateway integration

The pinned Works harness still consumes credentials directly and the
pinned gateway still permits tenant-wide status. Never supply the harness
with a credential. The companion Works and EventStore changes require
owner review and adoption. The verifier retains only the tenant in its
child environment. The updated Works harness refuses Registry before
starting the fleet and refuses fixture signing for this tenant family.

* Call `WorksRegistryServer.BindAsync` once on the approved dedicated
  Development host before serving requests. Configure authentication,
  authorization and antiforgery services. Require the exact approved
  redirect in both the protected decision and the UI opt-in. The protected
  decision supplies the HTTPS gateway origin. Changing either endpoint
  requires a new host binding. Supply the independent client secret, a
  protected operator check and a teardown function that returns true only
  after verified revocation.
  Keep all request bodies, authorization URLs, cookies and form values out
  of logs, traces and evidence. Use the returned server only within the
  confidential process. Do not expose a forwarding endpoint.
* The host must provide an authenticated operator session for a same-origin POST
  with antiforgery validation. The browser receives a short-lived Secure,
  HttpOnly host cookie. The issuer returns the code, state and issuer via
  `form_post` to the exact HTTPS callback. Confirm browser support for this
  cross-site POST, cookie delivery and the issuer parameter on the selected
  realm. The callback consumes the binding once, checks state and issuer,
  completes S256 exchange inside the server and returns no credential.
  Await `WaitForLoginAsync` before using the server on each start.
  A failed or timed-out attempt requires teardown and a new approved login.
* Use `WorksRegistryRunAuthority.ForServer` with the protected operator
  reader and a separate `ForGateway` view of the same selection. Register
  exactly one gateway instance as `IWorksRegistryAuthority` before actor
  registration. The human bearer requires the approved HTTPS authority and
  a TLS connection. Login also requires the exact same-origin POST.
  The gateway needs only this read-only view, never the client secret.
  Pin the run signing key, loopback issuer, ready realm instance, approved
  subject, tenant, decision expiry and maximum access lifetime. The
  current-authority callback must check readiness, grants, revocation and
  approval for that decision and realm. With a token ID it must additionally
  confirm that exact active human session and reject indirect origins.
  Use a unique opaque enrollment ID, realm instance and signing key on each
  start under the same run decisions. Never derive them from caller data.
  The [adapter instructions](implementation/story-13-1-readiness.md#adapter-integration)
  describe the protected reads and independent cleanup checks.
* `WorksRegistryUiGateway` takes the approved exact stream addresses
  from that same protected selection. Source binding requires EventStore
  `RestrictedHumanGateway` and `CommandStatusOwnership` plus Works
  `RegistryUiCommandPolicy`. Missing owners or enrollment refuse activation.
  Existing catalog and authorization checks still run. Only submit, status
  and aggregate stream pages are eligible on the human scheme.
* On the dedicated gateway EventStore writes a payload-free receipt and a
  unique command version in one Dapr transaction. An ordinary replacement
  deletes the receipt atomically with the write. Other gateways retain their
  existing archive mode. Qualify per-operation TTL, atomicity and strong
  reads on the selected component. Check enrollment, tenant, message,
  expiry and permitted address before loading only the enrolled version.
  EventStore checks correspondence and shape and rereads the receipt before
  fetching status. Verify unrelated polls cause zero payload and status reads.
  An accepted submission with unavailable ownership may already have run.
  Stop on `accepted-status-unavailable` and reconcile independently. Never
  resubmit automatically or infer a poll URL.
  Missing, legacy or expired evidence denies polling. Replay cannot inherit
  the enrollment. Domain-wide reads and projection rebuilds remain excluded.
* On restart use `RestartAsync` with the next protected enrollment and
  fresh client secret and distinct realm instance. This ends the previous
  session and retains custody of the prior inode. Complete a fresh interactive
  login before replacing it. Treat unverified revocation as a cleanup failure.
  Dispose the server on every exit and verify operator cleanup separately.

The callback host, authoritative enrollment checks and session revocation
must come from the approved run. Record their nonsecret references, the
approved subject reference, tenant, scope, decision references, time and
expiry together. Missing endpoints or providers block activation.
No default implementation asserts approval. These local owner changes
remain undeployed and the verifier still refuses live enablement.

Run the metadata check below with **inert data only**. It accepts just the two
named caller inputs, checks the tenant and Linux file metadata without
reading contents, then exits 1 with the custody and enforcement prerequisite.
It creates no host, race, recovery XML or evidence. The offline
`WorksRegistryAccessTests` exercise file contents, rotation and cancellation
using random markers and simulated owner decisions. The Identity suite
uses ephemeral signatures and in-memory HTTP responses. Follow the
[offline Registry rehearsal](package-catalog-qualification.md#works-registry-offline-rehearsal)
only on its historical Platform snapshot. Its fixed 20-intent owner and
pre-dispatcher EventStore are incompatible with this 21-intent contract.
The current caller supplies 24 inputs. Four command types are permitted,
17 are excluded and both parented Create controls are denied. Each start
has 55 observations including polls, pages and other denials. Ordinary
`RecordChildConflict` and `SpawnChild` must produce no dispatch or append. The SDK handler uses substitute stores and actor transport.
The source leg requires the selected EventStore projects and the prepared
Works binaries. The package leg runs after the producer copies are removed.
These checks do not qualify a live login or durable effects.

```bash
run-with-temp bash -eu -c '
  umask 077
  export WORKS_REGISTRY_TENANT=sdk415-tree-probe
  export WORKS_REGISTRY_BEARER_FILE="$TMPDIR/access"
  printf "%s" inert > "$WORKS_REGISTRY_BEARER_FILE"
  python3 -B eng/verify_works_host.py --registry-access --artifacts-path "$TMPDIR/evidence"
'
```

The separate `--registry-access-only` entry accepts no other options. It
requires the two caller inputs, signed release and host records, matching
stable packages, and the [protected manager](../infrastructure/works-registry/README.md).
The metadata example above cannot enter this flow. Leave the private mount
and leaf absent for allocation. The retained server alone handles access.
Each start uses an empty independent scope. The coordinator compares the
gateway observations with the confidential transcript and writes
`registry-access.json` only after verified rollback. The report marks
destructive local controls incomplete until separately released repetitions
have evidence. Never pass these credentials to the race or either harness.

The following procedure requires owner integration and human approval.

1. Reproduce the exact selection and agree on source with Works. Complete
   [all pre-launch checks](../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/epic-qualify-the-works-registry.md#checks-before-live-work)
   including EventStore G1 and AD-26 and Works G5. Record Identity approval
   of client, callback, custody, grants and renewal, plus authorized realm
   operator approval of the ordinary subject and disposable tenant. Record
   approver, role, time, scope, expiry and decision reference without secrets.
2. Select one Development writer, one canonical tenant, depth 32 and quota
   one. Exclude Platform Identity, synthetic identity, test issuers, Folders
   probe and fixture injection. Keep the two caller inputs shown above.
   The file must have an absolute physical Linux path inside the server,
   outside all source and evidence roots, in a 0700 directory owned by the
   server user. Include Platform, Works and EventStore in the protected list
   of source roots, including any separate build checkouts. Require
   a single-link regular file owned by the server user, 0400 or 0600,
   1–32768 bytes. Reject linked components, blank or malformed contents.
3. Keep one confidential server running across both realm starts. A new
   server cannot take over an unknown stale file. The operator must first
   revoke old access, remove stale files and verify cleanup.
   Wait for realm readiness on **each** start under a finite deadline.
   Verify protected enrollment and log in through the approved server.
   Rotate access by atomic replacement at the same path with a private
   same-directory file. Keep refresh material separate and rotate with zero
   reuse. Require a new login or re-enrollment on realm recreation, issuer
   change or enrollment change. Before every submission, poll and individual
   stream page reread access and validate signature, run issuer, audience,
   subject, client, surface, current grants, revocation and lifetime. Stop
   immediately on failure, cancellation or timeout. The 30-second interactive
   deadline includes the callback and exchange. Check the current human
   session again before refresh. A cancelled operation waiting for the
   session lock retires the server. Dispose it and verify cleanup before
   starting a replacement. Never fall back to stale access.
4. On both starts exercise independent roots without contention against the
   [entire caller matrix](../_bmad-output/initiative-platform/tickets/epic-qualify-the-works-registry/tickets/story-authorize-a-development-ui-caller-across-works-restarts.md#verification).
   Confirm denied requests cause no privileged read, dispatch or append
   and leave stream heads unchanged. Retain sanitized per-start issuer and
   policy identifiers, decisions, renewal and cleanup outcomes only.
5. On every exit revoke disposable grants and sessions, remove the run
   client, credentials, staging files and disposable realm, and verify
   cleanup. Report incomplete cleanup and withhold the handoff. Require
   fresh access for each run. Independent deployment belongs to 13.2,
   joint acceptance to 13.3. Neither is authorized by the offline checks.

### Later race evidence requirements

Only after separate authorization, the sole race result belongs in `gate/platform-recovery.xml`. Other recovery tests retain
their fixture runtime in `gate/platform-recovery-fixtures.xml`. Both starts must be healthy
and bind to distinct managed processes. A file in `gate/registry-callbacks/` binds both
successful SDK deliveries to one of the observed Works process IDs and the selected tenant.
Replay, duplicate acknowledgements and skipped messages cannot satisfy this check.
The existing persisted-state matrix, reconciliation, isolation and full rollback are still required.

## Historical qualification records

The qualification records below preserve their exact historical revisions and profiles. New source or profile changes require fresh complete runs; these older packets are not relabeled.

Story 4.16 synthetic parity and rollback are **qualified on public EventStore 3.126.0**. The implementation is ready for review.
The accepted 4.15 evidence remains preserved. A passing supporting build or an
individual live scenario does not accept the complete Works gate. The retained
Works AppHost and ServiceDefaults stay usable until 4.16 acceptance and the
subsequent 4.9 cutover.

Public 3.124.0 failed automatic named projection catch-up; its
[public failure record](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/root-acceptance-2026-10-16/public-3.124.0/public-r4-blocker.json)
is retained. Public EventStore 3.125.1 (tag `v3.125.1`, producer
`55432c50d4b6f1666b4bd6d4a60bfc263b2d0e0b`) contains both producer corrections.
The first canonical 3.125.1 run on 2026-10-18 is
[historical supporting evidence](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/public-3.125.1-2026-10-18/README.md)
only. Review iteration 1 found that it replaced Platform's own Works hosting
startup, ran at fixture-injected rate limits, declared per-row proofs from phase
names and probed mTLS without a server-side refusal. Only a fresh canonical run
on the corrected graph can qualify this gate.

That fresh run exited 0 on 2026-10-18 with status
`passed-disposable-synthetic-parity-and-rollback`. All eleven rows derived their
four proofs from field-bound phases, with zero skips, nine Platform starts and one
retained-host rollback start; every Platform `works` and `works-ha` host loaded
Platform's hosting startup first. Its
[review iteration 1 result](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/review1-corrections-2026-10-18/canonical-admission/result.json)
is now historical supporting evidence.

Review iteration 2 found that the live restart and rollback queries passed only
through coordinator authority the fixture added, and that the fixture still set
keys Platform composes. The fresh run on that corrected graph exited 0 on
2026-10-19 with status `passed-disposable-synthetic-parity-and-rollback`: all
eleven rows passed with zero skips, every live query a proof reads was a delegated
Executor query, and no `platform-target` start set a key Platform composed outside
the three permitted shapes. Its
[iteration 2 result](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/review2-corrections-2026-10-19/canonical-admission/result.json)
is now historical supporting evidence.

Review iteration 3 found three gaps. The EventStore receiver refused Admin.Server,
which the SDK's production template grants. A startup alert point could satisfy
the alert-raise proofs. The composition guard compared only fixture writes
evaluated on an empty environment. The fresh run on that corrected graph exited 0
on 2026-10-19 with status `passed-disposable-synthetic-parity-and-rollback`: all
eleven rows passed with zero skips. Each alert raise followed the phase's observed
Degraded state, and no `platform-target` start removed or changed a key Platform
composed. Its
[iteration 3 result](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/review3-corrections-2026-10-19/canonical-admission/result.json)
retains the command, ledger, logs and outcome records. Acceptance stays with
independent review.

The owner selected public **3.126.0** for fresh requalification on 2026-10-19. Earlier results above qualify only their recorded 3.125.1 graphs; 3.126.0 acceptance requires a new complete verifier run.

The fresh [3.126.0 packet](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/public-3.126.0-2026-10-19/README.md) records canonical exit 0, all eleven rows, complete rollback, zero skips, and a separate 4/4 retained-host source Debug pass. Concurrent Platform and Builds edits were preserved by running from the recorded isolated source snapshot. Story 4.9 cutover remains separate.

The review iteration 6 corrections (T213–T219) changed the verifier and its tests,
so the [corrections packet](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/review6-corrections-2026-10-20/README.md)
requalified the same graph on 2026-10-20 with canonical exit 0, all eleven rows,
complete rollback and zero skips on verifier `add0f90e`. That run applies to the historical graph; the
2026-10-19 packet binds its earlier verifier.

To repeat that run, build the isolated workspace its
[isolation provenance](../../works/_bmad-output/implementation-artifacts/evidence/story-4-16/review6-corrections-2026-10-20/isolated-platform.json)
records: an ordinary-source export of Platform base
`f0e33167fcdb5f539da159c54f7505b72a65c9b2` plus the four reviewed overlay files
`apphost.cs`, `eng/verify_works_host.py`, `eng/test_verify_works_host.py` and
`docs/works-host-parity.md`, taken from Platform commit
`56e36a269e8296022293f02643aac67e174c1fd0`, whose blobs match the recorded hashes.
The export leaves every root-declared `references/*` path empty. Link Builds to an
ordinary-source export of the bound catalog commit (the live Builds checkout may
have moved since qualification), EventStore to an exact `v3.126.0` export, Works
to the selected Works checkout, and each other reference to the matching
initialized checkout of the Platform source, as the qualified run did; those other
links are not hash-bound. Topology tests also read Works at the workspace's
`../works` sibling before the live verifier applies `--works-root`, so an existing
sibling must resolve to the selected Works checkout.

Save the block as a script and run it with `bash` rather than pasting it into an
interactive shell. `set -euo pipefail` stops at the first failing step, and the
script refuses any export, workspace or evidence path that already exists instead
of extracting over it or linking into it:

```bash
set -euo pipefail
WORKS_PARITY_WORKS_ROOT=/home/administrator/projects/hexalith/works
WORKS_PARITY_PLATFORM_SOURCE=/home/administrator/projects/hexalith/platform
WORKS_PARITY_PLATFORM_ROOT=/absolute/isolated/workspace/platform
WORKS_PARITY_BUILDS_ROOT=/tmp/works-parity-builds-b435f2e-source
WORKS_PARITY_SDK_ROOT=/tmp/works-parity-sdk-3.126.0
WORKS_PARITY_ARTIFACTS=/tmp/works-parity-new-run
for path in "$WORKS_PARITY_PLATFORM_ROOT" "$WORKS_PARITY_BUILDS_ROOT" "$WORKS_PARITY_SDK_ROOT" "$WORKS_PARITY_ARTIFACTS"; do
  if [ -e "$path" ] || [ -L "$path" ]; then echo "Choose a fresh path: $path" >&2; exit 1; fi
done
# Isolated Platform: the base export plus the four reviewed overlay blobs.
mkdir -p "$WORKS_PARITY_PLATFORM_ROOT"
git -C "$WORKS_PARITY_PLATFORM_SOURCE" archive f0e33167fcdb5f539da159c54f7505b72a65c9b2 | tar -x -C "$WORKS_PARITY_PLATFORM_ROOT"
for overlay in apphost.cs eng/verify_works_host.py eng/test_verify_works_host.py docs/works-host-parity.md; do
  git -C "$WORKS_PARITY_PLATFORM_SOURCE" cat-file blob "56e36a269e8296022293f02643aac67e174c1fd0:$overlay" > "$WORKS_PARITY_PLATFORM_ROOT/$overlay"
done
# The bound Builds catalog and the exact SDK tag as ordinary source.
mkdir "$WORKS_PARITY_BUILDS_ROOT" "$WORKS_PARITY_SDK_ROOT"
git -C "$WORKS_PARITY_WORKS_ROOT/references/Hexalith.Builds" archive b435f2e3b3892e03f69322d24de6003b0baf7a7d | tar -x -C "$WORKS_PARITY_BUILDS_ROOT"
git -C "$WORKS_PARITY_WORKS_ROOT/references/Hexalith.EventStore" archive v3.126.0 | tar -x -C "$WORKS_PARITY_SDK_ROOT"
# git archive applies eol attributes; restore the one rewritten SDK blob byte for byte.
git -C "$WORKS_PARITY_WORKS_ROOT/references/Hexalith.EventStore" cat-file blob v3.126.0:global.json > "$WORKS_PARITY_SDK_ROOT/global.json"
# Replace each empty root-declared reference path with its selected source. rmdir refuses a
# non-empty path and ln -T never links into an existing directory; no nested Git checkout is created.
rmdir "$WORKS_PARITY_SDK_ROOT/references/Hexalith.Builds"
ln -sT "$WORKS_PARITY_BUILDS_ROOT" "$WORKS_PARITY_SDK_ROOT/references/Hexalith.Builds"
for reference in "$WORKS_PARITY_PLATFORM_ROOT"/references/*; do
  name="$(basename "$reference")"
  case "$name" in
    Hexalith.Builds) target="$WORKS_PARITY_BUILDS_ROOT" ;;
    Hexalith.EventStore) target="$WORKS_PARITY_SDK_ROOT" ;;
    Hexalith.Works) target="$WORKS_PARITY_WORKS_ROOT" ;;
    *) target="$WORKS_PARITY_PLATFORM_SOURCE/references/$name" ;;
  esac
  rmdir "$reference"
  ln -sT "$target" "$reference"
done
# Required by the Platform topology tests as well as the explicit live selection.
works_sibling="$(dirname "$WORKS_PARITY_PLATFORM_ROOT")/works"
if [ -e "$works_sibling" ] || [ -L "$works_sibling" ]; then
  [ "$(realpath "$works_sibling")" = "$(realpath "$WORKS_PARITY_WORKS_ROOT")" ] || { echo "Not the selected Works checkout: $works_sibling" >&2; exit 1; }
else
  ln -sT "$WORKS_PARITY_WORKS_ROOT" "$works_sibling"
fi
cd "$WORKS_PARITY_PLATFORM_ROOT"
HexalithBuildsRoot="$WORKS_PARITY_BUILDS_ROOT" \
HexalithEventStoreRoot="$WORKS_PARITY_SDK_ROOT" \
bash eng/verify-works-host.sh --works-root "$WORKS_PARITY_WORKS_ROOT" --runtime-sdk-root "$WORKS_PARITY_SDK_ROOT" --artifacts-path "$WORKS_PARITY_ARTIFACTS"
```

`--runtime-sdk-root` is required when the Works EventStore gitlink is not exactly
the selected tag commit: without it the verifier qualifies the gitlink source
against the selected public archives and refuses any differing runtime/build files.
The export must come from the root-declared SDK checkout's object store. The
ordinary-source Builds export pins the qualified catalog and compatible dependency
versions independently of subsequent shared-checkout changes. `HexalithBuildsRoot`
and `HexalithEventStoreRoot` preserve those same selections in child builds. No
shared checkout is mutated.

Choose a fresh, empty artifacts directory for each attempt. The verifier records
each exact command, working directory, exit result and log hash in `ledger.json`,
including the first failing command. It builds the actual `apphost.cs` file entry
and a separate Works qualification consumer. Live tests require that exact host
assembly, its SHA-256 and the selected Platform root. They cannot fall back to the
retained Works host. Only the explicit rollback phase selects that host.

`--runtime-sdk-root /absolute/producer-source` selects an explicit SDK source
directory, including an extracted official producer archive. Admission compares
every `src/**` file except `bin`/`obj` build outputs, plus the three central build
files, by path and Git blob with the official commit trees bound to the restored
public packages and the named `v<version>` tag. Props, targets, JSON and resource
inputs are qualified like C# sources. Modified, missing, extra, linked or foreign
producer source fails; a matching version label alone cannot qualify it.

`--prepare-only` exits successfully when preparation passes, with status
`preparation-passed; parity-incomplete`. Acceptance requires the full command to
exit zero, status `passed-disposable-synthetic-parity-and-rollback`, all eleven
rows passed, complete rollback, all required persisted phases, and executed test
inventories with zero failures, skips, errors or missing methods. An incomplete
ledger remains incomplete even when some supporting checks pass.

## Scope and prerequisites

This gate uses disposable synthetic data, an owned Redis container, a dedicated
Scheduler volume and generated local mTLS certificates. It requires Docker,
the catalog-compatible .NET/Aspire/Dapr tools, restored root-declared dependencies,
and the existing local Dapr prerequisites checked by the harness. The two-host trust
probe also needs the host `openssl` CLI (OpenSSL 1.1.1 or later): the owned Sentry
issues Ed25519 credentials, and .NET cannot sign the probe's client certificate with
them. The verifier also needs outbound HTTPS. It fetches the producer's official
commit, tree and `v<version>` tag receipts from `api.github.com`. The optional
`GITHUB_TOKEN` authenticates only that official repository's Git API requests
to avoid shared anonymous rate limits; it is excluded from redirected requests
and other repository paths. Hosted CI supplies its read-only job token.
The verifier restores any
published EventStore package missing from the local NuGet cache from nuget.org
(`https://api.nuget.org/v3/index.json`), the provenance source every restored
package must record. Without that access the run fails with a recorded failure.
The preview allocates private Sentry, placement and scheduler host ports; the
harness binds its selected control-plane listeners for each owned topology.
Those default to Sentry 50001, placement 51005 and scheduler 51006; set all of
`WORKS_PLATFORM_SENTRY_PORT`, `WORKS_PLATFORM_PLACEMENT_PORT` and
`WORKS_PLATFORM_SCHEDULER_PORT` to select others. Occupied bindings fail startup.
Application and sidecar endpoints are isolated from unrelated running sessions.
Each live start also gives every sidecar a run-owned SQLite name-resolution
registry derived from its exact configuration. Default mDNS discovery would
round-robin app IDs such as `eventstore` with an unrelated local session's
sidecar; on 2026-10-18 that cross-talk failed every other Works invocation with
a TLS handshake error. A direct developer run of the preview outside this fixture
still uses default mDNS discovery. The fixture tears down only its owned resources;
it does not stop foreign hosts.

Debug development consumers use source references. Release consumers restore the
published EventStore graph selected by the bound Platform Builds catalog.
The verifier reads that single stable selection. It refuses a Works
consumer whose default pin in either `Directory.Build.props` or
`Directory.Packages.props` differs, and a file host whose `#:package`
`Hexalith.EventStore.*` directives in `apphost.cs` differ. It binds the explicit producer source to the
official `v<version>` release tag as well as the commit and trees named by the
restored archives. The ledger records package archive hashes and
NuGet provenance, source consumers, host identity and the actual compatible runtime
inventory used during restore. Source-built producer executables retain their own
recorded build identity; their binaries are not relabeled as published archives.
The target qualification consumer selects the Dapr adapter from the current Builds
catalog in isolated output. It preserves the retained Works consumer's pin.
Platform.Identity remains an explicitly identified test-only source dependency.

## Historical producer and consumer evidence (3.126.0)

The table and proof descriptions in this section retain their public **3.126.0** scope
(tag `v3.126.0`, producer `fcf78d6cafb6c0c9f52dc350a9a09aff54ded288`). They do not
qualify the current catalog selection. Each newly selected producer requires fresh
canonical full and CI evidence. The executable ledger owns exact hashes, commands
and outcome records; this historical table does not assert a current pass.

| Row | Published producer/API | Actual consumer | Required target evidence |
| --- | --- | --- | --- |
| R1 | EventStore.Aspire: `AddHexalithEventStore`, `AddEventStoreDomainModule` | Platform `WorksPreviewModel` | Actual file-host composition, durable lifecycle writes, complete process membership and receiver policies |
| R2 | EventStore.DomainService/ServiceDefaults: canonical host defaults and health | Works `WorksHost`; Platform readiness/runtime adapters | Disabled recovery remains Degraded; actual OTLP recovery alert appears and clears after convergence |
| R3 | EventStore.DomainService: protected subscription/delivery | Works domain-event adapter | Actual ingress redelivery, origin/publish refusal and unchanged accepted family |
| R4 | EventStore.Client: `SharedProjectionEpochCoordinator` | Works shared rebuild handler | Every source history captured (twelve in the recovery lane, eleven in the focused lane); old generation readable during Capture/Stage; fenced delivery; complete Commit and unchanged logical family/checkpoints; the focused two-rebuild automatic catch-up fact that failed on public 3.124.0 |
| R5 | EventStore.DomainService: `IDomainQueryHandler` | Works what's-next and item-detail handlers | Own assignment and queued work visible, foreign assignment hidden, wrong actor/tenant and unavailable identity denied; restart and rollback queries are delegated Executor queries that remain usable; a non-delegated full-tenant query is refused |
| R6 | EventStore.DomainService: `AddEventStoreReminders` | Works recovery domain adapters | Lost firing/reissue, stale callback refusal, two distinct Works hosts/sidecars with primary loss, exactly one logical effect and durable receipt |
| R7 | EventStore.DomainService: `AddEventStoreProcesses` | Works process translator/catalog | Linked candidate pages, complete coverage, independent owner fencing and restart checkpoints |
| R8 | EventStore.DomainService: `ProcessDispositionService`; Client authorizer/audit interfaces | Works protected disposition endpoint; Platform runtime providers | Exact source/operator bindings, durable attributed audit before mutation, audit outage refusal, exported recovery alerts |
| R9 | EventStore.DomainService: `AddEventStoreDomainService`, `UseEventStoreDomainService` | Works executable/domain registrations | Both SDK modes selected, protected callbacks persist SDK state; final executable simplification belongs to 4.9 |
| R10 | EventStore.ServiceDefaults workload/channel authentication | Platform ACLs/profile; Works SDK ingress | mTLS, deny defaults, exact `works` routes and the SDK template's `eventstore-admin` grant on the EventStore receiver, wrong port/caller/tenant/purpose/publish refusal, incomplete or foreign production configuration refused |
| R11 | EventStore.Client: `HttpTrustedEffectSubmitter` | Works process delegation/effect policy | Distinct target receipts, replay returns the original terminal result, no repeated logical resume/cancel/expiry |

The verifier requires fresh persisted phase records from live recovery, historical,
two-host and focused projection-rebuild qualification facts. Supporting in-process SDK/domain suites do not
substitute for those target-host records. Host-start records distinguish
`platform-target` from `retained-rollback`; both bind their actual binary and owned
Scheduler volume. One target start must bind the independent `works-ha` replica
module.

Each row's `persisted`, `negative`, `restart` and `rollback` proof maps to named
phases and the state fields each phase must carry with qualifying values, for
example a `404` legacy-route status or `foreignCaClientRefusedByServer=true`. The
verifier derives `requiredProofs` from that map and fails a row whose phase is
missing, duplicated, lacks a field or carries a non-qualifying value. Cross-phase
checks also bind the restart family digest to the persisted one, and the restored
fleet, runtime binaries and replayed receipt to the Platform-written snapshot.
An alert-clear proof needs a cleared point exported after the last raise. An
alert-raise proof needs a raised point that the collector received after the phase
observed the Degraded state, and the phase records that observation time. The
Platform publisher starts Unavailable and exports `alert=1` before any health
publish, so a startup point proves no reaction to the degradation. Every
live module entry must be one of the prebuilt runtime artifacts with the same
hash. The ledger binds every Works IntegrationTests C# source outside `bin`/`obj`
as a fixture source, and the supporting set includes the telemetry-collector,
identity-fixture, composition-guard, host-selection and package-contract classes.
Once the run has started, any failure, whatever its exception type, is written to
the ledger before the nonzero exit. Network read errors are included. Only a
non-empty artifacts directory is refused without a ledger, because writing one
would overwrite earlier evidence.

The recovery lane keeps eleven sources for the five-child cascade, expiry, date
and child-completion scenarios, all of which end terminal or `InProgress`. The
Executor view shows only its own Assigned and the Queued work, so a twelfth source
stays Assigned to the synthetic Executor for the delegated restart and rollback
queries. The fixture's process profile therefore supports twelve retained sources,
with 1.9-second operations and a 56-second source quantum to satisfy the SDK's
coupled budget validation.

- **R9 negative.** The live Works host answers a fully credentialed request to the
  retired `/project` route with the canonical SDK's named-mode `404`. An
  uncredentialed request gets `401`. Neither changes the accepted family.
- **Delegated queries.** Every live query that a row's proof reads (R1, R3, R4
  and R5) is a delegated Executor query under the host's composed gateway
  workload `eventstore`, resolved through a test-only Parties identity authority.
  Each such phase records `queryIdentity`, the envelope it sent and how many
  resolutions the authority observed, and the verifier requires it. Neither host
  composes `Works:Query:PermittedCoordinatorWorkloads`, the fixture adds none, and
  the restart phase records a non-delegated full-tenant query refused as
  `Forbidden` before any identity resolution.
- **R10 negative.** The trust probe connects to the Works sidecar's internal mTLS
  gRPC endpoint. A client chained to the owned trust anchors completes HTTP/2
  setup. The sidecar itself refuses a client without a certificate and a client
  certificate from a foreign CA. The probe validates the server's exact SPIFFE
  identity under the configured root, and it rejects the genuine server when it
  expects another application's identity.
- **EventStore receiver callers.** The EventStore receiver
  (`DaprComponents/accesscontrol.yaml`) denies by default and names exactly two
  callers. `works` holds its exact command, query, status, stream-read and
  trusted-effect routes. `eventstore-admin` holds the selected producer's
  production-template grant, unchanged in substance: `/**` with GET, POST and PUT
  (`deploy/dapr/accesscontrol.yaml:34-46` at `v3.126.0`), with this topology's
  `public` trust domain and `default` namespace. Admin.Server invokes EventStore
  through its own sidecar for health, projection and backup operations, which the
  retained host also allows. The wildcard reaches the admin passthrough endpoints,
  and EventStore authorization still protects the command surface, so the grant
  adds no command authority. `WorksDaprPolicyTests` pins both callers and their
  operations, so any other caller or route fails it.

## Readiness, telemetry and privileged operations

Platform preserves the SDK's Healthy, Degraded and Unhealthy readiness meanings
for both its default text writer and Development JSON writer. HTTP 200 alone
cannot promote Degraded to healthy. Operations can start while Works recovery is
degraded, so operators retain diagnostic access.

The Platform-owned runtime publishes cached SDK process-health values on the
existing `Hexalith.EventStore.Domain.work` meter. Instruments use prefix
`eventstore.domain.recovery.`: unresolved, pending disposition/publication/
transition/observation counts, retained candidates, completeness, capacity,
availability, readiness and `alert`. `alert=1` denotes degraded, unavailable or
stale recovery; healthy fresh coverage emits zero. Samples older than fifteen
seconds alert. Reason labels come from a fixed allowlist; unknown reasons collapse
to `other`. Tenant IDs, item IDs, payloads and credentials are not metric labels.
The disposable loopback collector verifies actual OTLP HTTP/protobuf exports,
retains only these gauges and bounded reason labels, and rejects oversized or
malformed requests.

`WorksPreviewModel` composes `WORKS_PLATFORM_RUNTIME=1`, the Platform runtime's
`DOTNET_STARTUP_HOOKS` path and `ASPNETCORE_HOSTINGSTARTUPASSEMBLIES=Hexalith.Platform.Works.Runtime`
on its `works` host. Live parity appends the synthetic proof assembly after those
values with each variable's separator (`:` and `;`); it never replaces them. So
`WorksRecoveryHostingStartup`, behind its `WORKS_PLATFORM_RUNTIME` gate, registers
the recovery telemetry before the proof runs, and the proof's later registration
adds nothing. Each proof host records which hosting startups loaded, whether
Platform's registered telemetry first, and the registration count. The verifier
refuses a `platform-target` start whose `works` or `works-ha` host lacks Platform's
hosting startup, runs it after the proof, or registers the telemetry more than
once. The HA replica copies Platform's composed `works` values, including its
environment; the fixture never re-sets Platform-composed workload callers.

The verifier builds Platform's file host and the Works consumer with one
deterministic path map, so their `Hexalith.Platform.Works.Runtime.dll` compiles
are byte-identical. It refuses a run whose two compiles differ, and a start whose
loaded hosting startup or first startup hook differs from Platform's host output.
Platform's composed hook value is never replaced to make them match.

On a `platform-target` start, the fixture sets no environment key that Platform
composed for that resource, even to an equal value. The harness evaluates
Platform's own environment callbacks before the fixture configures the builder,
and the fixture's callbacks separately, and refuses the start before any resource
is built when they overlap. It evaluates the fixture's callbacks twice: on an
empty environment, which shows every key they write, and after Platform's values.
The second evaluation catches a callback that removes a composed key, or rewrites
one only where Platform composed it. Three overlaps are permitted, each with a checked
shape: the proof extends the composed hook lists; the captured, restorable
synthetic app-channel secret replaces the per-run secret through the same public
SDK helper; and the telemetry lanes redirect the orchestrator's OTLP export to the
proof's owned loopback collector. Each start records Platform's composed keys, the
fixture's keys, the permitted overlaps, and Platform's composed values for
`EventStore__RateLimiting__*`, `Authentication__Workload__AllowedCallers__*`,
`DOTNET_ENVIRONMENT`, `Works__Recovery__UseSdkRuntime` and
`Works__Projection__UseSdkDelivery`. It also records each module's launched and
in-process values. The verifier recomputes the overlap, requires the composed
values to equal the literals in `WorksPreviewModel.cs`, and requires every
launched and in-process value to equal Platform's composition.

Ordinary Platform runtime injection installs telemetry only. Synthetic disposition
authority additionally requires Development, `WORKS_SDK_PROOF=1`,
`WORKS_PLATFORM_PARITY=1` and 1..64 explicit canonical source grants. There is no
discovered or wildcard authority. Protected HTTP admission independently requires
the receiver's sidecar channel and a fresh signed operator assertion. The provider
then requires the named operator workload, `process:dispose`, exact tenant/domain/
aggregate/purpose bindings and an attributed actor. The ordinary endpoint policy
also requires `domain-service:process`; Dapr grants the operator only the exact
disposition route.

Audit uses the SDK's durable CAS store, with an attributed attempt written before
the SDK prepares any disposition mutation. Audit failure or exhausted bounded
capacity refuses mutation. These disposable providers and the authenticated
synthetic Parties identity service do not qualify production identity, custody,
delegation or audit providers. Do not copy their generated credentials into an
operational deployment.

## Development/test rate limits

EventStore's default limiter (1,000 requests per minute per tenant and 100 per
second per consumer) rejects the preview's own internal actor, projection and
recovery traffic with `429`. A swallowed projection update then leaves the
pending-date index empty, which is an open EventStore producer defect tracked in
the Works deferred-work ledger. `WorksPreviewModel` therefore composes explicit
development/test limits on its `eventstore` host:

| Setting | Value |
| --- | --- |
| `EventStore__RateLimiting__PermitLimit` | 8192 |
| `EventStore__RateLimiting__ConsumerPermitLimit` | 8192 |
| `EventStore__RateLimiting__TenantPermitLimits__anonymous` | 8192 |
| `EventStore__RateLimiting__ConsumerPermitLimits__anonymous` | 8192 |

These values carry the twelve-source parity load and keep both SDK limiters
finite. Parity runs at exactly these Platform-composed limits; the fixture injects
none. The retained Works AppHost keeps its own proof-topology limits (100000).
Production admission stays refused and must size its own limits after the
EventStore defect is fixed.

`WorksPreviewModel` also composes the `configstore` Dapr component
(`DaprComponents/configstore.yaml`, type `configuration.redis`, scoped to
`eventstore`) and references it from the `eventstore` sidecar only. EventStore's
`DaprRateLimitConfigSync` polls that store every 10 seconds. Its
`ratelimit:tenants` and `ratelimit:{tenantId}:permit-limit` keys override
`EventStore:RateLimiting:TenantPermitLimits` at runtime, so a value written there
can change a tenant's limit without a restart. The committed component points at
`localhost:6379`. The proof rebinds `configstore`, like `statestore` and `pubsub`,
to its owned Redis container. That container starts empty and the proof writes no
`ratelimit:*` key, so the run uses the composed limits above.

## Production profile policy bindings

`WorksProductionProfile` requires `brokerPolicySha256` and `networkPolicySha256`
but only checks that each is a 64-character hexadecimal value. No broker or
network policy file exists for these hashes to match yet. The owner deferred that
binding to the AD-28 production gate on 2026-10-18; that gate must supply the
committed policy files. Until then the hashes are format-checked only. Production
admission stays refused regardless, and development values for `trustDomain` and
`namespace` are refused in any letter case.

## Qualification cadence and command evidence

Works ordinary push/PR CI retains the blocking Release/public-package compilation,
consumer and test lanes. CiCd's finite owner proposal moves the unchanged complete
`platform-parity` job to `qualification.yml`: nightly at 02:23 UTC and manually.
Before a release enters the protected production environment, the exact current
`main` SHA must have both a successful push `ci.yml` run and a successful complete
`qualification.yml` run. An older nightly result cannot qualify a newer source;
run qualification manually on that exact source before releasing. The complete
qualification still uses `--profile ci`, including all eleven rows and 44 proof
kinds, Agents Full refusal and green LocalScaffold, public producer binding and
complete-fleet rollback. The default local `full` profile still adds Debug source
conformance.

After each successful command with a persisted-evidence output, the verifier parses the
whole available JSONL prefix. Invalid JSON, absent `phase`/`state` envelopes,
empty outputs and duplicate phases fail immediately with file and line details.
Objects and lists inside `state` remain valid; a partial prefix need not contain
proofs produced by later commands. Final binding independently requires all
phases, row predicates, cross-phase checks and unchanged source/runtime inputs.
The selected-runtime binary preflight's first malformed envelope therefore
refuses before telemetry, retained startup or recovery starts.

Every command entry in `ledger.json` records `startedAtUtc`, `finishedAtUtc` and
monotonic `elapsedSeconds`, even if the owned command fails to launch, times out,
returns a failure, or prefix validation refuses its output. Available exit status,
log hash and failure details remain alongside these timings. Timings measure the
command and its immediate evidence validation, not a shortened recovery budget.
The twelve-source/five-effect recovery budgets and all five recovery topology
starts remain intact.

Hosted Works run 44049423249 observed 44m12s for qualification versus 8m13s for
ordinary compilation/tests, before these changes. Approximately eight minutes
is the selected ordinary feedback target. New hosted durations require a later
authorized publication and measurement; local qualification is reported
separately and grants no hosted or release-source credit.

## Complete fleet rollback

The drill first performs Platform writes and verifies terminal receipts, query
results and complete recovery coverage. It stops the owned topology before
capturing every Redis key/value and original expiry, offline Scheduler contents,
component/receiver/resiliency configuration, certificate/key material and the
compatible runtime deployment inventory. Generated authority and digest-key bytes
remain in the protected transient fixture snapshot; committed evidence contains
only safe hashes and synthetic outcomes.

Restore reproduces the full owned key inventory and values, removes a
post-snapshot sentinel, preserves expiry semantics, and verifies Scheduler,
configuration, credential and runtime bytes against their captured inventories.
The Scheduler inventory binds every entry's type, mode, owner and link target,
including the volume root itself, plus every regular file's content hash. The
rollback start must use the snapshot's own Scheduler volume.
The original Redis serialization supplies restoration bytes. Complete binary
hash fields/values and set members use stable ordering for verification; hash-field
absolute deadlines are included. Other values retain strict serialization checks,
including stream consumer groups and pending deliveries. Startup reuses captured
component files so retained templates cannot overwrite restored configuration.
The retained Works host then starts with that restored compatible fleet. Protected
queries must remain usable, source replay must converge, and reissued trusted
effects must replay their original receipts without another logical effect.
The restore phase records its own re-observations, not the snapshot's variables:
the stopped restored fleet is re-inventoried before the retained start, the runtime
binaries are re-hashed inside it, and counts and flags are the values it observed.
A re-observation cannot reproduce Redis's original DUMP encoding of unordered
hashes and sets, so it omits that capture-only inventory; every other fleet entry,
including the canonical logical value inventory, must equal the snapshot.
Projection-only restore, a changed receiver policy, or a mixed binary/state fleet
cannot qualify this drill.

This synthetic exercise does not admit real data or new catalogs. AD-28 restore
and approval gates still apply before that admission. Production Works preview
composition refuses even a structurally valid profile until the Maintainer's
time-bounded exception and qualified provider bindings exist.

## Agents and cutover boundaries

The user-approved 4.16 contract preserves the default Agents Full refusal:

```text
./eng/verify-agents-host.sh
exit 1: DependencyNotAvailable: EXT-HOST-1
```

`--mode LocalScaffold` must pass. Full Agents qualification remains unavailable
and is not a prerequisite for this independent Works gate. Its refusal is never
recorded as a successful Full qualification. See the
[Agents owner contract](ext-host-1-agents-composition.md).

After independent review accepts every required Works row and rollback, synchronize
the [4.16 story](../../works/_bmad-output/implementation-artifacts/spec-4-16-prove-platform-works-parity-and-rollback.md)
and sprint status. Only then resume
[4.9](../../works/_bmad-output/implementation-artifacts/spec-4-9-migrate-works-hosting-to-the-platform-boundary.md),
which reruns capture-through-Commit, restart, redelivery and security checks at
cutover before removing Works-owned hosting projects.

## Work-Tree Registry routing and Story 6.1 qualification

Platform's Works preview (`WorksPreviewModel`) composes tenant-partitioned `work-tree/registry` routing alongside `work`:

- **Domain-service registration:** `EventStore__DomainServices__Registrations__wildcard_work-tree_v1` (exact hyphenated key matching EventStore's `DomainServiceResolver.CreateSanitizedWildcardKey("work-tree", "v1")`) routes `work-tree` v1 commands to `works`/`process`.
- **Pub/sub & ACLs:** `EventStore__Publisher__TopicOverrides__work-tree` publishes to `work-tree.events` (`commanddeadletter.work-tree.events` for command dead letters). `DaprComponents/works/subscription.work-tree.events.yaml` binds `work-tree.events` -> `/work-tree/events` (`deadLetterTopic: deadletter.work-tree.events`, `scopes: [works]`). `DaprComponents/pubsub.yaml` keeps all publish, subscribe, allowed, and protected topics explicit without wildcards, and `DaprComponents/accesscontrol.works.yaml` grants `eventstore-operations` replay on `POST /work-tree/events` alongside `POST /work/events`.
- **Trusted-effect authority:** `WorksTrustedEffectPolicy` projects twelve closed `EventStore__TrustedEffects__Authority__Rules__*` rules for `works`: the five recovery purposes (`works.date-resume`, `works.expiry`, `works.cascade-cancel`, `works.cascade-expire`, `works.child-completion-resume`), `works.registry-child-create` (`work`/`CreateWorkItem`), the four AD-21 Registry/bookkeeping legs (`works.registry-reserve`, `works.registry-authorize`, `works.registry-attach`, `works.registry-bookkeeping`), `works.registry-admit` (`work`/`AdmitChild`) at index 10 and `works.registry-conflict` (`work`/`RecordChildConflict`) at index 11. `PlatformLocalRealm` binds `works-bound-gateway` to `["work", "work-tree"]`.
- **Per-tenant depth & quota policy:** `WorksWorkTreePolicy` binds `Platform:Works:WorkTree` (`DefaultMaxDepth = 32`, required positive per-tenant `TopologyQuota`, rejecting `__` and `:` in `TenantId` for lossless env round-trip), projects `Works__WorkTree__*` onto Works hosts, and fails closed before `EdgeReserved`. `WorksProductionProfile` and `config/works-production-profile.schema.json` require `workTreeMaxDepth` (`1..2147483647`) and `workTreeTenantQuotaPolicy`.
- **Official hosted qualification vs local development feed:** `.github/workflows/works-registry-qualification.yml` invokes `eng/verify_works_registry.py` on GitHub-hosted Linux X64 runners, enforcing the exact stable EventStore release tag and commit selected by the lock and gitlink, `nuget.org` provenance on every restored `Hexalith.EventStore.*` package, pinned `references/Hexalith.Builds`, and qualified Dapr runtime hashes. Local `--development-feed` runs against unpublished candidate feeds (`7.2.0-works61.*`) are explicitly marked `officialRelease: false` and `development-feed-non-qualifying` and never satisfy hosted candidate acceptance.

### Registry parent admission and child creation

The grant at rule 10 permits only the attested `works` workload to submit
`AdmitChild` to `work` for `works.registry-admit`. Works must authenticate the
exact committed `ChildRequested` on the same tenant's `work-tree/registry`
stream and delegate ordinal zero to the requested parent, binding its message,
sequence, request and target. The grant alone cannot establish that relationship.

Rule 11 permits only workload `works`, kind `works.registry.v1`, primary
ordinal zero, and the same tenant's original parent in `work`. A historical
refusal without its original digest grants no conflict effect.

`Platform:Works:RegistryAdmission=true` selects the Platform EventStore actor
host for a single Development writer. It requires the private profile, a clean
direct Works checkout at the committed gitlink, compiled live command declarations
and the owner evidence adapter. The ordinary preview keeps its existing gateway
selection. The Registry path rejects fixture runtime injection, a second writer
and production startup. Its private generated MSBuild import references the owner
server and Platform Works runtime. The host checks the compiled owner revision
against composition and uses the SDK's declared intents, JWT delegation,
actor-backed source floor and joint retention. Audit appends metadata to the
run-private workspace and flushes before mutation. The workspace is disposable.
The EventStore actor checks receipts first. On a miss, the Works adapter reads
the exact authorization and current Creating state. EventStore compares tenant,
parent, child, reservation ID, fence and reserved payload digest. Missing,
duplicate or unreadable evidence must leave no terminal receipt or child append.

### Joint owner handoff

Check the selected Platform tree with `git ls-tree HEAD:references`.
Platform must pin the reviewed Works revision containing the conflict command,
event and adapter. Verify the CiCd rendering, identical Builds and EventStore
gitlinks across owners and the published package producer independently.
The December 27 Platform pin `4a0fc563` predates the conflict command. Keep
Registry UI, standalone access, production admission and cutover closed.
The Works host enrolls both SDK subscriptions. The Registry producer checks
the committed occurrence before requesting each delegation. An unavailable
occurrence still fails closed.

Keep competing writers disabled. Live qualification requires the ordinary
Development caller described above, both callback routes in each of two
independently observed Works processes, matching
actor and writer catalogs, and persisted outcomes on that deployment. The
Works coordinator must select the Platform revision that pins this owner.

### Repeating the supporting checks

Use a clean Platform snapshot with direct references and a fresh evidence
directory. Docker and the qualified local Dapr runtime are needed for the
optional `--live-diagnostic` phase.

```bash
run-with-temp bash eng/check-works-registry-owner.sh \
  references/Hexalith.Works ../platform-works-61-evidence/owner-check --live-diagnostic
```

The check clones the committed owner into temporary storage and retains the
tuple audit, publication identity, SDK preparation and owner diagnostic xUnit
results. Hosted builds isolate the SDK pinned by `global.json` for both the
checkout and temporary builds. The diagnostics consume the Release assemblies
from SDK preparation and compare the loaded Works and actor-side Works.Server
hashes with that output. Platform's CI reference checks apply to both builds.
`actor-startup.json` identifies the actual Platform actor binary,
compiled Works owner and SDK-generated 21-intent catalog. The executable
records its loaded assemblies after verifying exactly one owner evidence
adapter and one delegation verifier. Withholding the sidecar credential stops
this probe before it serves traffic. Omit each parent command, change each
grant and corrupt the catalog root in separate refusal checks.
`owner-diagnostic.json` records synthetic admission, signed conflict replay,
authority refusals and unavailable evidence. Separate Redis stores distinguish
a stale first delivery after attachment from a successful receipt replay
after restart. Compare both receipt and child hashes, dispatch counts and
stream heads. This exercise uses the owner adapters, seeded history and
synthetic delegation. Remote deployment still needs both real writer starts.

The hosted workflow's `transport` scope runs just the five GH88 diagnostics.
The default `deployment` scope additionally checks the published SDK and the
owner handoff, records missing dependencies and exits unsuccessfully while the
joint proof is unavailable. Neither a green transport job nor these local
diagnostics supply [candidate evidence](contracts/candidate-and-attachment-policy-v1.md).
A new same-source hosted run must demonstrate A1–C3 with the live producer,
including a different valid parent as a negative control.
