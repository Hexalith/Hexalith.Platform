# Offline Keycloak common cut · Story 4.31

The [sanitized capture](evidence/ledger.json), [review report](evidence/report.json) and [preflight entries for rows 2, 4 and 5](evidence/preflight.json) cover one disposable synthetic realm. The Administrator retains owner review. No execution authorization, appointment, freeze, lag bound or staging claim follows from these checks.

The observed common frontier stayed at **generation 1** while generation 2 had a committed group removal and an outstanding admin event. A 10 ms fixture deadline first expired while waiting for the blocked request, before the membership reader recorded its witness. The generation 3 browser login was already visible in both the user event store and the independent persistent-session read. After the delayed event committed, both streams closed together at **generation 3**. The first interval remains a gap. The fixture never contacts a sink or publishes a checkpoint.

## Replay and reproduce

Obtain the report and ledger digests from an independent review copy of the Story 4.31 plan. Set `REPORT_SHA256` and `LEDGER_SHA256` to those complete values including the `sha256:` prefix. A replacement digest supplied alongside substituted evidence cannot authenticate it. Replay and handoff need CPython 3.11+ and `run-with-temp`. For captures that reused a build, handoff also needs the local Git object for the original build report. It checks the report digest and the source and artifact hashes before accepting the build. Both ledger digests come from the same byte buffers used for replay.

```bash
cd infrastructure/identity-event-source
run-with-temp python3 -B handoff.py --expected-digest "${REPORT_SHA256:?}"
run-with-temp python3 -B replay.py evidence/ledger.json --expected-digest "${LEDGER_SHA256:?}"
```

Handoff reconstructs the report and entries, checks the source inventory against disk and replays both sanitized ledgers. In memory only, it adds six pins to the draft’s ten for the two ledgers, report, agent, gate and reader. All twelve bindings remain unresolved. Row 5 explicitly lacks owner proof for request continuation, pending and late writers, asynchronous and error transactions, and reset and retention loss. The case index includes every probe even where coverage is withheld.

**Administrator reconciliation required in Story 4.30.** The historical candidate’s 26.7.4 image (82a77884) differs from row 2’s fixture-only 26.6.4 (0aae0de7). The ten historical pins stay unchanged. Capture verifies the exact historical declaration at the exporter baseline and checks the current declaration’s event switches against it.

For fresh captures use Linux, Git with the exporter baseline, local Docker at `/var/run/docker.sock`, both images already present by digest, `uv` with cached dependencies, `run-with-temp` and `java` on PATH. A build from source requires exactly `javac 21.0.13.1`. The build uses the pinned server libraries and sorted classes with fixed ZIP metadata. Run these commands from this directory.

```bash
run-with-temp bash -eu -c '
  python3 -B fixture.py --build-only --output "$TMPDIR/classes"
  for f in provider.jar gate.jar Pages.class; do cmp "$TMPDIR/classes/$f" "evidence/$f"; done
'
```

Both retained runs compiled from source and ran the reader on OpenJDK 21.0.13.1. The report records `compiledDuringCapture: true`. For the review build, the Ubuntu 26.04 amd64 headless JDK and JRE packages (`21.0.13.1+2-1~26.04.1`) were verified against the package index and extracted under `$TMPDIR` with `dpkg-deb -x`. Within that tree, redirect absolute links into `/etc/java-21-openjdk/` to the extracted configuration. Prepend the extracted JDK's `bin` to PATH for the job only. Check both `javac -version` and `java --version` before capture. The fixture refuses environment overrides such as `JAVA_HOME`.

Use the following command to compare a fresh source build with the retained run.

```bash
run-with-temp bash -eu -c '
  export SECOND_LEDGER="$TMPDIR/second.json"
  uv run --offline --no-project --with "psycopg[binary]==3.2.12" --with requests==2.34.2 python -B fixture.py --output "$SECOND_LEDGER"
  python3 -B -m unittest -v test_source
'
```

For offline perturbations against both retained runs use `SECOND_LEDGER=evidence/comparison.json run-with-temp python3 -B -m unittest -v test_source`. Without a comparison path the optional fresh-run test skips. Different identities, transaction IDs, clocks, row digests and seals are expected. Both builds, hooks, decision statuses and frontiers must agree.

To regenerate the evidence from source, first confirm the three byte comparisons above. Run the `uv` capture command twice in independent `run-with-temp` workspaces, using the same build mode and reader runtime. Save the two sanitized outputs as `evidence/ledger.json` and `evidence/comparison.json` before scratch cleanup. Run `run-with-temp python3 -B handoff.py --generate` to replace the report and preflight index. Then run the comparison suite against the regenerated report and record the new digests separately for review. Generation grants no authority.

The optional `--reuse-build` mode checks the original report at `f93c0d159bb63543dc2cd1ab5b9ea0f72e9c4a95` against its pinned SHA-256, then checks the image, compiler identity, Java sources and all three binaries. It records `compiledDuringCapture: false`. Compare reused builds only with other reused builds.

## Row 2 · source identity and scope

The report binds the exact source files, digest of the configuration rendered with credential placeholders, declaration comparator, loaded provider JARs, original and transformed hook classes, image pins, single replica and observed settings. Keycloak **26.6.4** uses `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4` for this fixture only. The historical **26.7.4** pin `sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` stays in the [unchanged staging comparator](../identity-event-exporter/evidence/staging-intended.json). The PostgreSQL receipt records version number 150015, fsync and synchronous commit in that order. Both storage switches and admin details are enabled, listeners are empty, and expiry is disabled for this short run. The explicit user filter retains LOGIN, LOGIN_ERROR and LOGOUT. It excludes the writer's client-credentials traffic. The empty baseline is checked after writer setup.

A private internal bridge connects the two components. Docker suppresses port publication on that network, so a separate unprivileged [relay](relay.pl) in the pinned PostgreSQL image forwards the two random loopback ports to the fixed internal services. Only the relay joins a second bridge. Docker pulls, proxies and redirects are disabled. The disposable server uses start-dev, HTTP and one ordinary group. Admission groups and PKCE S256 are outside this probe. The client models secure cookies only for the loopback domain. The authorization code is never redeemed.

The realm management service account has manage-users with full scope disabled and an explicit client role mapping. The [server gate](provider/Gate.java) additionally requires the exact synthetic user/group path, HTTP verb and an unused request ticket before realm administration. A user listing and separate route, verb and spent-ticket probes yielded 403. Retention requires a server-bound active request or the explicitly propagated worker context. A completed ticket cannot join again. The browser has no management grant. PostgreSQL's separate witness role has SELECT access to the disposable source relations and defaults to read-only. This role can see rows outside the selected subject within this disposable database. It cannot serve as a scoped monitor on a shared database. The harness labels each disposable resource before creation, waits for callers, removes all three containers including anonymous volumes and both networks, and checks for surviving resources by owner label. Raw responses, provider output, tickets and credentials remain in disposable memory, components and private scratch.

## Row 4 · independent outcomes

[Entry instrumentation](provider/Fence.java) intercepts UserResource.removeMembership and joinGroup, AuthorizationEndpoint.buildGet and LoginActionsService.authenticateForm, LogoutEndpoint.logout and logoutConfirmAction. Each one-time ticket connects one request to its predeclared operation. The same browser follows the returned form and cookie state. The [fence](schema.sql) serializes server enrollment and rotation on one realm row. A continuation must find the original operation and retains its generation and start. Each method waits after durable registration. At each pause a separate read-only repeatable-read transaction sees both the registration and the still-unchanged state before release.

The witness reads the exact membership or online session from PostgreSQL, separately from retained events. The same repeatable-read snapshot includes the transactional insert, update and delete audit. Truncation is refused. Logout GET can update the existing session. Only refresh and version columns may change. In this disposable single primary before 32-bit transaction ID wraparound, LOGIN and LOGOUT persist at request transaction tx and the online offline_user_session insert or delete follows at tx+1. Replay checks the session transaction independently even if both the event and its join disappear. Only a witnessed transition can support a coverage failure. It establishes no general atomicity guarantee. Read-only txid_current() calls also allocate IDs. The writer refuses a re-add until it has independently witnessed absence. Compare the removal and witnessed reversal with the absent-member DELETE in the admin-only cut. The latter returns 204 with no change. The second fixture independently witnesses membership before and after the closed empty baseline. This control and the first fixture’s reversal end with membership present. Only the reversal contains the two audited transitions. The forced rollback records its transaction number via a nontransactional sequence and requires PostgreSQL to report it aborted.

[The declared outcome map](replay.py) covers the four paths below. The projection binds instance and realm through the source scope, stream, native alias, millisecond timestamp, kind, result, actor/client/resource matches, session alias, operation and transaction. The fixture adds a PostgreSQL column to each disposable event table to record the insert transaction independently of the JPA join. Replay matches that transaction to the join and the request interval. Membership events must have a stored representation. A database hash covers the full retained row without disclosing detail bodies. No secondary records were observed inside the explicit filter. Extra records cannot silently satisfy this mapping.

| Producer | Exercised outcome and retained multiplicity |
| --- | --- |
| removal | Committed ordinary membership deletion emits one GROUP_MEMBERSHIP_DELETE. Already absent and injected transaction rollback emit zero. |
| witnessed-re-add | Reinstatement after the independent absence witness emits one GROUP_MEMBERSHIP_CREATE. |
| login | Fresh browser form login creates one session and one LOGIN. Rejected credentials create no session and one LOGIN_ERROR. |
| logout | RP-initiated browser confirmation removes the same session and emits one LOGOUT. |

## Row 5 · review index

The [Hibernate EntityManager native-SQL reader](provider/Pages.java) runs in its own JVM using the server image’s Hibernate libraries and the read-only witness role. It imports the PostgreSQL repeatable-read snapshot exported by the [projection reader](reader.py). Only timestamp and ID pairs are read through Hibernate. Keycloak entity mappings remain unverified. Every native-SQL keyset page must match the independent SQL projection page, including empty terminal reads. Each page selects at most two rows strictly after the prior timestamp and native ID under C collation. Persistent aliases preserve native sort order within the fixture. Each range contains the final empty fetch and an independent count. Seals bind the scope, epoch, baseline, generation, both cumulative extents, operations, entry observations, authoritative outcomes and retained rows. Reopening a range recomputes earlier seals from fresh reads. A non-closed decision carries only the historical frontier.

| Verifier claim | Evidence and limits |
| --- | --- |
| request-continuation | Compare GET and POST registrations, original age, session and audit records in held, paged and deferred. The client supplies continuation tickets in this controlled browser flow. |
| tied-pages | The fixture sets equal timestamps on six unsealed rows after their operations start. Both streams cross page boundaries at a tie. Replay tests duplicate keys. A live partially unresolved tie group remains unproved. |
| pending-and-late-writers | For the first removal only, AdminEventBuilder dispatch is routed through an after-completion transaction. A dedicated worker opens the Keycloak transaction and the caller waits for completion. A deferred constraint trigger waits on an advisory lock at commit. The reader JVM restarts after release. Pending age uses the original enrollment and database clock. This is a synthetic pause with no crash or interruption. Match the blocked PostgreSQL transaction to the retained event in released. |
| async-and-error-transactions | The provider carries the original ticket into a separate Keycloak transaction. The JPA hook inserts the native-ID join in the same transaction as the retained write. The form handler records its own JPA transaction in the request row. Replay requires the LOGIN_ERROR commit to use a distinct transaction inside the request interval. The injected membership rollback requires an aborted PostgreSQL transaction. Arbitrary background dispatch, process death, retry and other error paths remain unproved. |
| concurrent-commits | In paged, a later re-add and logout each commit between tied records, after admin page two and user page one. Separate readers see one additional row. The original snapshot defers both until deferred. |
| quiet-and-empty-cuts | Baseline is empty. The user range is unchanged in admin-only. Both ranges are unchanged in quiet. Each still requires complete enumerations and effect reconciliation. |
| reset-and-retention-loss | After quiet, the harness deletes a mandatory event while preserving its committed join. It restores the record before inserting an unregistered row, then removes that row. It changes a sealed timestamp, deletes that same sealed row and restores the original before resetting the epoch. Compare missing, bypass, changed, retention and reset. The tests also perturb missing effects and ambiguous joins, including swapped same-kind deletions. |

The harness admits new work through a single driver. Replay checks that each newly visible operation begins after the previous snapshot opens and enrolls in the next generation. This includes the two callbacks during paging. An out-of-horizon registration visible at snapshot creation would hold the reader. The custom hooks and controlled clock ties are fixture instrumentation. No claim covers other producer methods, brokered or federated login, error variants outside the map, asynchronous background producers, shared-server load, rolling replicas, failover or durable recovery of a lost callback. A missing completion remains unresolved. The [preflight](../identity-event-exporter/preflight/README.md) retains all ten pins and twelve gaps, pending appointment and placement, null freeze digest and maximum, false readiness and empty authorization. Story 4.14 and all downstream holds remain unchanged.

This fixed scenario uses driver-seeded hx_request rows. LogoutEndpoint.logout() without arguments, private logout(UserSessionModel, boolean), logoutConfirmGet, logoutToken, AuthenticationProcessor.attachSession, finishBrowserLogout and EventBuilder remain outside the hooks. LOGOUT_ERROR, login rollback, admin error and live secondary writes remain unproved. The writer uses a Python reversal guard, a single rollback sequence and predeclared outcomes with HTTP and lock observations. Direct SQL probes restore individual faults without a persistent breach latch. This standalone probe has no Story 4.29 adapter. It permits non-contiguous closures, caps each stream at 256 events and uses its own projection and transaction evidence. See the [report exclusions](evidence/report.json).
