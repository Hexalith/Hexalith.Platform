# Offline Keycloak common cut, Story 4.32

**Offline evidence for Administrator review, 2026-12-19.** The [first ledger](evidence/ledger.json) and [comparison](evidence/comparison.json) each reproduce 40 decisions in six fresh realms. The [report](evidence/report.json) records the source inventory, loaded hooks, consumed-permit reuse proofs, decisions and limits for all seven cases. The [preflight index](evidence/preflight.json) preserves the four pending owner proofs. Story 4.30 owns sign-off.

Both streams stayed at generation **1** after the committed removal, even though the generation 3 login was visible. Killing the owned producer aborted the blocked event transaction. The original enrollment, event alias, payload digest, worker transaction and age survived separate producer and reader restarts. A single retry closed both streams at **4** without repeating the removal. With delivery withheld, both stayed at **1** through disposal.

The [historical fixture](../README.md) and its retained evidence remain separate. Both original ledgers reproduced all 13 decisions with the digests from the independently maintained Story 4.31 plan. All 51 historical tests and all five [offline boundary checks](../../identity-event-exporter/preflight/README.md#usage-and-verification) passed, including 61 exporter and preflight tests, byte parity, 30 synthetic verdicts and zero live checks.

The [PostgreSQL check](check_schema.py) used minimal tables and placeholder browser proof in a fresh container with networking disabled. PostgreSQL 15.15 resumed the original operation after rotation and rejected missing, mismatched or reused proof, including changes to the issuing transaction, issuer generation and stored continuation generation alone (keeping the continuation unspent). It also confirmed an unknown realm raises an operational error rather than a continuation refusal, observed login rollback and matched the retry event ID to the saved payload.

The disposable database sets `client_connection_check_interval=200ms`. With the default of zero, a disconnected writer remained blocked and committed when the advisory lock was released. The regression check stops a loopback TCP `psql` client while its deferred commit waits on that lock. It requires the same transaction to abort before unlock, verifies the event and join are absent, then retries once. The capture inventory records the interval after the version, fsync and synchronous commit settings.

Run the tests from `infrastructure/identity-event-source`. By default they read the three regression digests from the [Story 4.32 plan](../../../_bmad-output/initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/story-prove-the-four-remaining-keycloak-common-cut-cases-offline-plan.md). For independent review, supply all three environment variables below from a trusted copy outside the evidence under review. The SQL check requires the local pinned PostgreSQL image and does not require Java. The v3 unit tests also run an offline Java behavioral check against `v3/evidence/gate.jar`.

```bash
run-with-temp python3 -B -m unittest discover -s v3 -v
run-with-temp python3 -B -m v3.check_schema
```

## Observed cases

Each ledger contains six independent disposable realms with one synthetic subject and ordinary group in each. Option A pins Keycloak 26.6.4 at `sha256:0aae0de7fca85525f727d3354df17896092de8bb26ae4c12d89c77e5df8cbce4` and the [historical comparator](../../identity-event-exporter/evidence/staging-intended.json) pins PostgreSQL 15.15 at `sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a`. The historical Keycloak 26.7.4 pin beginning `82a77884` is unchanged. Staging equivalence and Administrator review stay open in Story 4.30.

* The [entry hooks](provider/Fence.java) call [Gate](provider/Gate.java) before the selected methods. PostgreSQL assigns each operation under the same singleton row lock used for rotation. A separate observer sees committed enrollment and unchanged membership or session before release. Admin permits constrain route and verb. A browser supplies only native form and cookie state. The server binds the active code, realm, client, authentication session and tab to a unique registration and consumes it once. The server returned 403 for missing, substituted, repeated and spent codes. The refusal record holds the reader even if a valid login succeeded.
* The recovery and permanent-loss runs pause the removal event worker at a deferred PostgreSQL constraint. The private retry payload commits with membership loss. The harness independently witnesses absence, rotates between login requests, observes the later login, verifies container ownership and interrupts only that producer. It checks the original worker xid aborted before unlocking. It then starts the producer, reopens the Hibernate JVM separately, and uses a new decision process on every read. The recovery worker commits the saved event and delivery marker together. The retry payload preserves the source resource path and omits the derived read-only resource ID. The permanent case withholds dispatch through disposal. It establishes a persistent gap over the observed interval.
* In recovery, six injected timestamp ties cross both page boundaries. New writes during the exported snapshot appear only in the next cut. Empty and quiet ranges still require both terminal pages. The final unsealed mandatory deletion is deliberately removed to require coverage failure.
* The other three runs independently change a sealed timestamp, delete a sealed record or reset the epoch. The private reader file stores aliases, scope, seals, pending enrollments and invalidations separately from the rows. Restoration with identical membership and a new reader JVM left the baseline invalid. Re-entry requires a new baseline identity, renewed inventory, complete outcomes and both ranges. Prior seals remain historical.

## Predeclared outcome checks

The [verifier](replay.py) checks HTTP and the independent state, audit and transaction evidence before accepting each retained projection. Both recovery runs matched the following mapping through generation 9. Removing the mandatory event in generation 10 produced `coverage-failure` and held both streams at 9.

| Path | Response and independent outcome | Committed records |
| --- | --- | --- |
| Removal | 204, audited delete | One GROUP_MEMBERSHIP_DELETE |
| Interrupted removal | Transport interrupted, audited delete, aborted worker | Zero while pending, one GROUP_MEMBERSHIP_DELETE after successful retry |
| Secondary removal | 204, one audited delete and a separate injected commit | Two GROUP_MEMBERSHIP_DELETE with different IDs and transactions |
| Absent removal | 204, unchanged | Zero |
| Denied removal | Injected 403 and aborted request | Zero |
| Rolled-back removal | Injected commit failure, 500, aborted request | Zero |
| Witnessed re-add | 204, prior absence witness and audited insert | One GROUP_MEMBERSHIP_CREATE |
| Fresh login | 302, new online session | One LOGIN |
| Rejected credentials | 200, no new session | One LOGIN_ERROR in a separate transaction |
| Login rollback | Injected commit failure, 500, no new session | Zero |
| RP logout | 200, matching session removed | One LOGOUT |
| Invalid RP logout | 400, missing client and ID hint, no session effect | One LOGOUT_ERROR with invalid_request in a separate transaction |

Per-request and per-phase PostgreSQL sequence slots survive rollback. Writing the xid inside the observed transaction avoids consuming an intervening xid. Login and logout require a request event at tx and an independently audited session effect at tx+1, specific to this single primary before xid wraparound. The read-only witness allocates xids. The controlled worker, injected duplicate, error variants, explicit filter including LOGOUT_ERROR, fixed single-driver schedule, Hibernate native SQL keys, cap of 256 records per stream and loopback HTTP start-dev server limit the scope. There is no general atomicity, production recovery, entity mapping, broker, failover or staging claim.

## Reproduction

Run from `infrastructure/identity-event-source` on Linux with `javac 21.0.13.1` and matching OpenJDK on PATH, CPython 3.11+, cached uv dependencies, Git history for the declaration, and both images already present on the local Docker socket. Use a clean environment without target or runtime overrides. Run each job through `run-with-temp`. Private browser values, native IDs, logs and credentials stay in disposable components, memory or private scratch. Ownership cleanup runs after child tasks finish and checks for surviving containers and networks.

This host has the pinned JDK in `/usr/lib/jvm/java-21-openjdk-amd64/bin`. The harness refuses a compiler mismatch before contacting Docker. To compare two independent source builds with the retained artifacts, use the following commands. All binaries are compiled from the cached server libraries.

```bash
export PATH="/usr/lib/jvm/java-21-openjdk-amd64/bin:$PATH"
for attempt in 1 2; do
  run-with-temp bash -eu -c '
    python3 -B -m v3.fixture --build-only --output "$TMPDIR/classes"
    for f in provider.jar gate.jar Pages.class; do
      cmp "$TMPDIR/classes/$f" "v3/evidence/$f"
    done
  ' || exit 1
done
```

For a new evidence pair, work in a disposable copy with Git history and the verified artifacts. Move the previous `ledger.json`, `comparison.json`, `report.json` and `preflight.json` aside in that copy before running these commands. The capture refuses an existing output path. Each ledger builds its providers afresh for every realm. Native aliases, epochs, transaction IDs, clocks, row digests and seals can differ. The report checks for distinct realms and epochs, identical builds and hooks, and matching statuses and frontiers.

```bash
for name in ledger comparison; do
  run-with-temp uv run --offline --no-project --with "psycopg[binary]==3.2.12" \
    --with requests==2.34.2 python -B -m v3.fixture --output "v3/evidence/$name.json" || exit 1
done
run-with-temp python3 -B -m v3.handoff --generate
sha256sum v3/evidence/{provider.jar,gate.jar,Pages.class,ledger.json,comparison.json,report.json}
```

Record digests independently for review. Supply complete trusted `sha256:` values in the three exported environment variables below. Handoff checks source, binary and recipe bytes and reproduces both runs. It binds loaded hooks, declaration, settings and image comparison to row 2. Rows 4 and 5 share exactly four producer paths. The index exercises only an in-memory copy of the preflight draft. Note that `v3/evidence/status.json` is a dated manual progress summary outside the verified `report.json` and `preflight.json` outputs.

```bash
run-with-temp python3 -B -m v3.replay v3/evidence/ledger.json --expected-digest "${V3_LEDGER_SHA256:?}"
run-with-temp python3 -B -m v3.replay v3/evidence/comparison.json --expected-digest "${V3_COMPARISON_SHA256:?}"
run-with-temp python3 -B -m v3.handoff --expected-digest "${V3_REPORT_SHA256:?}"
run-with-temp python3 -B -m unittest discover -s v3 -v
```

The ten historical pins and twelve unresolved bindings remain. Appointment and placement are pending, authorization row 13 is empty, readiness is false and the frozen digest and maximum are null. Story 4.14 stays in progress with 17 access checks outstanding. Provisioning, live qualification, credential issuance, Stage 1 and Scaleway fr-par stay on HOLD. Replacement approval and all downstream gates remain closed. No deployment, measurement, appointment, freeze, ratification or authorization follows.
