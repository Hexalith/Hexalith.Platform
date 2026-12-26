# Recovery point contract 1.0.0

A recovery point identifies one Platform-declared cut and its verified, compatible
recovery set. It is not a successful backup job, a snapshot, proof of a later
restore, or authorization to mutate or reopen production. This contract does not
change the [recovery hook wire contract](recovery-hook-v1.md). The reference
[recorder and guards](../../eng/recovery-contract/recovery_point.py) have only
synthetic adapters. The [inventory intake](recovery-inventory-v1.md) defines the
verified projection and the currently unqualified production handoff.
Do not enable the recorder in production until the inventory, chains and
independent custody from stories 8.4–8.6 are qualified, the Keycloak lag
policy and durable export evidence are available, and the executor, point store
and reference authorities are connected and qualified.

## Verification inputs

A proposal names an environment, instance and cut ID, proposes the typed
positions and provides an ordered artifact chain for each backup unit. A proposal
cannot establish the existence or time of the cut, the set required for recovery,
or the validity of any proof. Resolve those expectations from independently
enrolled authority for the exact target and cut. Missing, inconsistent or
unavailable authority refuses the point. In particular:

- Read the declared purpose and cut time and the independently trusted
  inventory for that declaration. The inventory establishes the complete
  enrolled module and shared-dependency set, the compatible retained release,
  configuration and resolved profile identities, every required position
  descriptor and every required backup unit. It picks the native or
  owner-allowlisted file-and-metadata protocol for each unit, its expected
  owner and independent custodian, the tenant-key backup unit and the
  authorities for key references and current tombstones. Use the exact-cut
  projection from [recovery inventory v1](recovery-inventory-v1.md#evidence-lookup-and-recorder-handoff),
  including independent census, survival/restore and fence/custody evidence.
  Never derive required membership from what a backup run reports.
- Match the proposal exactly to the required position descriptors and unit IDs.
  Apply the recovery hook's cut shape, all three classes, mandatory EventStore
  and Memories positions and unique position IDs and typed scopes. Each owner
  verifies its exact opaque value and at-or-before relation to the complete cut
  under its own protocol. No global numeric ordering is assumed. The Memories
  owner also verifies the exact register population and its typed sequence
  position at this cut. A restored register is not a surviving authority.
- Each unit has one recovery class. Bind it to the position IDs covered by its
  owner and class. Every authoritative-restore position has a unit. Owners
  must prove the full native or allowlisted chain from a recoverable base
  through its cut boundary and account for every dependency. A unit containing
  incidental rebuild-only state must have an owner protocol that discards it
  on restore. Raw snapshots are not authorized. The owner adapter establishes
  protocol continuity, lineage, ordering, completeness and the relation of the
  exact artifact versions and digests to the cut. The recorder reads those
  exact versions off-site and hashes all bytes. Its independently enrolled
  custodian test-decrypts the exact recovery chain using off-site independent
  access, and returns cut- and version-bound evidence. A backup job result,
  per-file encryption flag or applicant-supplied success flag is not proof.
- Use authoritative lineage to derive all tenant/key generations referenced at
  or before the cut. The independent custodian verifies the coverage projection
  of the exact key backup chain for that set. Separately read a strong current
  tombstone snapshot from the surviving authority and match each applicable
  intentional destruction to the exact tenant, generation and known lineage.
  Every reference must be backed or supported by that proof. Refuse an
  unexplained omission, unknown or mismatched lineage, contradictory evidence,
  or an unavailable mirror even if all keys appear backed. The record lists an
  erased generation only as erased, even if the backup still contains encrypted
  bytes for it. Never restore an erased generation. This write-time evidence
  does not replace current coverage and erasure checks during later recovery.
- Resolve the ratified Keycloak lag policy for this target and verify its
  durable off-primary export frontier for this cut against that policy. The
  owner proof binds the complete cut, policy, frontier and conservatively
  measured lag bound in milliseconds. It accounts for event coverage and no
  skipped older events, including backlog or restart, and uses comparable
  clocks. An HTTP success, heartbeat or newest-event timestamp is insufficient.
  Equality to the policy maximum passes. Missing, inconclusive, negative or
  over-bound evidence refuses. The [measurement proposal](../implementation/identity-event-capture-lag-measurement-proposal.md)
  supplies no production bound or compliance evidence.

Verification providers return immutable, non-secret evidence references and
their typed subjects. Adapters resolve those references from their own enrolled
authorities and must never manufacture proof by echoing the proposed subjects.
An ID naming a different custodian is not, on its own, proof of independent
failure domains, credentials or decryption access. Those are provider deployment
and qualification requirements. Keep tokens, backup contents, key material and
authority secrets out of metadata and exception details.

## Single-operator restore evidence

For each [single-operator unit](recovery-inventory-v1.md#single-operator-backup-custody),
retain the usual lineage, exact readback, digest and independent test-decryption
checks. Before publication the enrolled custodian must also return an
authenticated `verified_restore` observation. Its subject binds the exact
`UnitView` (cut, positions, unit and ordered artifact versions and digests),
the verified operator binding and the inner decryption proof reference.
The custodian must resolve the following `RestoreChecks` from retained evidence.

- `read_only_access_ref` proves that verification used the authorized read-only
  path without writer credentials or fallback.
- `immutable_retention_ref` proves that enforced off-site retention protects
  every required version against replacement and deletion.
- `isolated_restore_ref` proves a completed restore of this chain to an
  approved isolated destination, including isolation from production, the
  recovered boundary and passing owner integrity checks. For Keycloak, verify
  database recovery through the required log boundary. A scheduled backup,
  a successful decrypt or an earlier restore of another chain cannot suffice.

Require six distinct immutable references for lineage, decryption, these three
checks and the custodian's aggregate receipt. Store that receipt in the unit's
v1 `decrypt_ref` so the inner proof and checks remain resolvable together.
Keep operator and credential references out of point metadata. Missing or
mismatched evidence blocks publication. Other units retain the direct
test-decryption reference.

## Immutable metadata and confirmation

Encode the following closed record as ASCII JSON, with escaped non-ASCII,
lexically sorted object keys, no insignificant whitespace, no duplicate keys,
and no non-finite numbers. Use the exact field names below. References are opaque
non-secret IDs using the recovery-hook ID grammar. Fields for digests are
`sha256:` followed by 64 lower-case hexadecimal digits. Times use RFC 3339 and
must come from trusted, comparable clocks, with uncertainty handled by the
authority. No mutable aliases identify bytes.

| Top-level field | Required contents |
| --- | --- |
| `contractVersion`, `recoveryHookVersion` | Both exactly `1.0.0` for this format. |
| `declaration` | `key` with `target` (`environment_id`, `instance_id`) and `cut_id`, `purpose` (`periodic`, `staging-prewrite` or `retained-data`), `cut_at`, `evidence_ref`, and `attempt`. The latter is null except for `retained-data`, when it contains the same `target`, `attempt_id` and positive integer `epoch`. |
| `cut` | Hook `cutId` and `positions` with the full typed descriptors, values and relations. Sort positions by `positionId`. |
| `compatibility` | `release_id`, `configuration_digest` and `profile_digest` of the retained recovery set. |
| `inventory_ref`, `position_refs` | Trusted inventory evidence ID, and one pair of position ID and owner proof ID per cut position in the same order. |
| `units` | Sorted by unit ID. Each entry has `unit` (`unit_id`, `owner`, `recovery_class`, `position_ids`, `backup_kind`, `protocol`, `custodian`), `chain` (`unit_id`, ordered `artifacts`), `lineage_ref` and `decrypt_ref`. Each artifact has `version` (`store_id`, `object_id`, `version_id`) and `sha256`. Chains include the entire transitive closure, not just leaf versions. |
| `memories`, `memories_ref` | `population_id` and `sequence_position_id`, plus the owner evidence ID. The exact sequence is in the referenced cut position. |
| `keys` | `unit_id`, `references_authority`, `references_ref`, `backup_ref`, `tombstone_authority`, `tombstone_snapshot_ref`, plus disjoint `covered` and `erased` arrays. Sort both by tenant and generation. A generation has `tenant_id`, `generation_id` and `lineage_id`. An erased entry has that `generation` and its `tombstone_ref`. |
| `keycloak_policy`, `keycloak_frontier`, `keycloak_ref` | Policy has `target`, `policy_ref` and `max_lag_ms`. Frontier has matching `policy_ref`, `frontier_ref` and `lag_ms`. The last top-level field is the export verification evidence ID. |
| `verified_at` | Trusted instant after the required verification and before or at durable publication. |

The archive uses the exact cut key under an environment-instance prefix.
The recorder is its only authorized writer. Publish create-only to immutable,
off-site, independently accessible storage. Equal bytes may resolve to the same
registered object version. Different bytes for the same key are an immutable
conflict, never a replace. Durably register the point and its complete versioned
dependency closure under the reference authority before making it available
for confirmation. Publication cannot race a delete of a required artifact.
Staged object bytes without committed registration confer no availability.

The point locator combines the cut key, immutable archive version and SHA-256
of the exact published metadata bytes. A confirmed point requires a strong
readback from the trusted store of that precise registered version and bytes,
with observed times satisfying cut ≤ verification ≤ publication ≤ readback.
Compare the registered dependency set to the closure in the published bytes.
Neither an acknowledged create alone nor an uncertain write is success. After a
lost publication acknowledgment the point store adapter must reconcile the
original request using a strong read of the registered immutable version. It
may return that version only if its cut key, exact requested bytes and complete
dependency set match. If readback is uncertain, reconcile against that same
reference and its original bytes and dependencies. Keep the exact request
available for reconciliation if uncertainty outlives the original call.
Do not invoke the recorder afresh as a retry. A new verification can produce
different bytes, including a different verification time, and cannot replace
the original record. Unresolved uncertainty refuses the point. A later strong
read at the effect boundary confirms availability again.
A point locator supplied by a caller is not proof of its provenance or content.

## Retained-data attempt and first effect

Both Administrator-approved retained-data branches require this point, including
compatible G1 repair. The executor supplies the current verified holder's
production instance, attempt, epoch, approval, acquisition time, active attempt
revision and authorized restore set, as well as trustworthy absence of any
first mutation. The restore binding is the compatible retained set, not
necessarily the candidate being deployed. The recorder requires a declared cut
strictly after lock acquisition for that exact holder, attempt and epoch. It
runs and confirms publication while the executor serializes attempt state. A
periodic point cannot be relabelled. The point reference is bound again at first
effect and cannot be carried forward to a different attempt or epoch.

At its first mutation, the executor repeats the current-holder and immutable
readback checks. It must refuse absent, wrong-instance, cross-attempt,
stale-epoch, periodic, pre-lock or post-mutation evidence. Immediately at commit,
check the live verified attempt revision and absence of mutation again, and make
a durable point reference effective before allowing the effect. Compare
acquisition and first-effect times against the trusted cut and readback
observations. The effect must be strictly after readback. The reference/point
availability check, attempt/epoch guard, first-mutation recording and mutation
require one atomic boundary or equivalent authority-enforced fencing. No old
writer may commit late. A read of the attempt store followed by a mutation
outside that boundary is insufficient. The guard calls the boundary's
conditional mutation operation and requires a confirmed commit receipt naming
the exact attempt and point, with the first-effect timestamp. It does not
issue a reusable permission.

The reference must last while the attempt can need recovery. On uncertainty,
keep protection and reconcile the committed attempt, effect and reference
state before doing anything that depends on the outcome. The
[attempt store](attempt-store-v1.md) supplies verified lock and epoch state. It
does not by itself fence provider effects, track recovery-point pins or
implement this boundary.

## Reference safety and pruning

The reference authority exposes one strong complete revision over the retained
point/dependency graph, open recovery, pending named recovery and unadopted
staging reset references. Its scope includes all writers that could publish,
pin, adopt, reset or delete, even across instances if they share artifacts.
Expiry of release evidence does not remove any of these references. For staging,
the authority supplies each relevant candidate's complete pre-write point
history under the most recent verified reset boundary (or independently verified
initial baseline). The guard preserves the earliest pre-write point since that
boundary, including same-candidate reruns. If comparable times tie at the
earliest boundary, keep all ties. Missing reset verification or uncertain
reference history is not permission to change that boundary. See
[staging evidence policy v2](staging-evidence-policy-v2.md).

Pruning skips protected points even in a mixed selection. It removes only
explicitly selected unpinned point versions and dependency versions not needed
by any other retained point, including shared transitive ancestors. If all
selected points are protected, no delete is issued. A pruned later pre-write
point can remain in staging history, but a missing earliest point is
inconsistent. All windows that name the same cut must agree on its immutable
point reference and cut instant. Do not infer the decision from an eventually
consistent listing, point timestamps, caller-provided pins or a partial graph. Unknown references,
unavailable authority or a concurrent change must refuse. At the delete
boundary, atomically compare the complete reference revision and exclude the
exact point and artifact versions against new publications or pins. A provider
can couple physical deletion to that commit, or durably reserve the exact
versions against reuse before deletion with crash-safe reconciliation. In the
latter case a `Deletion` receipt confirms the exclusion, not necessarily
completed physical removal. If the operation is uncertain, consult the
authority before applying any delete or retry. This guard neither selects a
cadence/retention policy nor removes orphan objects outside the retained graph.
