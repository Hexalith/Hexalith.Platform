# Offline Keycloak common cut · Story 4.31

The [sanitized capture](evidence/ledger.json), [review report](evidence/report.json) and [preflight entries for rows 2, 4 and 5](evidence/preflight.json) cover one disposable synthetic realm. The Administrator retains owner review. No execution authorization, appointment, freeze, lag bound or staging claim follows from these checks.

The observed common frontier stayed at **generation 1** while generation 2 had a committed group removal and an outstanding admin event. A 10 ms fixture deadline first expired while waiting for the blocked request, before the membership reader recorded its witness. The generation 3 browser login was already visible in both the user event store and the independent persistent-session read. After the delayed event committed, both streams closed together at **generation 3**. The first interval remains a gap. The fixture never contacts a sink or publishes a checkpoint.

## Replay and reproduce

Use the ledger digest from an independently trusted review copy. The digest covers all records including the fixture identity, ordering, observations and reported decisions. Replacing it along with a modified file defeats this integrity boundary. Replay requires only CPython 3.11+.

```bash
cd infrastructure/identity-event-source
run-with-temp python3 -B handoff.py
run-with-temp python3 -B replay.py evidence/ledger.json \
  --expected-digest sha256:becf060be4bd5a4c0ff5c5c09b545c1234504a7475ad111f377de8d3d83a138e
```

The handoff verifier checks the report against replay, recomputes all three evidence entries and applies them to an in-memory copy of the draft. It requires the Story 4.30 verifier to report the missing owner review for each row and all twelve gaps overall. The in-memory source identity pins the [fixture agent](evidence/provider.jar) by its loaded SHA-256 digest. The fixture scope identifies this capture only.

Component prerequisites are Linux, a local disposable-capable Docker engine at `/var/run/docker.sock`, both images already present by digest, `uv`, and `javac` (the reference compiler is in the report). The fixture uses no external identity or database target and refuses connection overrides. Its only CLI input is a new output file. It compiles Java 21 bytecode against the pinned server libraries, stores sorted classes with fixed ZIP metadata and loads the agent and Quarkus gate in the disposable server. Each run gets a private bridge, random loopback ports, fresh database, realm, user, group and clients. The harness disables proxies and redirects. For the private HTTP loopback flow it returns secure cookies only to the fixture. The authorization-code redirect is never followed or redeemed.

From the directory above, run a fresh rebuild, compare against the retained evidence and test missing, altered and cross-fixture records.

```bash
run-with-temp bash -eu -c '
  py=(uv run --no-project --with "psycopg[binary]==3.2.12" --with requests python -B)
  export SECOND_LEDGER="$TMPDIR/second.json"
  "${py[@]}" fixture.py --output "$SECOND_LEDGER"
  cmp "$TMPDIR/provider.jar" evidence/provider.jar
  "${py[@]}" -m unittest -v test_source
'
```

The test compares the JPA reader class, both JAR digests, transformed classes, decisions and frontiers. Random identities, registration times, transaction numbers, row digests and seals differ across runs. The reference report records the second disposable capture digest for traceability. The first ledger is sufficient for offline replay. Run `run-with-temp uv run --no-project --with 'psycopg[binary]==3.2.12' --with requests python -B -m unittest -v test_source` without `SECOND_LEDGER` to exercise local perturbations only.

## Row 2 · source identity and scope

The report binds the exact source files, rendered configuration with credential placeholders, declaration comparator, loaded provider JARs, original and transformed hook classes, image pins, single replica and observed settings. Keycloak **26.6.4** uses `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4` for this fixture only. The historical **26.7.4** pin `sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` stays in the [unchanged staging comparator](../identity-event-exporter/evidence/staging-intended.json). The PostgreSQL receipt records version number 150015, fsync and synchronous commit in that order. Both storage switches and admin details are enabled, listeners are empty, and expiry is disabled for this short run. The explicit user filter retains LOGIN, LOGIN_ERROR and LOGOUT. It excludes the writer's client-credentials traffic. The empty baseline is checked after writer setup.

The realm management service account has manage-users. The [server gate](provider/Gate.java) additionally requires the exact synthetic user/group path, HTTP verb and an unused request ticket before realm administration. A user listing yielded 403. The browser has no management grant. PostgreSQL's separate witness role has SELECT access to the disposable source relations and defaults to read-only. This role can see rows outside the selected subject within this disposable database. It cannot serve as a scoped monitor on a shared database. The harness labels each disposable resource before creation, waits for callers, removes both containers including anonymous volumes and the network, and checks for surviving resources by owner label. Raw responses, provider output, tickets and credentials remain in disposable memory, components and private scratch.

## Row 4 · independent outcomes

[Entry instrumentation](provider/Fence.java) intercepts UserResource.removeMembership and joinGroup, AuthorizationEndpoint.buildGet and LoginActionsService.authenticateForm, LogoutEndpoint.logout and logoutConfirmAction. Each one-time ticket connects one request to its predeclared operation. The same browser follows the returned form and cookie state. The [fence](schema.sql) serializes server enrollment and rotation on one realm row. A continuation must find the original operation and retains its generation and start. Each method waits after durable registration. Separate read-only transactions see the registration and still-unchanged state before release.

The witness reads the exact membership or online session from PostgreSQL, separately from retained events. Transactional insert/delete audit rows expose hidden reversals. The writer refuses a re-add until it has independently witnessed absence. Compare the removal and witnessed reversal with the absent-member DELETE in the admin-only cut. The latter returns 204 with no change. The second fixture independently witnesses membership before and after the closed empty baseline. This control and the first fixture’s reversal end with membership present. Only the reversal contains the two audited transitions. The forced rollback records its transaction number via a nontransactional sequence and requires PostgreSQL to report it aborted.

[The declared outcome map](replay.py) covers the four paths below. The projection binds instance and realm through the source scope, stream, native alias, millisecond timestamp, kind, result, actor/client/resource matches, session alias, operation and transaction. The fixture adds a PostgreSQL column to each disposable event table to record the insert transaction independently of the JPA join. Replay matches that transaction to the join and the request interval. Membership events must have a stored representation. A database hash covers the full retained row without disclosing detail bodies. No secondary records were observed inside the explicit filter. Extra records cannot silently satisfy this mapping.

| Producer | Exercised outcome and retained multiplicity |
| --- | --- |
| removal | Committed ordinary membership deletion emits one GROUP_MEMBERSHIP_DELETE. Already absent and injected transaction rollback emit zero. |
| witnessed-re-add | Reinstatement after the independent absence witness emits one GROUP_MEMBERSHIP_CREATE. |
| login | Fresh browser form login creates one session and one LOGIN. Rejected credentials create no session and one LOGIN_ERROR. |
| logout | RP-initiated browser confirmation removes the same session and emits one LOGOUT. |

## Row 5 · review index

The [JPA reader](provider/Pages.java) runs in its own JVM using the server image’s Hibernate libraries and the read-only witness role. It imports the PostgreSQL repeatable-read snapshot exported by the [projection reader](reader.py). Every JPA keyset page must match the independent SQL projection page, including empty terminal reads. Each page selects at most two rows strictly after the prior timestamp and native ID under C collation. Persistent aliases preserve native sort order within the fixture. Each range contains the final empty fetch and an independent count. Seals bind the scope, epoch, baseline, generation, both cumulative extents, operations, entry observations, authoritative outcomes and retained rows. Reopening a range recomputes earlier seals from fresh reads. A non-closed decision carries only the historical frontier.

| Verifier claim | Evidence and limits |
| --- | --- |
| request-continuation | Compare GET and POST registrations, original age, session and audit records in held, paged and deferred. The client supplies continuation tickets in this controlled browser flow. |
| tied-pages | The fixture injects equal timestamps before insert. Both streams cross page boundaries at a tie. A repeated key blocks closure in the component tests. |
| pending-and-late-writers | For the first removal only, AdminEventBuilder dispatch is routed through an after-completion transaction. A dedicated worker opens the Keycloak transaction and the caller waits for completion. A deferred constraint trigger waits on an advisory lock at commit. Match the blocked PostgreSQL transaction to the retained event in released. |
| async-and-error-transactions | The provider carries the original ticket into a separate Keycloak transaction. The JPA hook inserts the native-ID join in the same transaction as the retained write. The form handler records its own JPA transaction in the request row. Replay requires the LOGIN_ERROR commit to use a distinct transaction inside the request interval. The injected membership rollback requires an aborted PostgreSQL transaction. Arbitrary background dispatch, process death, retry and other error paths remain unproved. |
| concurrent-commits | In paged, a later re-add and logout each commit between tied records, after admin page two and user page one. Separate readers see one additional row. The original snapshot defers both until deferred. |
| quiet-and-empty-cuts | Baseline is empty. The user range is unchanged in admin-only. Both ranges are unchanged in quiet. Each still requires complete enumerations and effect reconciliation. |
| reset-and-retention-loss | After quiet, the harness deletes a mandatory event while preserving its committed join. It restores the record before inserting an unregistered row, then removes that row. It changes a sealed timestamp, deletes that same sealed row and restores the original before resetting the epoch. Compare missing, bypass, changed, retention and reset. The tests also perturb missing effects and ambiguous joins, including swapped same-kind deletions. |

The harness admits new work through a single driver. During paging it starts the next generation’s requests after the snapshot opens. An out-of-horizon registration visible at snapshot creation would hold the reader. The custom hooks and controlled clock ties are fixture instrumentation. No claim covers other producer methods, brokered or federated login, error variants outside the map, asynchronous background producers, shared-server load, rolling replicas, failover or durable recovery of a lost callback. A missing completion remains unresolved. The [preflight](../identity-event-exporter/preflight/README.md) retains all ten pins and twelve gaps, pending appointment and placement, null freeze digest and maximum, false readiness and empty authorization. Story 4.14 and all downstream holds remain unchanged.
