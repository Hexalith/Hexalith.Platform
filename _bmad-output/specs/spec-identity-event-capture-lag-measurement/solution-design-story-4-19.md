---
title: "Story 4.19 · Isolated identity-event capture-lag measurement"
template: solution-design
version: 1.0.0
category: decisions
status: final
created: 2026-12-17
updated: 2026-12-17
reviewer: Administrator
sources:
  - SPEC.md
  - execution-plan.md
  - measurement-evidence.md
  - attempt-manifest.template.json
  - synthetic-evidence.json
  - verify_synthetic_evidence.py
  - ../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md
  - ../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml
  - ../../initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md
  - ../../../docs/contracts/realm-contract-v1.md
  - ../../../docs/contracts/recovery-point-v1.md
  - ../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md
---

# Story 4.19 · Isolated identity-event capture-lag measurement

## Table of Contents

- [Executive summary](#executive-summary)
- [Problem and constraints](#problem-and-constraints)
- [Options considered](#options-considered)
- [Proposed solution](#proposed-solution)
- [Integration and data flows](#integration-and-data-flows)
- [Operational and security posture](#operational-and-security-posture)
- [Manifest binding decisions](#manifest-binding-decisions)
- [Rollout and risks](#rollout-and-risks)
- [Cost and effort](#cost-and-effort)
- [Administrator decision](#administrator-decision)
- [Smallest implementation ticket](#smallest-implementation-ticket)

## Executive summary

**Administrator approved offline preparation of one staging-intended exporter candidate on 2026-12-17.** The reviewed repository establishes the staging realm contract and topology requirements. The exact exporter candidate and versioned staging export baseline still need to be produced. An isolated run stays blocked pending all manifest bindings and separate authorization. `ratifiedMaximumMs` remains `null`. [Story 4.19 spec](SPEC.md) · [Epic 4 sequence](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#dependencies-that-need-more-than-a-board-status)

## Problem and constraints

Story 4.9 needs evidence of the time from an authoritative identity effect to independently verified off-primary capture. Preserve the observed loss window for **non-admission identity-provider removals**. Signed production-admission records and recovery revocation reconciliation retain their existing authority. Only the isolated measurement slice can precede Story 4.9. Final Story 4.19 staging qualification requires the ratified bound **and** EventStore’s staging admission predicate with its tenant-lifecycle clause. Story 4.9’s canonical profile, exact-subject CI and maintainer approval requirements still apply. [Epic 4 tickets 9 and 19](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml) · [Recovery-point contract](../../../docs/contracts/recovery-point-v1.md)

Story 4.14 stays **in progress**. Provisioning, live qualification, credential issuance and Stage 1 remain on **HOLD**. All **17 access checks** remain outstanding. Scaleway `fr-par` stays on **HOLD**, no replacement is approved, and downstream gates stay closed. Use synthetic identities, disposable resources and a separately scoped sink. Exclude live realms, shared infrastructure, Story 4.14 resources and incident or recovery credentials from the trial. [Story 4.14 archive qualification](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#story-414-archive-qualification) · [Access-check inventory](../../initiative-platform/walkthrough-s414-stage1-successor/custody/provisioning/verification.draft.json)

### Candidate and staging baseline

| Question | Offline finding |
| --- | --- |
| Exact exporter candidate | **Missing from reviewed evidence.** The checkout at Platform `8d274cf97b9d87156cfb9a122f0bb70ebe6d90e0` and the working spec were checked. Searches of application, infrastructure, deployment, engine and workflow sources and the Epic 4 evidence found no Story 4.19 exporter revision, built image or binary digest, loaded export configuration, or paired sink/checkpoint receipt. The private OIDC and recovery probes check access and restoration facts. The fixture verifier has no runtime adapters. [Measurement proposal](../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md) · [Private OIDC probe](../../../eng/recovery-preparation/keycloak_private_oidc.py) · [Fixture verifier](verify_synthetic_evidence.py) |
| Intended staging baseline | **Documented intent.** A separate staging realm on the existing shared Keycloak server and database, generated forward-only by a staging-only management client using the realm contract bound in the release record. One client per surface, explicit audience and exchange permissions, separate admission groups, constrained synthetic clients, and EventStore’s staging-only tenant-lifecycle clause. Export both event classes off-cluster. [Epic 4 ticket 19](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tickets/tickets.toml) · [Environment-specific identity realms (AD-6)](../../initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-6--environment-specific-identity-realms-adopted-amended) |
| Exact baseline to qualify | **Missing versioned export declaration.** The local v1 comparator names Keycloak `26.6.4`, enables user, admin and admin-detail storage and renders an empty listener list. The November 30 Story 4.1 inventory records the hosted Keycloak pod image digest `sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` as a historical observation. The intended release still needs exact server, provider, event settings and delivery-path pins. Require the staging owner to publish the versioned proposed baseline and map it to the isolated candidate before preflight. [Realm contract v1](../../../docs/contracts/realm-contract-v1.md) · [Declaration](../../../src/Hexalith.Platform.Composition/Declarations/realm-contract.v1.json) · [Renderer](../../../src/Hexalith.Platform.Composition/PlatformLocalRealm.cs) · [Historical inventory](../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/live-inventory.json) |

## Options considered

| Option | Value | Decision |
| --- | --- | --- |
| Poll the stock event endpoints and archive pages | Lowest integration effort. Useful for comparing projection fields and observed delivery. | Time ordering and offset pagination provide no repository-backed closure contract. An identical second poll can miss tied, late or truncated events. [Measurement evidence](measurement-evidence.md#when-capture-is-proven) |
| Build a retained, replayable source reader and one staging-intended exporter | Reuses the same delivery path for the isolated measurement and future staging. Requires a source-owner coverage contract and exact sink semantics. | **Proposed.** Require the same artifact and configure only declared environment differences. |
| Continue fixture-only work and defer candidate selection | Retains a cheap regression suite for the proof rules. | Keep fixtures as a verification layer. Measurement and ratification stay pending until the candidate and baseline exist. |

## Proposed solution

Build one realm-scoped pull exporter with a replayable source adapter, bounded buffer and a single selected, independently operated versioned sink service. Use that service for immutable checkpoint generations and a guarded authoritative head if it can prove both persistence and fencing. Keep the provider adapter at the infrastructure boundary and Platform composition declarative. Start with one ordinary synthetic group-removal path, its reversal, and login/logout for both event streams. Treat all other removal paths as uncovered until the identity owner maps and verifies them. This is the first build increment. A later representative measurement must exercise the approved coverage and the five cases in the execution plan. [Execution plan](execution-plan.md)

```mermaid
flowchart LR
    subgraph Primary["Disposable primary domain"]
        KC["Keycloak and retained admin/user events"]
        State["Authoritative identity state and effect evidence"]
        Export["Replayable exporter"]
        KC --> Export
    end
    subgraph OffPrimary["Independent failure domain"]
        Store["Exact event versions and checkpoint head"]
        Custody["Independent access and decryption"]
        Monitor["Independent observer and monitor"]
        Monitor --> Store
        Monitor --> Custody
    end
    Export --> Store
    Monitor -->|read closed cuts| KC
    Monitor -->|read effects| State
```

**Baseline and equivalence evidence.** Pin the staging realm declaration and rendered settings, release/contract revision, Keycloak image, provider builds and database version and topology, enabled events and filters, retention, payload projection, reader cut semantics, exporter revision and artifact digest, queue/batch/retry settings, sink and checkpoint protocols, placement and monitor cadence. Bind the isolated rendered configuration and loaded artifact identities against that declaration. Include capacity and contention from the shared Keycloak/database workload in the comparison. Use synthetic background load only with a documented staging basis. Require owner evidence for each material difference or exclude the affected regime. Missing source semantics or unexplained delivery-path differences block a representative claim. [Source and exporter bindings](execution-plan.md#1-bind-one-attempt-before-requesting-execution)

## Integration and data flows

1. **Witness the effect independently.** Before submission, the driver records each operation, fixture, action, actor and expected outcome-to-event mapping with stream, type and multiplicity. The identity owner supplies commit or rollback evidence from the authoritative membership/state transaction, exposed through a narrowly scoped read path separate from event storage and exporter state. For the first fixture, a serialized fixture writer and an independent membership read before and after each operation may supply equivalent evidence if the owner proves authoritative reads, exclusive mutation and a completion boundary. For a reversal, witness the removal before permitting re-add and witness re-add separately. Resolve timeouts through the effect authority or hold the cut inconclusive. Account for error, no-effect and secondary events. Correlate by a propagated identifier or unique synthetic subject/resource and action without overlapping ambiguity. A committed removal missing its expected event on a proved closed cut fails coverage. [Event accounting](measurement-evidence.md#what-counts-as-one-event)
2. **Close both streams at one horizon.** Use a retained snapshot with a source-owner-proved producer fence. If the selected provider has none, propose a realm-scoped generation barrier at the event source. Register covered work before it can take effect. At each rolling cut, assign new work to the next generation and drain the earlier registered work to committed event writes or a proved terminal outcome. Delayed writes retain their original generation. Seal the earlier generation only after both streams and the independent effect authority confirm coverage through the same horizon. The sealed snapshot identifies the realm, epoch, retained baseline and per-stream cursor ranges, including any partitions and quiet streams. On readback, continue by stable cursor and tie-break key and reconcile complete ambiguous time groups. Use stable source keys scoped to instance, realm, stream and native ID or an owner-proved equivalent. A producer able to bypass the fence, an unsealed late write, a reset or retention loss holds the shared frontier. The source owner must prove this works through in-flight commits, failures and asynchronous paths under rolling load. [Common-cut contract](measurement-evidence.md#when-capture-is-proven)
3. **Write and verify exact versions.** Conditionally create one durable version per stable source key under `hx419/<run>/<attempt>/`. Persist the canonical projection and bind the provider receipt to namespace, key, version, bytes or digest, and its documented persistence condition. Resolve a lost acknowledgement by reading the exact committed version and comparing content before retry. The observer separately enumerates scoped objects and versions, reads the exact versions directly, and compares canonical fields from source and sink. Explain pending or out-of-cut versions and reject unexplained versions, conflicts and delete markers. [Durable inventory and readback](measurement-evidence.md#when-capture-is-proven)
4. **Publish and recover the checkpoint.** After all members of the cut have durable receipts, write an immutable generation containing its predecessor digest, source epoch, cut vector, writer epoch and exact version/digest map. Publish the exact generation with a durable conditional head update that checks the previous head and the active writer epoch. The observer resolves the authoritative head and validates the lineage from the last accepted generation. A replacement writer obtains a fresh fence, recovers the head without local state and reconciles committed-but-uncheckpointed versions against retained source data. After an uncertain head update, prove whether the exact generation is authoritative or in its accepted lineage before resuming. Keep the original event age. Reject stale publication, forks, regressions and conflicting replay. An interrupted writer's unpublished generation cannot advance coverage. [Proposed delivery protocol](execution-plan.md#proposed-delivery-protocol)

```mermaid
sequenceDiagram
    participant W as Effect witness
    participant S as Keycloak source
    participant X as Exporter
    participant D as Independent sink
    participant O as Observer
    W-->>O: Authoritative outcomes through horizon
    S-->>O: Independently read both sealed cursor ranges
    S-->>X: Replay retained records
    X->>D: Conditionally create exact versions
    D-->>X: Durable commit receipts
    X->>D: Persist generation and conditionally publish head
    O->>D: Enumerate, read exact versions and resolve head
    O->>O: Reconcile effects, source, versions and checkpoint
```

For a closed cut require **`E = D = C`**. `E` is the independently enumerated source key set reconciled to effects, `D` the independently verified exact durable versions, and `C` the authoritative checkpoint membership. Compare key sets and require the same projection and exact version per key. A newer login cannot advance coverage over an older pending removal. No available frontier verdict can depend on newest timestamp, counts, silence or exporter state alone. [Reconciliation rules](measurement-evidence.md#when-capture-is-proven)

## Operational and security posture

- **Survive primary loss.** Map the sink, checkpoint head and generations, observer, receipt trust and key custody through provider account, physical site/host/storage, administration, authentication, DNS, routing, TLS and decryption. Keep access, trust and keys usable without services in the primary domain. Under separately authorized isolated scope, remove the observer's dependency paths to the disposable primary and prove fresh resolution, authentication, exact-version enumeration, decryption and checkpoint-chain reconstruction from the independent side. Reconcile against a sealed reference cut retained off-primary before the exercise. After restoring the isolated source path, a clean replacement exporter must recover that persisted head, reconcile pending writes and resume with the original age. A provider persistence contract and placement evidence are required as well as readback. A different prefix or nominal account alone proves no independence. Without the survival proof, any observations describe the healthy path only. [Independence requirements](execution-plan.md#1-bind-one-attempt-before-requesting-execution) · [Independent backup authority (AD-12)](../../initiative-platform/architecture-platform-2026-09-27/architecture-platform-2026-09-27.md#ad-12--independent-backups-and-prepared-replacement-capacity-adopted-amended)
- **Measure at the monitor boundary.** Start at the earliest defensible authoritative effect/occurrence time with precision and uncertainty, or separately label the continuous pre-submit-to-verified-capture interval. End at the first independent rolling verdict that completes all proofs for that event and older required work. Preserve UTC endpoints, clock uncertainty, monotonic brackets, process/boot IDs and original age across retries. The compatible UTC upper endpoint is `ceil((finish + finish uncertainty) - (start - start uncertainty))` in milliseconds. Use the more conservative compatible estimate when an independent monotonic bracket is available. During a proof gap retain the last proven frontier as historical, emit unavailable, and retain the interval as inconclusive after catch-up. [Timing and decision rules](measurement-evidence.md#how-to-time-the-proof)
- **Scope and close out access.** Separate the fixture writer, synthetic app actors, exporter, observer, cleanup owner and evidence custodian. Constrain source access to the named fixtures and realm, exporter writes to the run prefix and fenced head, and observer access to read-only. Exclude real identities and master, cross-realm and backup privileges. Store credential references only. Retain sanitized, attributable evidence with immutable references and digests, including failed, aborted and superseded attempts. Account for provider copies and versions, verify deletion or expiry and revoke scoped access through independently witnessed closeout. [Realm and teardown rules](execution-plan.md#realm-and-principals) · [Review packet](measurement-evidence.md#story-49-review-packet)

## Manifest binding decisions

Each row is a decision on the **full** binding. Repository evidence supports contract intent and fixture behavior. None of the 13 rows has the exact binding and independent evidence required for an authorized attempt. Roles below are proposed. [Attempt manifest](attempt-manifest.template.json)

| Manifest refusal | Decision | Proposed owner and evidence needed |
| --- | --- | --- |
| `attempt-unbound` | Remains blocked | Platform maintainer, proposed `@jpiquot`. Bind unique IDs, named operator, observer and cleanup principals, command/tool digests and evidence destination after candidate and scope selection. |
| `isolated-source-unbound` | Remains blocked | Keycloak source owner. Pin actual instance, issuer, realm, server/provider/DB versions, effective config digest, retention, topology and inventory. Local v1 is a comparator. |
| `exporter-or-staging-equivalence-unproven` | Requires implementation | Platform Story 4.19 exporter owner with staging workload owner. Deliver staged-intent artifact and exact offline baseline, loaded artifact identities, equivalence matrix and excluded regimes. |
| `effect-coverage-unproven` | Requires implementation | Identity policy/effect-evidence owner with Keycloak source owner. Deliver path inventory, independent outcomes, correlation, expected event map and versioned projection. |
| `common-cut-unproven` | Requires implementation | Keycloak source owner with database owner. Deliver retained snapshot/fence evidence, source epoch, stable paging, common cut vector and quiet-cut, late-commit, reset and retention tests. |
| `checkpoint-lineage-unproven` | Requires implementation | Exporter owner. Deliver generation and head protocol, fencing and exact membership, then prove lost-ack and restart recovery across commit boundaries. |
| `durable-inventory-unproven` | Remains blocked | Sink/checkpoint service owner. Select exact service/version and scope with documented durable conditions, service-issued receipts, independently enumerable versions and exact-byte readback. Build the adapter once chosen. |
| `failure-domain-independence-unproven` | Remains blocked | Independent recovery observer with sink and key custodians. Bind placement and dependency map, independent access and separately scoped read/decrypt survival evidence. |
| `access-scope-unproven` | Remains blocked | Access owner with source and sink owners. Bind principals, references, expiry and resource controls. Verify negative cross-realm and cross-prefix access, exporter deletion denial and observer mutation denial in scoped qualification. |
| `workload-or-fault-envelope-unbound` | Remains blocked | Staging workload owner and fault lead. Supply staging load evidence, achieved-load bands, fault points, repetitions, required coverage and finite setup, catch-up, stop and teardown budgets. |
| `monitor-or-clock-unproven` | Requires implementation | Independent monitor owner. Pin the monitor, cut cadence, clock inputs, timing modes, oldest-age continuity and unavailable verdict. The fixture replayer supplies acceptance examples. |
| `disposal-or-evidence-unbound` | Remains blocked | Cleanup owner and evidence custodian. Bind the synthetic field set, copy inventory, compatible expiry and retention, closeout receipts and sanitized evidence replay. |
| `separate-authorization-absent` | Remains blocked | Administrator. Separately authorize the exact frozen manifest digest with allowed principals, actions, resources, faults and validity window. Leave the detached row unset in the bytes submitted for review. |

## Rollout and risks

| Review checkpoint | Approver and status | Evidence or refusal |
| --- | --- | --- |
| Offline candidate build | Administrator approved preparation. Owner appointments and exact baseline pins are pending. | Review one source/DB route, one sink/checkpoint protocol, one monitor and a same-path staging baseline. Stop if the source cannot prove effect coverage and common closure under load. |
| Isolated attempt | Administrator and independent observer, blocked | Freeze the complete manifest and require its separate authorization. Exercise normal, backlog, retry, exporter restart and unavailable cases. Prove batch/page crossing, actual backlog, lost acknowledgements and pre/post-commit fault boundaries. A final drain cannot replace rolling cuts. Stop on unauthorized scope, missing proof or exhausted budget. Reconcile where safe, then verify teardown. [Execution plan](execution-plan.md#3-exercise-both-streams) |
| Story 4.9 decision | Platform and Administrator, pending measurement | Deliver sanitized attempts, proof replay and the worst conservative intervals by comparable method and supported envelope. Include failures, exclusions and cleanup. Resolve missing coverage before proposing any finite bound. [Ratification criteria](measurement-evidence.md#ratification-remains-a-separate-decision) |
| Final staging qualification | Platform and EventStore owners, gated | Verify the actual staging identities and path against the ratified Story 4.9 policy and EventStore predicate. Carry forward the equivalence matrix and requalify changes that affect the claim. [Epic 4 sequence](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/staging-sequence.md#dependencies-that-need-more-than-a-board-status) |

## Cost and effort

The main implementation dependency is a Keycloak source-owner contract for rolling closure and independent effects. Keep the first increment to one reader, exporter, sink, checkpoint protocol and read-only verifier, without a new broker or clock service. The staging workload, fault and cleanup owners must propose finite record, payload, queue, scan, runtime, storage and spend ceilings before a run. Include provider version retention and independent observer/custodian effort. Leave estimates and the capture-lag maximum unset. [Experiment budgets](execution-plan.md#budgets-the-owner-must-supply)

## Administrator decision

On 2026-12-17 Administrator replied “approve” to the offline build proposal below. The decision commissions preparation of one staging-intended two-stream exporter candidate. The owner appointments and actual attempt bindings require their own evidence.

| Responsibility | Proposed owner |
| --- | --- |
| Exporter delivery and staging baseline | Platform maintainer `@jpiquot` owns the build, versioned baseline, equivalence matrix and unresolved bindings. [Measurement proposal](../../../docs/implementation/identity-event-capture-lag-measurement-proposal.md#ownership-and-current-inputs) |
| Source and removal coverage | Administrator sponsors the identity policy decision and appoints the shared Keycloak/PostgreSQL operator to sign the exact provider path and transaction/producer coverage. The identity policy owner signs which non-admission outcomes and events that path covers. [Recovery inventory owner handoff](../../../docs/contracts/recovery-inventory-v1.md) |
| Independent custody and verification | Administrator appoints a storage/key custodian to own sink placement, receipt semantics and recovery access. An independently appointed read-only monitor owner owns the evidence verdict and holds neither exporter nor checkpoint publication authority. |

| Baseline input | Proposed first build |
| --- | --- |
| Keycloak and PostgreSQL | Start from the historical shared-server image pair as provisional build inputs. Keycloak `quay.io/keycloak/keycloak@sha256:82a77884f3af238beab1e7afd63b5f530e1b5c0590bd7aa60b40a40463e29b2c` and PostgreSQL `docker.io/library/postgres@sha256:86d2fe3ed4d43250d2865b551fca46478361c4cd7e359939ad6e8663be274f3a`. The source owner confirms or replaces both pins before freezing the baseline and records the loaded provider, database settings and contention model. Generate the isolated realm from the v1 declaration with both event streams and admin details enabled. [Historical inventory](../../implementation-artifacts/evidence/epic-4/4-1/20261130t1955z-hop2-preparation/live-inventory.json) · [Realm contract v1](../../../docs/contracts/realm-contract-v1.md) |
| Source route | Build a Keycloak-side retained reader with the realm generation barrier described above. Keep the effect witness on authoritative membership state. The source owner identifies every producer needed by the first slice, including asynchronous and error paths, and proves they participate in the barrier. If the supported provider hooks cannot cover a path, return the specific gap before treating the slice as representative. |
| Sink and checkpoint | Evaluate one dedicated, versioned Amazon S3 general-purpose bucket as the Story 4.19 sink candidate, in independently administered off-primary scope. Use conditional creation for event and generation objects. Require exact version IDs and independent byte readback. A narrow off-primary checkpoint publisher holds the sole head-write permission. It checks the active epoch and predecessor in the current head document, then compare-and-swaps that version's ETag. Takeover changes the epoch through the same conditional update. The custodian must validate these semantics, the durable receipt contract and off-primary access before enrollment. This proposal is scoped to the Story 4.19 measurement path. [Repository review of S3 version and conditional write semantics](../../initiative-platform/tickets/epic-publish-retained-releases-and-run-the-isolated-staging-environment/tech-evaluation-s414-replacement-archive.md) |

Account, region, principals, key custody and service evidence stay open until the custodian supplies them. The separate isolated-run authorization, Story 4.9 decision and EventStore staging admission predicate retain their respective gates.

## Smallest implementation ticket

**Build the first staging-intended two-stream exporter candidate and offline evidence contract.** Proposed assignee is Platform maintainer `@jpiquot`, with the source, identity policy, custody and monitor owners above. Use offline component and fixture checks for ticket acceptance. Provider, deployment, representative load and primary-loss proof still require the separately authorized attempt.

Offline acceptance checks for that ticket:

1. Retain the source revision, build and artifact digests, rendered value-free baseline and isolated settings, and a reviewed parity matrix with excluded regimes. Mark the candidate as unqualified for staging.
2. Exercise ordinary group removal, its reversal and login/logout through the same source/exporter interfaces intended for staging. Show independent effect receipts and stable joins. Refuse an unwitnessed reversal, unresolved timeout, missing mandatory event or ambiguous key.
3. Demonstrate both streams closing at one horizon during writes and during a quiet interval. Cover equal timestamps across pages, a delayed producer, retention loss and reset. Show an older pending removal blocking a newer login.
4. Verify create-only exact versions, independent inventory and readback, and fenced checkpoint recovery with the exporter cache discarded. Cover lost event and head acknowledgements, restart before commit, after commit before checkpoint and after checkpoint, stale writers, wrong versions and unexplained objects. Supply the selected service's persistence contract and the independent read/decrypt test plan for later authorization.
5. Produce sanitized evidence sufficient to replay `E = D = C`, compare the monitor’s rolling verdict and preserve age through restart and observation gaps. The fixture verifier must retain its refusal behavior. Leave attempt readiness false, the maximum unset, and every Story 4.14 and downstream gate held.
