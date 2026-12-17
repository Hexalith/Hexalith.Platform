# Isolated execution plan for Administrator review

**Decision requested** — Approve the revised methodology for preparation. **Run readiness is blocked.** The [value-free manifest](attempt-manifest.template.json) records unresolved execution inputs. These steps describe a future attempt after separate authorization.

## 1. Bind one attempt before requesting execution

The Platform maintainer fills the [attempt manifest](attempt-manifest.template.json) with unique run and attempt IDs, named accountable principals, reviewed commands, immutable evidence references and an evidence destination. For each execution binding, replace the unresolved fields with a named owner, an exact value-free binding and independently reviewable evidence. Return incomplete or changed manifests for review. Freeze and hash the exact reviewed manifest bytes with the detached authorization row still unset. The separate decision records the manifest digest, permitted principals, actions, resources, faults and validity window. Include its evidence reference alongside the frozen manifest in the run packet. Derive run readiness from both records. Stop while any binding, proof or detached authorization is absent, expired, changed or outside scope.

| Subject | Proposed shape | Required binding and proof |
| --- | --- | --- |
| Source | Disposable isolated Keycloak instance and store, fresh realm `hx419-<run>-<attempt>` | Pin instance, issuer, realm ID, server image digest, storage and event-provider versions, contract revision, generated configuration digest, event retention and supported read/commit semantics. Compare topology, capacity and settings to intended staging. |
| Exporter | Run-owned instance of the actual Story 4.19 exporter, reading both event classes and replaying from retained source data | Name owner, version, revision, binary/image digest, event subscription or read protocol, filters, schema, pagination or partitions, queue limits, batching, retries, deduplication, checkpoint persistence and restart behavior. Document how a missed notification is recovered. |
| Sink | Dedicated durable store, create-only event records and checkpoint generations beneath `hx419/<run>/<attempt>/` | Bind service and version, account, endpoint, physical placement, store, prefix, exact-version read semantics, retention, documented durable-commit condition and matching receipt fields. Identify checkpoint store and its durability independently if separate. |
| Independence | Observer outside the exporter with fresh reads directly from source, sink and checkpoint store | Map cluster, hosts, storage, power/site, administrative access, credentials and key dependencies. Show why loss of the primary cluster and its storage still permits independent reads and decryption. A second prefix, replica on the same cluster or different account name alone is insufficient. |

The [v1 contract](../../../docs/contracts/realm-contract-v1.md) identifies Keycloak 26.6.4 for local use. Its [declaration](../../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json) enables user, admin and admin-detail storage. [PlatformLocalRealm](../../../src/Hexalith.Platform.Composition/PlatformLocalRealm.cs) sets an empty listener list. Treat these as comparison inputs only. Require the actual export route and explain every difference from staging. A mock, an in-memory sink or unexplained configuration drift cannot support ratification.

Have the exporter owner identify the exact candidate from retained repository artifacts and the intended staging design from its versioned declaration. Compare realm and provider build, database and shared-server contention, event and retention settings, queue and batch limits, retry and checkpoint protocol, sink service and placement, and monitoring cadence. For each difference, require owner evidence that it is immaterial for the claimed regime or narrow that regime explicitly. An absent candidate or staging baseline blocks the attempt. Carry the exact mapping and remaining differences forward to final staging qualification.

Bind a transitive dependency map for the sink, checkpoint store, keys and observer, including authentication, DNS, network routes, role control and decryption. Record the service-specific persistence condition and what exact versions and receipts it covers. Specify the separately authorized isolated read/decrypt evidence required to substantiate survival under primary loss. If that evidence is absent, the method can describe healthy-path observations only. It cannot support a primary-loss claim.

### Proposed delivery protocol

The exporter owner must substantiate the delivery protocol on the pinned candidate. The proposed protocol rescans bounded retained history from a verified baseline, conditionally creates one version per stable source key and resolves uncertain writes by exact-version lookup and content comparison. Publish the immutable checkpoint only after all members through the cut have durable receipts. Bind the predecessor, cut, exact versions and writer epoch. Identify the authoritative head and how publishing it is atomic or fenced. On restart, verify the chain from the previous accepted head, reconcile uncertain event and checkpoint acknowledgements, and recover the authoritative complete generation. Refuse forks, stale or concurrent winners, conflicting replays, and regressions. Establish a replay lineage that preserves the last proven frontier.

The observer obtains its own source enumeration and verifies the manifest against actual sink contents. If staging uses another protocol, document and review its equivalent proofs before execution. A special test exporter cannot qualify a different staging implementation.

### Realm and principals

- Derive the synthetic configuration from the versioned value-free contract. Require `eventsEnabled`, `adminEventsEnabled` and `adminEventsDetailsEnabled` true. Record effective event types, exclusions, listener/store configuration, retention and synthetic tenant. Check both streams independently before timed work. Keep detail bodies private.
- Use flagged synthetic clients with explicit surface, audience and exchange permissions, full scope disabled, no admin or cross-tenant rights. Keep `hexalith-admission` empty. Use `hexalith-synthetic-admission` only for synthetic membership. Use a disposable ordinary access group for non-admission removals.
- Separate a realm-scoped management writer from application actors. Restrict its actions to the named fixtures. Give the exporter source read and scoped event/checkpoint creation rights. Give a separately controlled observer read-only access. Reserve deletion for the named cleanup owner within the run inventory. Bind principal IDs, credential references, allowed operations and expiry through teardown. No master, cross-realm, database backup/restore or incident access.
- Exclude production, staging, shared Keycloak, existing local realms, cluster administration and archive candidates. This trial neither commissions an archive design nor exercises Story 4.14 checks.
- Verify effective rights against the exact realm, fixture resources, sink prefix and operations. Require documented enforcement and negative cases for cross-realm reads and writes, exporter deletion and observer mutation. An API that requires a broader privilege than the scope permits keeps the attempt blocked pending an equivalent scoped route.

### Budgets the owner must supply

All values below are **required and unset**. Record units, finite limits, rationale and responsible owner in the manifest. These limits control the experiment. No trial timeout defines acceptable capture lag.

| Budget | Freeze before authorization |
| --- | --- |
| Representative load | Staging basis and achieved-load bands for steady and peak operations per second by class, mix, payload sizes, concurrency, background activity, burst length, record count, repetitions, minimum backlog, and queue, byte and cost ceilings. Span a batch and a source page. Identify the mandatory coverage for each claimed removal path, stream and regime. |
| Faults | Per-case attributable injection point, required variants, maximum interruption, retry count and delay, restart count, blackout and recovery allowance. One fault at a time. Treat untested combinations as outside the supported envelope. |
| Execution | UTC start and hard stop, setup, case and catch-up deadlines, periodic cut cadence, polling and reconciliation allowance, maximum clock uncertainty, total duration and teardown reserve. Pre-register rules for timeouts, unexercised cases and replacement attempts. Stop starting cases before the cleanup reserve. |
| Retention and disposal | Inventory permitted synthetic fields and all copies, including provider-side versions, logs, traces and backups. Preserve source, replay and sink history through final reconciliation. Bind allowed disposal and independently verifiable deletion or expiry for each copy. Give sanitized evidence its own custodian and retention. Refuse incompatible retention or access expiry, including after an abort. |

## 2. Establish the baseline

After separate authorization only, compare actual identities, configuration, effective permissions, placement and clock evidence with the frozen manifest. Inventory run-owned resources and check for collisions before any writes. Confirm empty run scope or account for all setup events in an independently closed baseline. Freeze the [event map and observation rules](measurement-evidence.md#what-counts-as-one-event), the cut schedule, and the monitor verdict interface before generating timed traffic. Demonstrate a closed empty interval with the same proof mechanism used under load. Stop on any mismatch or missing proof.

## 3. Exercise both streams

Use distinct case IDs and fresh subjects. Pre-register requests and collect attributable effect, source, exporter, sink, and observer evidence. Close rolling cuts under load at the scheduled cadence, then stop generation, drain and close a final cut. Record actual load, fault onset and release, proof delay, queue depth, oldest pending age and recovery. A quiet interval or final drain cannot replace a required rolling cut. Keep unsupported, timed-out, inconclusive and under-load cases in the result. Resume case generation only after independent reconciliation restores a proven frontier and the remaining budget permits it.

| Case | Controlled action | Required observation and refusal test |
| --- | --- | --- |
| Normal | Exercise ordinary group removal and the owner-approved removal matrix, change and reverse a synthetic membership, and exercise user login and logout. Include a quiet interval. | Independently establish every committed effect, including both halves of a reversal, and each expected user event. Require the same closure proof for the quiet interval. |
| Backlog | Apply the approved burst, span a batch boundary and return to steady load, then drain. | Show backlog formation, oldest age and catch-up to the complete expected set. If the planned backlog never forms, mark the case unexercised. |
| Retry | Interrupt only the exporter’s run-scoped delivery. Exercise lost acknowledgements after event commit and after checkpoint persistence. Allow a newer event to arrive before an older one where supported. | Prove the injection point from independent receipts and verify original age, exact replay and gap refusal. Record unsupported variants as uncovered. |
| Restart | In separate trials restart only the run-owned exporter before sink commit, after commit before checkpoint, and after checkpoint persistence. Exercise stale-writer fencing where the protocol permits overlapping generations. | Prove each boundary from receipts, verify the authoritative checkpoint lineage, reconcile pending records and check the full set and original ages. An uncertain injection point is inconclusive. |
| Unavailable | Carry a known pending event across each separately induced source, checkpoint or sink-readback observation gap. Restore each within budget. | Observe refusal at the monitor verdict boundary during the gap. A stale frontier or zero lag fails. Verify catch-up and preserve the original interval as inconclusive. |

Limit faults to run-owned processes and connections. No identity-provider or sink restart, shared network disruption or primary outage. Any wider fault needs its own isolated plan and review.

## 4. Stop and clean up on every exit

Stop generation on scope drift, loss of isolation, unexpected sensitive output, budget exhaustion or an unexpected loss of proof. For a planned observation gap, stop new traffic at the declared cutoff, restore observation and require an independent final source cut before continuing. End injections, preserve the failure and attempt bounded reconciliation only within scope. If safe observation is impossible, record what remains unknown and proceed to authorized cleanup.

Use `run-with-temp` for disposable jobs. Keep sensitive material and scratch beneath its private `$TMPDIR`. Wait for all children. Save only [sanitized evidence](measurement-evidence.md#story-49-review-packet) outside scratch. Revoke run access in an order that preserves cleanup and independent verification. Reconcile all named resources and provider-side copies against the inventory and the approved deletion or expiry schedule. Verify actual deletion or expiry with independent receipts, including old versions and delete markers, then close remaining observer and cleanup access. Record completion times. Escalate residue, inaccessible copies or missed deadlines to Administrator and leave closeout unresolved.
