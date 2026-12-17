# Isolated execution plan for Administrator review

**Decision requested** — Retain or revise the proposed experiment and its refusal criteria. **Run readiness is blocked.** No exact export implementation, target, durable checkpoint, approved workload or execution authority is supplied. The following steps describe a future attempt only.

## 1. Bind one attempt before requesting execution

The Platform maintainer prepares a value-free manifest with unique run and attempt IDs, operator, independent observer, cleanup owner, authorization scope and expiry, reviewed commands, tool digests and evidence destination. Bind every item below to exact identities. Return incomplete or changed manifests for review. Approval of this design confers no operational authority.

| Subject | Proposed shape | Required binding and proof |
| --- | --- | --- |
| Source | Disposable isolated Keycloak instance and store, fresh realm `hx419-<run>-<attempt>` | Pin instance, issuer, realm ID, server image digest, storage and event-provider versions, contract revision, generated configuration digest, event retention and supported read/commit semantics. Compare topology, capacity and settings to intended staging. |
| Exporter | Run-owned instance of the actual Story 4.19 exporter, reading both event classes and replaying from retained source data | Name owner, version, revision, binary/image digest, event subscription or read protocol, filters, schema, pagination or partitions, queue limits, batching, retries, deduplication, checkpoint persistence and restart behavior. Document how a missed notification is recovered. |
| Sink | Dedicated durable store, create-only event records and checkpoint generations beneath `hx419/<run>/<attempt>/` | Bind service and version, account, endpoint, physical placement, store, prefix, exact-version read semantics, retention, documented durable-commit condition and matching receipt fields. Identify checkpoint store and its durability independently if separate. |
| Independence | Observer outside the exporter with fresh reads directly from source, sink and checkpoint store | Map cluster, hosts, storage, power/site, administrative access, credentials and key dependencies. Show why loss of the primary cluster and its storage still permits independent reads and decryption. A second prefix, replica on the same cluster or different account name alone is insufficient. |

The [v1 contract](../../../docs/contracts/realm-contract-v1.md) identifies Keycloak 26.6.4 for local use. Its [declaration](../../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json) enables user, admin and admin-detail storage. [PlatformLocalRealm](../../../src/Hexalith.Platform.Composition/PlatformLocalRealm.cs) sets an empty listener list. Treat these as comparison inputs only. Require the actual export route and explain every difference from staging. A mock, an in-memory sink or unexplained configuration drift cannot support ratification.

### Proposed delivery protocol

For review, assume the exporter can enumerate retained committed records from a verified baseline for both streams. Re-scan the bounded attempt history on recovery. For each stable source key, conditionally create one event version. On uncertain commit, resolve the existing version and compare contents before retrying. Record conflicts as failures. Publish a new durable checkpoint manifest only after every member through the source cut has a durable receipt. Include the prior generation, stream cuts and exact key-to-version mapping. On restart, recover the last complete generation and reconcile later writes.

The observer obtains its own source enumeration and verifies the manifest against actual sink contents. If staging uses another protocol, document and review its equivalent proofs before execution. A special test exporter cannot qualify a different staging implementation.

### Realm and principals

- Derive the synthetic configuration from the versioned value-free contract. Require `eventsEnabled`, `adminEventsEnabled` and `adminEventsDetailsEnabled` true. Record effective event types, exclusions, listener/store configuration, retention and synthetic tenant. Check both streams independently before timed work. Keep detail bodies private.
- Use flagged synthetic clients with explicit surface, audience and exchange permissions, full scope disabled, no admin or cross-tenant rights. Keep `hexalith-admission` empty. Use `hexalith-synthetic-admission` only for synthetic membership. Use a disposable ordinary access group for non-admission removals.
- Separate a realm-scoped management writer from application actors. Restrict its actions to the named fixtures. Give the exporter source read and scoped event/checkpoint creation rights. Give a separately controlled observer read-only access. Reserve deletion for the named cleanup owner within the run inventory. Bind principal IDs, credential references, allowed operations and expiry through teardown. No master, cross-realm, database backup/restore or incident access.
- Exclude production, staging, shared Keycloak, existing local realms, cluster administration and archive candidates. This trial neither commissions an archive design nor exercises Story 4.14 checks.

### Budgets the owner must supply

All values below are **required and unset**. Record units, finite limits, rationale and responsible owner in the manifest. These limits control the experiment. No trial timeout defines acceptable capture lag.

| Budget | Freeze before authorization |
| --- | --- |
| Representative load | Staging basis for steady and peak operations per second by class, mix, payload sizes, concurrency, burst length, record count, repetitions, minimum backlog to exercise, and queue, byte and cost ceilings. Include enough events to span a batch or page. |
| Faults | Per-case injection point, maximum interruption, retry count and delay, restart count, observation blackout and recovery allowance. One fault at a time. |
| Execution | UTC start and hard stop, setup, case and catch-up deadlines, polling interval, maximum clock uncertainty, total duration and reserved teardown time. Stop starting cases before the cleanup reserve. |
| Retention and disposal | Keep source history, replay state and sink versions through the last independent reconciliation. Specify expiry and latest verified deletion time for every disposable copy, plus a separate retention period, custodian and disposal date for sanitized evidence. Reject incompatible retention or credential expiry. |

## 2. Establish the baseline

After separate authorization only, compare actual identities, configuration, permissions, placement and clock evidence with the frozen manifest. Inventory run-owned resources and check for collisions before any writes. Confirm empty run scope or account for all setup events in an independently closed baseline. Freeze the [event map and observation rules](measurement-evidence.md#what-counts-as-one-event) before generating timed traffic. Stop on any mismatch or missing proof.

## 3. Exercise both streams

Use distinct case IDs and fresh subjects. Pre-register requests, collect independent evidence continuously, stop generation, drain and reconcile through a closed source cut after each case. Record actual load, fault onset, release, queue depth, oldest pending age and recovery. Do not start another case across an unresolved gap.

| Case | Controlled action | Required observation and refusal test |
| --- | --- | --- |
| Normal | Add and remove an ordinary group membership, change and reverse a synthetic membership, and exercise user login and logout. Include a quiet interval. | Match every committed change, including both halves of a reversal, and each user event. A matching final realm state or a heartbeat cannot establish coverage. |
| Backlog | Apply the approved burst, span a batch boundary and return to steady load, then drain. | Show backlog formation, oldest age and catch-up to the complete expected set. If the planned backlog never forms, mark the case unexercised. |
| Retry | Interrupt only the exporter’s run-scoped delivery, including a lost acknowledgement after commit. Allow a newer event to arrive before an older one where supported. | Show the original age survives, identical replays reconcile and the gap blocks progress. A conflicting duplicate or skipped event fails. Record unsupported variants as uncovered. |
| Restart | In separate trials restart only the run-owned exporter before sink commit, after commit before checkpoint, and after checkpoint persistence. | Prove each boundary from receipts, compare checkpoint generations, replay pending records and verify the full set and original ages. An uncertain injection point is inconclusive. |
| Unavailable | Separately suppress source enumeration, exporter checkpoint observation and sink readback at the observer. Restore each within budget and reconcile. | Require an explicit unavailable interval and no stale or zero-lag success. Verify complete catch-up. Preserve the inconclusive interval even when the refusal behavior is correct. |

Limit faults to run-owned processes and connections. No identity-provider or sink restart, shared network disruption or primary outage. Any wider fault needs its own isolated plan and review.

## 4. Stop and clean up on every exit

Stop generation on scope drift, loss of isolation, unexpected sensitive output, budget exhaustion or an unexpected loss of proof. For a planned observation gap, stop new traffic at the declared cutoff, restore observation and require an independent final source cut before continuing. End injections, preserve the failure and attempt bounded reconciliation only within scope. If safe observation is impossible, record what remains unknown and proceed to authorized cleanup.

Use `run-with-temp` for disposable jobs. Keep sensitive material and scratch beneath its private `$TMPDIR`. Wait for all children. Save only [sanitized evidence](measurement-evidence.md#story-49-review-packet) outside scratch. Revoke run access in an order that preserves cleanup and independent verification. Remove run-owned clients, users, realm, temporary stores, queued data, sink versions, checkpoints and processes. Verify absence against the initial inventory, then close remaining observer and cleanup access. Record completion times and independent receipts. Escalate residue or missed deadlines to Administrator with the exact outstanding scope. Never broaden permissions or claim clean completion.
