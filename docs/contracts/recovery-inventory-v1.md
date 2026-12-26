# Recovery inventory intake v1

A recovery inventory identifies what an exact deployed release needs to recover
and who can prove it. It is not a backup job result, a deployed roster inferred
from source, a key escrow, or a recovery point. Story 8.4 supplies the contract and
[provider-neutral validator](../../eng/recovery-contract/recovery_inventory.py).
It does not connect a hosted adapter or authorize discovery, backup, restores,
credential issuance, cluster changes, or reopening.

## Binding and sources

The versioned intake is a closed Python record model, not an additional hook,
point, or release-record wire format. Use tuples for collections, the
[hook ID grammar](recovery-hook-v1.md) for all IDs and evidence/procedure
references, and the [point digest and time grammar](recovery-point-v1.md) for
compatibility and declared cut time. IDs are non-secret references, including
identifiers for credentials and private custody records. Do not retain tokens,
passwords, key or share bytes, encryption configuration contents, environment
exports, provider payloads or direct secret locators. A syntactically valid
identifier is not a content scanner. Keep material outside the intake,
projection, logs and exception details.

The caller supplies a `Submission`, the trusted selection's `CutKey`, an
independently enrolled `InventoryAuthority`, and the enrolled Administrator
identity. The binding is `Scope(Target(environment_id, instance_id),
Compatibility(release_id, configuration_digest, profile_digest))`. The profile
digest is the exact **resolved** profile, not a template or infrastructure digest.
The candidate cannot choose the compatibility binding. The adapter resolves
the following records from trusted state, without using candidate membership,
references, or the backup proposal as authority.

| Input | Exact contents and authority |
| --- | --- |
| `CutDeclaration` | Read by the full target and cut ID. Bind purpose, timestamp, evidence reference and, for retained data only, exact attempt and epoch. |
| Administrator `Deployment` | Proof binds the cut key and full deployment record. The record names the exact `Scope`, all deployed `ModuleEnrollment(module_id, declaration_authority)` pairs, shared `Coverage`, applicable `management_ids`, authorized `deputy` or null, and `KeyBindings`. Use authenticated deployment observations, environment configuration and the independently enumerated resolved-profile inventory. Include observed deployed instances and every needed out-of-cluster dependency, including inherited/global services. No match by name or environment alias. |
| Owner `ModuleDeclaration` | Proof binds the exact Scope and declaration, retrieved independently by module ID from that module's enrolled declaration authority. Include `module_id`, explicit `stateless` and complete owner `Coverage`. A stateless declaration has no internal state but can have external providers. An empty lifecycle list, another owner's declaration and EventStore stream history do not establish another module's coverage, integrity or erasure. |
| Candidate `Submission` | Exact `scope`, `module_ids`, flattened shared and owner `coverage`, and `keys`. There are no candidate proof references, success flags, position values or proposed backup artifact chains. Submission collections are sets by the defined identities, not order. Missing, extra, duplicate or contradictory members refuse validation. |

`Coverage` lists `Asset`, hook `PositionDescriptor`, `Backup` and `Fence` records.
Every module independently enumerates its authoritative databases, files and
configuration, rebuildable state, live state, and external providers. Module kinds
are `database`, `file`, `configuration`, `rebuild-state`, `live-state` and
`external-provider`. The last kind includes the module's actual third-party
dependencies and their recovery responsibility, not just provider names from a
catalog. Use the actual asset class for each scope. An owner classifies and
proves viability of rebuildable state and names its usable source and rebuild
procedure. An explicit stateless owner still supplies integrity and erasure
evidence, including owner-verified non-applicability where appropriate.

## Exact membership and positions

- `Asset(asset_id, kind, instance_scope, owner, recovery_class, position_id?,
  management_id?)` names one exact state or dependency boundary. Asset IDs and
  kind/scope pairs are globally unique. An inventory scope identifies a deployed
  state location or logical boundary. It is not an at-cut position. A provider
  with multiple consumers can have separate proven consumer scopes, each tied
  to the exact observed dependency. Only management rows use `management_id`.
- Assets classify as `authoritative-restore`, `rebuild-only` or
  `live-authority-only`. The corresponding positive evidence shows restoration
  of retained state in isolation, safe reconstruction from usable sources or
  independent survival when the failed capacity is unavailable. Neither a
  successful backup nor a plans-only reference is any of those results.
- Positions retain the hook's descriptor shape and uniqueness (ID and typed
  scope), all three classes, and the owner-specific EventStore and Memories
  positions. Only the matching enrolled owner declarations supply those two
  built-in positions, never shared coverage. Where an asset references a descriptor, it must share the asset's
  owner and class. Every descriptor has a corresponding asset. Several assets
  can contribute to one position and an asset can have no position of its own.
  The recorder still validates exact opaque values and relation to cut.
- `Backup(unit, primary_ids, incidental_ids)` names an enrolled recorder `Unit`
  and exact captured assets. It has at least one primary member. All primary
  members have its owner and single non-live class. All authoritative assets
  belong to primary coverage. The unit's nonempty position set is exactly the
  set referenced by its primary members. Incidental members are disjoint from
  primary, are rebuild-only and require the captured state's owner to prove
  discard for the exact restore protocol. This does not replace the unit
  owner's recovery evidence. Incidental members provide no coverage or positions.
  Captured live state is never acceptable. The unit identifies an owner-approved
  native or allowlisted file-and-metadata protocol and an independently enrolled
  custodian. The owner identifies the responsible module. The custodian
  identifies a distinct verification authority. One person may operate both
  roles under the [single-operator rules](#single-operator-backup-custody).
- `Fence(authority_id, asset_id, owner, procedure_ref)` assigns each live-only
  asset exactly one surviving authority, named fence-and-reissue owner and
  procedure. Authority IDs are unique. The named owner is the party that can
  prove the old authority cannot resume and that replacements can be issued
  without rewinding authority. An asset may have a recovery owner different
  from its fence owner. A surviving authority has no backup membership.
- `KeyBindings(unit_id, key_reference_authority, tombstone_mirror_id,
  tombstone_authority)` binds the designated tenant-key backup unit and the
  distinct key-lineage and surviving tombstone authorities. The unit's primary
  coverage must be from the tenant-key store scope, and no other unit may
  capture that scope. The mirror ID must name
  an enrolled surviving mirror whose owner is the named tombstone authority.
  These identities do not replace the recorder's current lineage, exact backup
  coverage and strong tombstone reads.

## Single-operator backup custody

When one person runs both backup and recovery verification, the enrolled
Administrator must include each affected unit in the authenticated
`Deployment.single_operator_custody` tuple. Only the deployment authority
selects these units. The submission and backup proposal cannot select or
remove them. The default empty tuple preserves the existing independent
custody requirements.

Each `SingleOperatorCustody(unit_id, operator, writer, writer_credential_ref,
reader_credential_ref)` binds one known unit once. The operator is the
enrolled Administrator. The writer and the unit's `custodian` are separate
technical identities, both distinct from that operator. Use opaque non-secret
references to different credentials. Across these bindings no writer identity
or writer credential may double as a reader identity or reader credential.

For example, one person can run the Keycloak database backup with a dedicated
writer and verify it with a separate read-only recovery account. The provider
must establish the actual effective grants and credential separation, including
aliases, delegated roles and fallback access. The reader can fetch the exact
off-site versions and use the independent decrypt path. It cannot assume the
writer, modify or delete backups, or change retention. The writer cannot act
as the verifier. Neither account can bypass immutable retention. Keep the
restore destination's write access separate from backup storage and production.

Require the custody enrollment proof below and the recorder's
[exact restore evidence](recovery-point-v1.md#single-operator-restore-evidence).
A person's signature alone cannot establish these controls. This arrangement
does not change management deputy, release review or fencing requirements.

## Shared baseline and per-instance expansion

Every deployment census must include the baseline kinds below. Enumerate
**every** actual instance, not one representative of each kind. For example,
ordinary OpenBao instances and tenant-key custody stores use distinct scopes.
If an OpenBao instance hosts tenant keys, inventory it as a tenant-key store,
not a second alias for an ordinary instance. Excluding a KV path from a
whole-instance snapshot does not make the two scopes independent. An asset
of kind `backup-store`, `custody-store`, `tombstone-mirror`, `registry`,
`record-store` or `event-export-sink` must be live-authority-only, with
survival and fence/reissue proof. Additional dependent providers, such as
DNS, network access, storage, ingress, monitoring and platform credentials, are
enumerated at their actual scope as `environment-dependency`. Include
owner-declared external providers in the owner declarations, not as a substitute
for the Administrator's independent environment enumeration.

| Required kinds | Scope and evidence to enroll |
| --- | --- |
| `keycloak-db`, `keycloak-export`, `event-export-sink` | Actual Keycloak database and off-primary event capture/export mechanism, and each required durable sink. Prove isolated DB recovery or survival, export continuity or recovery, and independent sink survival. The recorder separately requires a ratified lag limit and a verified frontier at its cut. |
| `openbao`, `tenant-key-store` | All environment OpenBao dependencies, including the separately scoped tenant-key store. Prove exact backend and recovery boundary for each. Tenant-key backup is required. Document independent access and role separation. |
| `access-configuration`, `revocation-lineage` | Target access/admission definitions, private operations authority and independent current revocation source. For production prove authorized production access, staging-only denial and recovery that cannot restore revoked authority. |
| `release-records`, `recovery-records`, `record-store`, `registry` | Exact retained releases, recovery records, and the independently surviving stores or registries they depend on. Prove integrity, access to the actual retained versions, and coverage when the primary is lost. |
| `backup-store`, `custody-store`, `tombstone-mirror` | Every required surviving backup and custody store and tombstone mirror. Prove accessibility independent of failed capacity, exact immutable readback and authority continuity as applicable. Keep ciphertext and custody access separate. |

For every independently selected management deployment, the following kinds
are mandatory. Expand each kind to its exact actual instances and endpoint or
data boundaries. Do not use any of the four restoration scopes or their proofs
to represent another. In particular, a Rancher backup operator archive is not
a copy of the complete management cluster, workload data or downstream
external etcd. A backup unit cannot combine these distinct management data
scopes even when owner and class match.

| Management kind | Separate scoped evidence |
| --- | --- |
| `rancher-app` | Required Rancher application resources and configuration. Verify off-node read/decrypt, coverage and isolated restore without live manager or downstream coupling. |
| `management-cluster-native` | Actual selected management datastore, OS, configuration and native recovery inputs. Restore and verify them under their native mechanism. Do not assume the management datastore is etcd. |
| `workload-native-data` | Native workload-cluster business data and storage, backed and independently restored. |
| `downstream-external-etcd` | The downstream workload cluster's separately captured external etcd under its own qualified native restore, isolation and integrity proof. |
| `management-backup-decrypt` | Separate surviving custody for backup encryption configuration and decryption keys. Retain only references, with independent read/decrypt evidence. |
| `management-tls`, `management-registration` | Separate surviving CA/TLS and manager/agent registration authorities. Prove stale authority is denied and approved replacements can be issued under current verified access and revocation lineage. |
| `management-direct-native-access`, `workload-direct-native-access` | Independently usable native API access to each cluster with Rancher/agents unavailable. A manager, registration session or Rancher proxy is no substitute. |

Each management custody row is live-authority-only. Require scope-specific
survival and fence/reissue proof and separate independently usable custody
proofs for the Administrator and an explicitly authorized distinct deputy.
Prove authority, recovery path, and independence from the primary capacity and
from each other's access both before and after the restore boundary. A named
deputy, shared copy or dated recovered credential alone is not proof. Management
asset scopes must be distinct. Every management recovery, fence/reissue and
custody proof must have a distinct immutable reference across all scopes and
proof kinds. If management is absent, do not invent instance IDs or qualify an
installation from a plan.

## Evidence lookup and recorder handoff

The adapter verifies signatures, identity enrollment, current authority,
applicability and exact immutable evidence before returning a `Proof`. The
checker rejects an unavailable result, the wrong issuer, or any mismatch in
its typed subject. It emits only stable refusal codes. Resolve each named
proof by Scope, kind and tuple of subject IDs, independently of the submission.

| Evidence kind | Selector and subject under that Scope | Expected authority |
| --- | --- | --- |
| `integrity`, `erasure` | Module ID, exact owner declaration. Check owner integrity invariants, erasure lineage and how revoked or erased state stays excluded on recovery. | Enrolled declaring owner |
| `restore`, `rebuild`, `survival` | Asset ID, `AssetRecovery` carrying the exact asset and all primary backup units (if any). | Asset's named recovery owner |
| `single-operator-custody` | Unit ID, exact `(CutDeclaration, Backup, SingleOperatorCustody)` and verified separation of effective access for this scope. | Unit's enrolled custodian |
| `fence-reissue` | Authority ID, exact asset and `Fence`, including procedure identity and scoped stale-authority denial and replacement proof. | Named fence-and-reissue owner |
| `custody-administrator`, `custody-deputy` | Management authority ID, `Custody(asset, fence, role, holder)`. Resolve separately for each scope and custodian. | Enrolled Administrator or the independently authorized deputy |
| `discard` | Unit ID and incidental asset ID, exact `Backup` and asset. Reject any restore that could re-admit the captured rebuild state. | Captured rebuild state's owner |

The Administrator's exact `Projection` proof binds the full trusted
`CutDeclaration`, the normalized verified submission, and the sorted
`EvidenceLink(kind, subject_ids, evidence_ref)` list for deployment, owner
declarations and every verified proof. Normalize module IDs, assets, descriptors,
backups and fences in ascending order by their respective IDs. Sort each
backup's position, primary and incidental IDs, and order evidence links by
`(kind, subject_ids)`. Retrieve the projection proof by the same cut key.
Its immutable reference becomes `Inventory.evidence_ref`. The only data
passed to `CutAuthority.inventory` are that reference, the trusted declaration
and compatibility, typed descriptors, homogeneous units, verified single-operator
bindings and the separate key and tombstone bindings. No census, custody
material, or extra fields enter the
[point wire format](recovery-point-v1.md). Resolve positions, artifacts and
current key/tombstone authority in their existing point-recorder gates. See the
[conformance commands](../../eng/recovery-contract/README.md#recovery-inventory-intake).

## Current production handoff — unqualified

The repository has preparation inputs, not an accepted production census.
Before publishing a production `Inventory` for any cut, hand off the following
exact, non-secret evidence to its independently enrolled authority. Until these
answers exist and verify, do not yield an inventory for the recorder.

| Responsible role | What is missing and what closes it |
| --- | --- |
| Administrator and release operations | Supply the authenticated exact deployed module roster, environment and instance, release, configuration and resolved profile, and independently enumerate all shared/dependency instances, their scopes and named owners. The [profile precedent](hosted-profile-binding-v2.md) describes independent actual-instance coverage, not an enrolled production record. |
| Each deployed module owner | Supply signed complete state and external-dependency membership, explicit statelessness where applicable, the owner integrity and erasure declarations/proofs, backed/restored or rebuild/live proof and fence capabilities as applicable. [Generated composition declarations](../../src/Hexalith.Platform.Composition/Declarations/) have empty lifecycle inventories for EventStore, Memories, Parties, Projects and McpCli. Tenants, Folders and Conversations describe rebuild state only. The snapshots supply no qualified recovery or fence hooks and are not evidence of what is deployed. |
| Keycloak and production access owners | Bind the DB and export/sink, test current production access and staging-only denial, and prove survival or isolated recovery and current signed revocation continuity. The cut recorder still needs a ratified lag policy and durable frontier; the [measurement proposal](../implementation/identity-event-capture-lag-measurement-proposal.md) is not that evidence. |
| Backup and key-custody owners with Administrator operations | Enroll the actual OpenBao instances, state and snapshot separation, off-site backup/custody locations and access, exact tenant-key unit and distinct current tombstone authority. Prove independent recovery and non-resurrection, then hand the separately scoped chain and custody inputs to stories 8.5 and 8.6. The [staging missing-inputs ledger](../../eng/staging-secrets/MISSING-INPUTS.md) is preparation and does not establish production scope or custody. |
| Administrator and authorized recovery deputy | Enroll actual surviving registry/record, backup, recovery and custody dependencies. Publish scoped proof and one owner and procedure per authority. If management recovery is included, supply each distinct Rancher/native/etcd proof and independently usable primary/deputy custody, native access and stale-authority denial. [Rancher 4.28](../../eng/cluster-management/RANCHER.md) is held, no deputy is authorized in that record, and historical recovered-client or archive readback does not establish current management restore, custody or authority. |

This handoff is not chain qualification, key provisioning, point verification,
a recovery drill, or G2. Synthetic tests qualify only the intake's conformance
behavior. Leave production ingress and the promotion stop unchanged.
