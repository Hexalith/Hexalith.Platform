"""Recovery-point recorder and authority-bound guards, with no live adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import re
from typing import BinaryIO, Callable, ContextManager, Generic, Protocol, TypeVar

from validate import (
    DESCRIPTOR, VERSION as HOOK_VERSION, Refusal, positions, require, schema_validator, timestamp,
)

VERSION = "1.0.0"
RETAINED_DATA = "retained-data"
PERIODIC = "periodic"
STAGING_PREWRITE = "staging-prewrite"

T = TypeVar("T")
V = TypeVar("V")
_ID = re.compile(r"[a-z0-9][a-z0-9._:-]{0,127}")
_DIGEST = re.compile(r"sha256:[a-f0-9]{64}")


@dataclass(frozen=True)
class Target:
    environment_id: str
    instance_id: str


@dataclass(frozen=True)
class CutKey:
    target: Target
    cut_id: str


@dataclass(frozen=True)
class AttemptKey:
    target: Target
    attempt_id: str
    epoch: int


@dataclass(frozen=True)
class CutDeclaration:
    key: CutKey
    purpose: str
    cut_at: str
    attempt: AttemptKey | None
    evidence_ref: str


@dataclass(frozen=True)
class PositionDescriptor:
    positionId: str
    ownerModule: str
    scope: str
    kind: str
    recoveryClass: str
    encoding: str


@dataclass(frozen=True)
class Position(PositionDescriptor):
    value: str
    relationToCut: str


@dataclass(frozen=True)
class Compatibility:
    release_id: str
    configuration_digest: str
    profile_digest: str


@dataclass(frozen=True)
class Unit:
    unit_id: str
    owner: str
    recovery_class: str
    position_ids: tuple[str, ...]
    backup_kind: str
    protocol: str
    custodian: str


@dataclass(frozen=True)
class SingleOperatorCustody:
    """Enrolled operator and opaque access references. Unit.custodian is the reader."""
    unit_id: str
    operator: str
    writer: str
    writer_credential_ref: str
    reader_credential_ref: str


@dataclass(frozen=True)
class RestoreChecks:
    read_only_access_ref: str
    immutable_retention_ref: str
    isolated_restore_ref: str


@dataclass(frozen=True)
class Inventory:
    declaration: CutDeclaration
    compatibility: Compatibility
    positions: tuple[PositionDescriptor, ...]
    units: tuple[Unit, ...]
    key_unit_id: str
    key_reference_authority: str
    tombstone_authority: str
    evidence_ref: str
    single_operator_custody: tuple[SingleOperatorCustody, ...] = ()


@dataclass(frozen=True)
class ObjectVersion:
    store_id: str
    object_id: str
    version_id: str


@dataclass(frozen=True)
class Artifact:
    version: ObjectVersion
    sha256: str


@dataclass(frozen=True)
class Chain:
    unit_id: str
    artifacts: tuple[Artifact, ...]


@dataclass(frozen=True)
class Proposal:
    key: CutKey
    positions: tuple[Position, ...]
    chains: tuple[Chain, ...]


@dataclass(frozen=True)
class CutView:
    declaration: CutDeclaration
    compatibility: Compatibility
    positions: tuple[Position, ...]


@dataclass(frozen=True)
class UnitView:
    cut: CutView
    unit: Unit
    chain: Chain


@dataclass(frozen=True)
class Proof(Generic[T]):
    subject: T
    authority: str
    evidence_ref: str


Observation = tuple[Proof[tuple[T, V]], V]


@dataclass(frozen=True)
class MemoriesPopulation:
    population_id: str
    sequence_position_id: str


@dataclass(frozen=True)
class Generation:
    tenant_id: str
    generation_id: str
    lineage_id: str


@dataclass(frozen=True)
class Erasure:
    generation: Generation
    tombstone_ref: str


@dataclass(frozen=True)
class KeyEvidence:
    unit_id: str
    references_authority: str
    references_ref: str
    backup_ref: str
    tombstone_authority: str
    tombstone_snapshot_ref: str
    covered: tuple[Generation, ...]
    erased: tuple[Erasure, ...]


@dataclass(frozen=True)
class LagPolicy:
    target: Target
    policy_ref: str
    max_lag_ms: int


@dataclass(frozen=True)
class ExportFrontier:
    policy_ref: str
    frontier_ref: str
    lag_ms: int


@dataclass(frozen=True)
class UnitEvidence:
    unit: Unit
    chain: Chain
    lineage_ref: str
    decrypt_ref: str


@dataclass(frozen=True)
class PointRecord:
    cut: CutView
    inventory_ref: str
    position_refs: tuple[tuple[str, str], ...]
    units: tuple[UnitEvidence, ...]
    memories: MemoriesPopulation
    memories_ref: str
    keys: KeyEvidence
    keycloak_policy: LagPolicy
    keycloak_frontier: ExportFrontier
    keycloak_ref: str
    verified_at: str

    def bytes(self) -> bytes:
        record = asdict(self)
        # Reuse the hook cut shape without changing the hook wire contract.
        positions = record["cut"].pop("positions")
        record["cut"], record["declaration"], record["compatibility"] = (
            {"cutId": self.cut.declaration.key.cut_id, "positions": positions},
            record["cut"]["declaration"], record["cut"]["compatibility"],
        )
        record["contractVersion"] = VERSION
        record["recoveryHookVersion"] = HOOK_VERSION
        return _canonical(record)


@dataclass(frozen=True)
class PointRef:
    key: CutKey
    version: ObjectVersion
    sha256: str


@dataclass(frozen=True)
class StoredPoint:
    ref: PointRef
    payload: bytes
    dependencies: frozenset[ObjectVersion]
    published_at: str
    read_at: str


class CutAuthority(Protocol):
    def declaration(self, key: CutKey) -> CutDeclaration | None: ...
    def inventory(self, key: CutKey) -> Inventory | None:
        """Resolve the independently verified recovery-inventory projection for this exact cut."""

    def position(self, cut: CutView, position: Position) -> Proof[tuple[CutView, Position]] | None: ...
    def memories(self, cut: CutView) -> Observation[CutView, MemoriesPopulation] | None: ...
    def key_references(self, cut: CutView) -> Observation[CutView, tuple[Generation, ...]] | None: ...
    def current_erasures(self, cut: CutView) -> Observation[CutView, tuple[Erasure, ...]] | None: ...
    def lag_policy(self, target: Target) -> LagPolicy | None: ...
    def export_frontier(self, cut: CutView, policy: LagPolicy
                        ) -> Observation[tuple[CutView, LagPolicy], ExportFrontier] | None: ...
    def now(self) -> str: ...


class ArtifactAuthority(Protocol):
    def lineage(self, unit: UnitView) -> Proof[UnitView] | None: ...
    def open_exact(self, version: ObjectVersion) -> ContextManager[BinaryIO]: ...


class IndependentCustody(Protocol):
    def test_decrypt(self, unit: UnitView) -> Proof[UnitView] | None: ...
    def backup_coverage(self, unit: UnitView) -> Observation[UnitView, tuple[Generation, ...]] | None: ...
    def verified_restore(self, unit: UnitView, binding: SingleOperatorCustody, decrypt_ref: str
                         ) -> Observation[tuple[UnitView, SingleOperatorCustody, str], RestoreChecks] | None:
        """Resolve the retained access, retention and restore checks for this exact chain."""


class PointStore(Protocol):
    def publish(self, key: CutKey, payload: bytes, dependencies: frozenset[ObjectVersion]) -> PointRef | None:
        """Create only off site and register dependencies. After a lost ack,
        strongly confirm the original key, bytes and dependency set at the
        registered immutable version before returning its reference, or refuse.
        """

    def read_exact(self, ref: PointRef) -> StoredPoint | None:
        """Strong read of the exact registered version from the trusted writer.
        Resolve readback uncertainty on the same reference or refuse. Do not recut.
        """


@dataclass(frozen=True)
class AttemptState:
    key: AttemptKey
    revision: str
    acquired_at: str
    first_mutation_at: str | None
    approval_ref: str
    restore_compatibility: Compatibility


@dataclass(frozen=True)
class FirstMutationCommit(Generic[T]):
    attempt: AttemptKey
    point: PointRef
    committed_at: str
    result: T


class AttemptLease(Protocol):
    def current(self) -> AttemptState | None:
        """Read the exact approved retained-data production holder and its admitted restore binding."""

    def commit_first_mutation(self, expected: AttemptState, point: PointRef, confirmed_at: str,
                              mutation: Callable[[], T]) -> FirstMutationCommit[T] | None:
        """Conditionally pin this point and commit/fence the first effect against live authority."""


class Executor(Protocol):
    def serialize(self, attempt: AttemptKey) -> ContextManager[AttemptLease]:
        """Serialize this execution with attempt, epoch, and first-effect changes."""


def _call(code, operation, *args):
    """External exceptions may contain credentials, paths, or untrusted values."""
    try:
        return operation(*args)
    except Exception:
        raise Refusal(code) from None


def _ref(value):
    require(type(value) is str and _ID.fullmatch(value) is not None, "invalid-reference")


def _version(version):
    require(isinstance(version, ObjectVersion), "invalid-reference")
    for value in (version.store_id, version.object_id, version.version_id):
        _ref(value)


def _digest(value):
    require(type(value) is str and _DIGEST.fullmatch(value) is not None, "invalid-digest")


def _sha256(payload):
    return "sha256:" + hashlib.sha256(payload).hexdigest()


def _canonical(record):
    return json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
                      allow_nan=False).encode("ascii")


def _time(value):
    # The hook helper preserves fractional precision. Refuse non-RFC3339 offsets
    # rather than normalizing them as datetime.fromisoformat can do.
    require(type(value) is str and re.fullmatch(
        r"[0-9]{4}-[0-9]{2}-[0-9]{2}[Tt][0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?"
        r"(?:[Zz]|[+-](?:[01][0-9]|2[0-3]):[0-5][0-9])", value) is not None,
        "invalid-timestamp")
    return timestamp(value)


def _attempt_key(key):
    require(type(key) is AttemptKey and type(key.target) is Target
            and key.target.environment_id == "production", "attempt-binding-mismatch")
    _ref(key.target.environment_id)
    _ref(key.target.instance_id)
    _ref(key.attempt_id)
    require(type(key.epoch) is int and key.epoch > 0, "attempt-binding-mismatch")


def _compatibility(binding):
    require(type(binding) is Compatibility, "invalid-compatibility")
    for value in (binding.release_id, binding.configuration_digest, binding.profile_digest):
        _digest(value)


def _point_ref(ref):
    require(isinstance(ref, PointRef) and isinstance(ref.key, CutKey) and isinstance(ref.key.target, Target),
            "point-unavailable")
    _ref(ref.key.cut_id)
    _ref(ref.key.target.environment_id)
    _ref(ref.key.target.instance_id)
    _version(ref.version)
    _digest(ref.sha256)


def _proof(proof, subject, code, authority=None):
    require(isinstance(proof, Proof) and proof.subject == subject
            and (authority is None or proof.authority == authority), code)
    _ref(proof.authority)
    _ref(proof.evidence_ref)
    return proof.evidence_ref


def _attested(result, subject, code, authority=None):
    require(isinstance(result, tuple) and len(result) == 2, code)
    proof, evidence = result
    return _proof(proof, (subject, evidence), code, authority), evidence


def _unique(items, key, code):
    result = {}
    for item in items:
        identity = key(item)
        require(identity not in result, code)
        result[identity] = item
    return result


def _single_operator_bindings(bindings, units):
    code = "invalid-single-operator-custody"
    require(type(bindings) is tuple, code)
    operators, writers, readers = set(), set(), set()
    writer_credentials, reader_credentials = set(), set()
    for binding in bindings:
        require(type(binding) is SingleOperatorCustody, code)
        for value in (binding.unit_id, binding.operator, binding.writer,
                      binding.writer_credential_ref, binding.reader_credential_ref):
            _ref(value)
        require(binding.unit_id in units, code)
        operators.add(binding.operator)
        writers.add(binding.writer)
        readers.add(units[binding.unit_id].custodian)
        writer_credentials.add(binding.writer_credential_ref)
        reader_credentials.add(binding.reader_credential_ref)
    require(len(operators) <= 1 and operators.isdisjoint(writers | readers)
            and writers.isdisjoint(readers) and writer_credentials.isdisjoint(reader_credentials),
            "custody-not-independent")
    return _unique(bindings, lambda b: b.unit_id, code)


def _generation(generation):
    require(type(generation) is Generation, "invalid-key-coverage")
    _ref(generation.tenant_id)
    _ref(generation.generation_id)
    _ref(generation.lineage_id)
    return generation.tenant_id, generation.generation_id


def _exact_read(store, ref, expected=None):
    _point_ref(ref)
    stored = _call("point-unavailable", store.read_exact, ref)
    if expected is None:
        require(stored is not None, "point-unavailable")
    require(isinstance(stored, StoredPoint) and stored.ref == ref
            and type(stored.payload) is bytes and _sha256(stored.payload) == ref.sha256
            and (expected is None or stored.payload == expected), "point-unconfirmed")
    declaration, compatibility, verified_at, dependencies = _read_binding(stored.payload, ref.key)
    require(stored.dependencies == dependencies and ref.version not in dependencies, "point-unconfirmed")
    require(_time(declaration.cut_at) <= _time(verified_at) <= _time(stored.published_at)
            <= _time(stored.read_at), "invalid-point-timeline")
    return declaration, compatibility, stored.read_at


def _read_binding(payload, key):
    # The authenticated store reads only immutable records created by the verified
    # writer. This decodes the executor binding, not historical owner evidence.
    try:
        record = json.loads(payload)
        require(record.keys() == {
            "contractVersion", "recoveryHookVersion", "cut", "declaration", "compatibility",
            "inventory_ref", "position_refs", "units", "memories", "memories_ref", "keys",
            "keycloak_policy", "keycloak_frontier", "keycloak_ref", "verified_at",
        } and record["contractVersion"] == VERSION and record["recoveryHookVersion"] == HOOK_VERSION
            and _canonical(record) == payload, "point-unconfirmed")
        cut = record["declaration"]
        attempt = cut["attempt"]
        declaration = CutDeclaration(
            CutKey(Target(**cut["key"]["target"]), cut["key"]["cut_id"]),
            cut["purpose"], cut["cut_at"],
            AttemptKey(Target(**attempt["target"]), attempt["attempt_id"], attempt["epoch"])
            if attempt is not None else None, cut["evidence_ref"],
        )
        compatibility = Compatibility(**record["compatibility"])
        require(asdict(declaration) == cut and declaration.key == key
                and record["cut"]["cutId"] == key.cut_id, "point-unconfirmed")
        _ref(declaration.evidence_ref)
        _compatibility(compatibility)
        dependencies = frozenset(ObjectVersion(**artifact["version"])
                                 for unit in record["units"] for artifact in unit["chain"]["artifacts"])
        require(dependencies, "point-unconfirmed")
        for version in dependencies:
            _version(version)
        return declaration, compatibility, record["verified_at"], dependencies
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise Refusal("point-unconfirmed") from None


def _attempt_state(lease, key):
    state = _call("attempt-authority-unavailable", lease.current)
    require(isinstance(state, AttemptState) and state.key == key, "attempt-binding-mismatch")
    require(state.first_mutation_at is None, "attempt-already-mutated")
    _attempt_key(state.key)
    _ref(state.revision)
    _ref(state.approval_ref)
    _time(state.acquired_at)
    _compatibility(state.restore_compatibility)
    return state


def _bind_attempt(declaration, compatibility, state):
    require(declaration.purpose == RETAINED_DATA and declaration.attempt == state.key
            and declaration.key.target == state.key.target, "attempt-binding-mismatch")
    _attempt_key(declaration.attempt)
    require(_time(state.acquired_at) < _time(declaration.cut_at), "point-not-post-lock")
    require(compatibility == state.restore_compatibility, "attempt-restore-mismatch")


class Recorder:
    def __init__(self, cuts: CutAuthority, artifacts: ArtifactAuthority, custody: IndependentCustody,
                 store: PointStore):
        self._cuts = cuts
        self._artifacts = artifacts
        self._custody = custody
        self._store = store

    def record(self, proposal: Proposal) -> PointRef:
        """Record a periodic or staging pre-write point, never an attempt-bound point."""
        try:
            return self._record(proposal, None)
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
            raise Refusal("invalid-point-input") from None

    def record_for_attempt(self, proposal: Proposal, key: AttemptKey, executor: Executor) -> PointRef:
        """Verify and confirm one new post-lock point within the executor's serialization."""
        _attempt_key(key)
        try:
            with executor.serialize(key) as lease:
                state = _attempt_state(lease, key)
                ref = self._record(proposal, state)
                require(_attempt_state(lease, key) == state, "attempt-authority-changed")
                return ref
        except Refusal:
            raise
        except Exception:
            raise Refusal("attempt-authority-unavailable") from None

    def _record(self, proposal, state):
        record = self._verify(proposal, state)
        payload = record.bytes()
        dependencies = frozenset(a.version for unit in record.units for a in unit.chain.artifacts)
        ref = _call("point-publication-unconfirmed", self._store.publish, proposal.key, payload, dependencies)
        require(isinstance(ref, PointRef), "point-publication-unconfirmed")
        _point_ref(ref)
        require(ref.key == proposal.key and ref.sha256 == _sha256(payload)
                and ref.version not in dependencies, "point-publication-unconfirmed")
        _exact_read(self._store, ref, payload)
        return ref

    def _verify(self, proposal, state):
        require(type(proposal) is Proposal and type(proposal.key) is CutKey
                and type(proposal.key.target) is Target and type(proposal.positions) is tuple
                and all(type(p) is Position for p in proposal.positions) and type(proposal.chains) is tuple
                and all(type(c) is Chain and type(c.artifacts) is tuple
                        and all(type(a) is Artifact and type(a.version) is ObjectVersion for a in c.artifacts)
                        for c in proposal.chains), "invalid-point-input")
        key = proposal.key
        _ref(key.cut_id)
        _ref(key.target.environment_id)
        _ref(key.target.instance_id)
        declaration = _call("cut-authority-unavailable", self._cuts.declaration, key)
        inventory = _call("inventory-unavailable", self._cuts.inventory, key)
        # PointRecord recursively serializes only closed record types and fields.
        require(type(declaration) is CutDeclaration and type(declaration.key) is CutKey
                and type(declaration.key.target) is Target and type(declaration.purpose) is str
                and declaration.key == key, "cut-unproven")
        _ref(declaration.key.cut_id)
        _ref(declaration.key.target.environment_id)
        _ref(declaration.key.target.instance_id)
        require(type(inventory) is Inventory and inventory.declaration == declaration,
                "inventory-binding-mismatch")
        _ref(declaration.evidence_ref)
        _ref(inventory.evidence_ref)
        _time(declaration.cut_at)
        _compatibility(inventory.compatibility)
        if state is None:
            require(declaration.purpose in (PERIODIC, STAGING_PREWRITE) and declaration.attempt is None,
                    "attempt-binding-required")
            require(declaration.purpose != STAGING_PREWRITE or key.target.environment_id == "staging",
                    "cut-purpose-mismatch")
        else:
            _bind_attempt(declaration, inventory.compatibility, state)
        cut, position_refs = self._positions(proposal, inventory, declaration)
        unit_evidence, key_unit = self._units(proposal, inventory, cut)
        memories_ref, memories = _attested(_call("memories-unproven", self._cuts.memories, cut), cut,
                                          "memories-unproven", "memories")
        require(type(memories) is MemoriesPopulation and type(memories.sequence_position_id) is str
                and any(p.kind == "memories-register-sequence" and p.positionId == memories.sequence_position_id
                        for p in cut.positions), "memories-unproven")
        _ref(memories.population_id)
        policy = _call("lag-policy-unavailable", self._cuts.lag_policy, key.target)
        require(type(policy) is LagPolicy and type(policy.target) is Target and policy.target == key.target
                and type(policy.max_lag_ms) is int and policy.max_lag_ms >= 0, "lag-policy-unavailable")
        _ref(policy.target.environment_id)
        _ref(policy.target.instance_id)
        _ref(policy.policy_ref)
        export_ref, frontier = _attested(
            _call("export-unproven", self._cuts.export_frontier, cut, policy), (cut, policy),
            "export-unproven", "keycloak")
        require(type(frontier) is ExportFrontier and type(frontier.policy_ref) is str
                and frontier.policy_ref == policy.policy_ref
                and type(frontier.lag_ms) is int and frontier.lag_ms >= 0, "export-unproven")
        _ref(frontier.frontier_ref)
        require(frontier.lag_ms <= policy.max_lag_ms, "export-lag-exceeded")
        keys = self._keys(cut, key_unit, inventory)
        verified_at = _call("clock-unavailable", self._cuts.now)
        require(_time(declaration.cut_at) <= _time(verified_at), "invalid-point-timeline")
        return PointRecord(cut, inventory.evidence_ref, position_refs, unit_evidence, memories,
                           memories_ref, keys, policy, frontier, export_ref, verified_at)

    def _positions(self, proposal, inventory, declaration):
        shape = schema_validator().evolve(schema={"$ref": "#/$defs/cut"})
        require(all(type(getattr(item, name)) is str for item in proposal.positions
                    for name in (*DESCRIPTOR, "value", "relationToCut")), "invalid-cut")
        wire = {"cutId": proposal.key.cut_id, "positions": [asdict(item) for item in proposal.positions]}
        require(shape.is_valid(wire), "invalid-cut")
        observed = positions(wire["positions"])
        descriptors = _unique(inventory.positions, lambda p: p.positionId, "duplicate-inventory-position")
        require({key: PositionDescriptor(**{k: p[k] for k in DESCRIPTOR}) for key, p in observed.items()}
                == descriptors, "position-inventory-mismatch")
        cut = CutView(declaration, inventory.compatibility,
                      tuple(sorted(proposal.positions, key=lambda p: p.positionId)))
        refs = tuple((p.positionId, _proof(
            _call("position-unproven", self._cuts.position, cut, p), (cut, p), "position-unproven", p.ownerModule))
                     for p in cut.positions)
        return cut, refs

    def _units(self, proposal, inventory, cut):
        for chain in proposal.chains:
            _ref(chain.unit_id)
        chains = _unique(proposal.chains, lambda c: c.unit_id, "duplicate-chain")
        require(type(inventory.units) is tuple and all(type(unit) is Unit for unit in inventory.units),
                "unit-inventory-mismatch")
        units = _unique(inventory.units, lambda u: u.unit_id, "duplicate-inventory-unit")
        require(chains.keys() == units.keys() and inventory.key_unit_id in units, "unit-inventory-mismatch")
        by_position = {p.positionId: p for p in cut.positions}
        assigned = set()
        for unit in units.values():
            for value in (unit.unit_id, unit.owner, unit.protocol, unit.custodian):
                _ref(value)
            require(type(unit.backup_kind) is str and unit.backup_kind in ("native", "allowlisted-file-metadata"),
                    "backup-kind-refused")
            require(unit.custodian != unit.owner, "custody-not-independent")
            require(type(unit.recovery_class) is str and type(unit.position_ids) is tuple
                    and unit.position_ids and len(set(unit.position_ids)) == len(unit.position_ids)
                    and all(type(pid) is str and pid in by_position and by_position[pid].ownerModule == unit.owner
                            and by_position[pid].recoveryClass == unit.recovery_class
                            for pid in unit.position_ids), "unit-position-mismatch")
            assigned.update(unit.position_ids)
        require(all(p.positionId in assigned for p in cut.positions if p.recoveryClass == "authoritative-restore")
                and units[inventory.key_unit_id].recovery_class == "authoritative-restore",
                "unit-position-mismatch")
        bindings = _single_operator_bindings(inventory.single_operator_custody, units)
        evidence = []
        verified = {}
        for unit_id, unit in sorted(units.items()):
            chain = chains[unit_id]
            require(chain.artifacts, "empty-chain")
            versions = _unique(chain.artifacts, lambda a: a.version, "duplicate-artifact-version")
            view = UnitView(cut, unit, chain)
            lineage = _proof(_call("chain-unproven", self._artifacts.lineage, view), view,
                             "chain-unproven", unit.owner)
            for version, artifact in versions.items():
                _version(version)
                _digest(artifact.sha256)
                if version not in verified:
                    verified[version] = self._checksum(version)
                require(verified[version] == artifact.sha256, "artifact-checksum-mismatch")
            decrypt = _proof(_call("decrypt-unproven", self._custody.test_decrypt, view), view,
                             "decrypt-unproven", unit.custodian)
            if unit_id in bindings:
                decrypt = self._verified_restore(view, bindings[unit_id], lineage, decrypt)
            evidence.append(UnitEvidence(unit, chain, lineage, decrypt))
        return tuple(evidence), UnitView(cut, units[inventory.key_unit_id], chains[inventory.key_unit_id])

    def _verified_restore(self, view, binding, lineage, decrypt):
        code = "single-operator-restore-unproven"
        subject = (view, binding, decrypt)
        receipt, checks = _attested(
            _call(code, getattr(self._custody, "verified_restore", None), *subject),
            subject, code, view.unit.custodian)
        require(type(checks) is RestoreChecks, code)
        refs = (checks.read_only_access_ref, checks.immutable_retention_ref, checks.isolated_restore_ref)
        for ref in refs:
            _ref(ref)
        _unique((lineage, decrypt, receipt, *refs), lambda ref: ref, code)
        # The aggregate receipt retains the inner decrypt proof in the v1 evidence graph.
        return receipt

    def _checksum(self, version):
        try:
            digest = hashlib.sha256()
            with self._artifacts.open_exact(version) as source:
                while True:
                    data = source.read(1024 * 1024)
                    require(type(data) is bytes, "artifact-unavailable")
                    if not data:
                        break
                    digest.update(data)
            return "sha256:" + digest.hexdigest()
        except Exception:
            raise Refusal("artifact-unavailable") from None

    def _keys(self, cut, key_unit, inventory):
        _ref(inventory.key_reference_authority)
        _ref(inventory.tombstone_authority)
        references_ref, references = _attested(
            _call("key-references-unproven", self._cuts.key_references, cut),
            cut, "key-references-unproven", inventory.key_reference_authority)
        backup_ref, backup = _attested(
            _call("key-backup-unproven", self._custody.backup_coverage, key_unit),
            key_unit, "key-backup-unproven", key_unit.unit.custodian)
        tombstone_ref, erasures = _attested(
            _call("tombstone-authority-unavailable", self._cuts.current_erasures, cut), cut,
            "tombstone-authority-unavailable", inventory.tombstone_authority)
        require(type(erasures) is tuple and all(type(erasure) is Erasure for erasure in erasures),
                "invalid-key-coverage")
        wanted = _unique(references, _generation, "duplicate-key-generation")
        covered = _unique(backup, _generation, "duplicate-key-generation")
        erased = _unique(erasures, lambda e: _generation(e.generation), "duplicate-key-generation")
        for identity, generation in covered.items():
            require(wanted.get(identity) == generation, "key-lineage-mismatch")
        for identity, erasure in erased.items():
            _ref(erasure.tombstone_ref)
            require(wanted.get(identity) == erasure.generation, "key-lineage-mismatch")
        require(wanted.keys() == covered.keys() | erased.keys(), "unexplained-key-omission")
        # An archived copy is not authority to restore a generation erased by the current mirror.
        return KeyEvidence(key_unit.unit.unit_id, inventory.key_reference_authority, references_ref,
                           backup_ref, inventory.tombstone_authority, tombstone_ref,
                           tuple(covered[i] for i in sorted(covered.keys() - erased.keys())),
                           tuple(erased[i] for i in sorted(erased)))


def execute_first_mutation(executor: Executor, store: PointStore, key: AttemptKey, ref: PointRef,
                           mutation: Callable[[], T]) -> T:
    """Consume the exact point at the serialized effect boundary. Never return an admission token."""
    _attempt_key(key)
    try:
        with executor.serialize(key) as lease:
            state = _attempt_state(lease, key)
            declaration, compatibility, read_at = _exact_read(store, ref)
            _bind_attempt(declaration, compatibility, state)
            require(_attempt_state(lease, key) == state, "attempt-authority-changed")
            commit = _call("first-mutation-unconfirmed", lease.commit_first_mutation,
                           state, ref, read_at, mutation)
            require(isinstance(commit, FirstMutationCommit) and commit.attempt == key and commit.point == ref
                    and _time(read_at) < _time(commit.committed_at), "first-mutation-unconfirmed")
            return commit.result
    except Refusal:
        raise
    except Exception:
        raise Refusal("attempt-authority-unavailable") from None


@dataclass(frozen=True)
class RetainedPoint:
    ref: PointRef
    dependencies: frozenset[ObjectVersion]


@dataclass(frozen=True)
class Pin:
    kind: str
    point: PointRef


@dataclass(frozen=True)
class StagingPrewrite:
    point: PointRef
    cut_at: str


@dataclass(frozen=True)
class StagingWindow:
    target: Target
    candidate_release: str
    verified_reset_at: str
    verified_reset_ref: str
    prewrites: tuple[StagingPrewrite, ...]


@dataclass(frozen=True)
class ReferenceSnapshot:
    revision: str
    retained: tuple[RetainedPoint, ...]
    pins: tuple[Pin, ...]
    staging: tuple[StagingWindow, ...]


@dataclass(frozen=True)
class Deletion:
    points: frozenset[PointRef]
    artifacts: frozenset[ObjectVersion]


class ReferenceAuthority(Protocol):
    def snapshot(self) -> ReferenceSnapshot | None:
        """Read complete authoritative references and verified reset histories, or fail closed."""

    def delete_if_current(self, revision: str, deletion: Deletion) -> Deletion | None:
        """Atomically guard and apply deletion or durable exclusion against pins and publications."""


def prune(authority: ReferenceAuthority, candidates: tuple[PointRef, ...]) -> Deletion:
    """Delete only the requested unpinned point versions and their now-unused dependencies."""
    for ref in candidates:
        _point_ref(ref)
    requested = frozenset(candidates)
    require(requested and len(requested) == len(candidates), "invalid-prune-request")
    snapshot = _call("references-unavailable", authority.snapshot)
    require(isinstance(snapshot, ReferenceSnapshot), "references-unavailable")
    try:
        deletion = _deletion(snapshot, requested)
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise Refusal("inconsistent-references") from None
    if deletion.points:
        require(_call("deletion-unconfirmed", authority.delete_if_current, snapshot.revision, deletion) == deletion,
                "deletion-unconfirmed")
    return deletion


def _deletion(snapshot, requested):
    _ref(snapshot.revision)
    retained = _unique(snapshot.retained, lambda p: p.ref, "inconsistent-references")
    retained_by_key = _unique(snapshot.retained, lambda p: p.ref.key, "inconsistent-references")
    records = _unique(snapshot.retained, lambda p: p.ref.version, "inconsistent-references")
    require(requested <= retained.keys(), "point-not-retained")
    for point in retained.values():
        _point_ref(point.ref)
        require(point.dependencies, "inconsistent-references")
        for version in point.dependencies:
            _version(version)
            require(version not in records, "inconsistent-references")

    protected = set()
    for pin in snapshot.pins:
        require(pin.kind in ("open-recovery", "pending-named-recovery", "unadopted-staging-reset")
                and pin.point in retained, "inconsistent-references")
        protected.add(pin.point)
    _unique(snapshot.staging, lambda w: (w.target, w.candidate_release), "inconsistent-references")
    anchors = {}
    cut_bindings = {}
    for window in snapshot.staging:
        require(window.target.environment_id == "staging", "inconsistent-references")
        _ref(window.target.instance_id)
        _ref(window.verified_reset_ref)
        _digest(window.candidate_release)
        reset_at = _time(window.verified_reset_at)
        anchor = (reset_at, window.verified_reset_ref)
        require(anchors.setdefault(window.target, anchor) == anchor and window.prewrites,
                "inconsistent-references")
        _unique(window.prewrites, lambda p: p.point, "inconsistent-references")
        prewrites = []
        for prewrite in window.prewrites:
            _point_ref(prewrite.point)
            cut_at = _time(prewrite.cut_at)
            require(prewrite.point.key.target == window.target and reset_at < cut_at,
                    "inconsistent-references")
            retained_at_cut = retained_by_key.get(prewrite.point.key)
            require(retained_at_cut is None or retained_at_cut.ref == prewrite.point, "inconsistent-references")
            binding = (prewrite.point, cut_at)
            require(cut_bindings.setdefault(prewrite.point.key, binding) == binding, "inconsistent-references")
            prewrites.append((cut_at, prewrite.point))
        earliest = min(cut_at for cut_at, _ in prewrites)
        earliest_points = {point for cut_at, point in prewrites if cut_at == earliest}
        require(earliest_points <= retained.keys(), "inconsistent-references")
        protected.update(earliest_points)

    eligible = requested - protected
    removed = set().union(*(retained[ref].dependencies for ref in eligible))
    preserved = set().union(*(point.dependencies for ref, point in retained.items() if ref not in eligible))
    return Deletion(eligible, frozenset(removed - preserved))
