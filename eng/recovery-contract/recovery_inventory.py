"""Release-bound recovery census and exact-cut projection. No live adapters."""

from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Protocol

from recovery_point import (
    PERIODIC, RETAINED_DATA, STAGING_PREWRITE, Compatibility, CutDeclaration, CutKey,
    Inventory, Observation, PositionDescriptor, Proof, SingleOperatorCustody, Target, Unit, _attempt_key,
    _attested, _call, _compatibility, _proof, _ref, _single_operator_bindings, _time, _unique,
)
from validate import Refusal, positions, require, schema_validator

RESTORE = "authoritative-restore"
REBUILD = "rebuild-only"
LIVE = "live-authority-only"
OWNER_POSITION_KINDS = frozenset({"eventstore-position", "memories-register-sequence"})

MODULE_KINDS = frozenset({"database", "file", "configuration", "rebuild-state",
                          "live-state", "external-provider"})
SURVIVING_STORES = frozenset({
    "backup-store", "custody-store", "tombstone-mirror", "registry", "record-store", "event-export-sink",
})
SHARED_BASELINE = SURVIVING_STORES | {
    "keycloak-db", "keycloak-export", "openbao", "tenant-key-store",
    "access-configuration", "revocation-lineage", "release-records", "recovery-records",
}
MANAGEMENT_DATA = frozenset({
    "rancher-app", "management-cluster-native", "workload-native-data", "downstream-external-etcd",
})
MANAGEMENT_CUSTODY = frozenset({
    "management-backup-decrypt", "management-tls", "management-registration",
    "management-direct-native-access", "workload-direct-native-access",
})
MANAGEMENT_KINDS = MANAGEMENT_DATA | MANAGEMENT_CUSTODY


@dataclass(frozen=True)
class Scope:
    target: Target
    compatibility: Compatibility


@dataclass(frozen=True)
class Asset:
    asset_id: str
    kind: str
    instance_scope: str
    owner: str
    recovery_class: str
    position_id: str | None = None
    management_id: str | None = None


@dataclass(frozen=True)
class Fence:
    authority_id: str
    asset_id: str
    owner: str
    procedure_ref: str


@dataclass(frozen=True)
class Backup:
    unit: Unit
    primary_ids: tuple[str, ...]
    incidental_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Coverage:
    assets: tuple[Asset, ...]
    positions: tuple[PositionDescriptor, ...]
    backups: tuple[Backup, ...]
    fences: tuple[Fence, ...]


@dataclass(frozen=True)
class KeyBindings:
    unit_id: str
    key_reference_authority: str
    tombstone_mirror_id: str
    tombstone_authority: str


@dataclass(frozen=True)
class ModuleEnrollment:
    module_id: str
    declaration_authority: str


@dataclass(frozen=True)
class Deployment:
    scope: Scope
    modules: tuple[ModuleEnrollment, ...]
    shared: Coverage
    management_ids: tuple[str, ...]
    deputy: str | None
    keys: KeyBindings
    single_operator_custody: tuple[SingleOperatorCustody, ...] = ()


@dataclass(frozen=True)
class ModuleDeclaration:
    module_id: str
    stateless: bool
    coverage: Coverage


@dataclass(frozen=True)
class Submission:
    scope: Scope
    module_ids: tuple[str, ...]
    coverage: Coverage
    keys: KeyBindings


@dataclass(frozen=True)
class Custody:
    asset: Asset
    fence: Fence
    role: str
    holder: str


@dataclass(frozen=True)
class AssetRecovery:
    asset: Asset
    primary_backups: tuple[Backup, ...]


@dataclass(frozen=True)
class EvidenceLink:
    kind: str
    subject_ids: tuple[str, ...]
    evidence_ref: str


@dataclass(frozen=True)
class Projection:
    cut: CutDeclaration
    inventory: Submission
    evidence: tuple[EvidenceLink, ...]


class InventoryAuthority(Protocol):
    """Resolve immutable, authenticated evidence from independently enrolled sources.

    Resolve by trusted cut, scope and subject identity, never from a supplied
    document, reference, or proposed membership. A proof represents a positive
    verification of its typed subject, not simply a stored assertion.
    """

    def declaration(self, key: CutKey) -> CutDeclaration | None: ...
    def deployment(self, key: CutKey) -> Observation[CutKey, Deployment] | None: ...
    def module(self, scope: Scope, module_id: str) -> Observation[Scope, ModuleDeclaration] | None: ...
    def evidence(self, scope: Scope, kind: str, subject_ids: tuple[str, ...]) -> Proof | None:
        """Proof subject is (Scope, typed subject); kinds are specified by the contract."""

    def projection(self, key: CutKey) -> Proof[Projection] | None: ...


def _sequence(items, item_type, code):
    require(type(items) is tuple and all(type(item) is item_type for item in items), code)


def _ids(items, duplicate):
    _sequence(items, str, "invalid-inventory-shape")
    for item in items:
        _ref(item)
    require(len(items) == len(set(items)), duplicate)
    return tuple(sorted(items))


def _named(items, item_type, field, duplicate):
    _sequence(items, item_type, "invalid-inventory-shape")
    for item in items:
        _ref(getattr(item, field))
    return _unique(items, lambda item: getattr(item, field), duplicate)


def _coverage(coverage, descriptor_schema):
    require(type(coverage) is Coverage, "invalid-inventory-shape")
    assets = _named(coverage.assets, Asset, "asset_id", "duplicate-inventory-asset")
    for asset in assets.values():
        for value in (asset.kind, asset.instance_scope, asset.owner):
            _ref(value)
        require(type(asset.recovery_class) is str and asset.recovery_class in (RESTORE, REBUILD, LIVE),
                "unknown-recovery-class")
        for value in (asset.position_id, asset.management_id):
            if value is not None:
                _ref(value)
    _unique(assets.values(), lambda a: (a.kind, a.instance_scope), "duplicate-inventory-scope")

    _sequence(coverage.positions, PositionDescriptor, "invalid-inventory-shape")
    wire = [asdict(item) for item in coverage.positions]
    require(all(descriptor_schema.is_valid(item) for item in wire), "invalid-inventory-position")
    positions(wire)

    fences = _named(coverage.fences, Fence, "authority_id", "duplicate-fence-authority")
    for fence in fences.values():
        for value in (fence.asset_id, fence.owner, fence.procedure_ref):
            _ref(value)
    _unique(fences.values(), lambda f: f.asset_id, "conflicting-fence-owner")

    _sequence(coverage.backups, Backup, "invalid-inventory-shape")
    backups = []
    for backup in coverage.backups:
        unit = backup.unit
        require(type(unit) is Unit, "invalid-inventory-shape")
        for value in (unit.unit_id, unit.owner, unit.protocol, unit.custodian):
            _ref(value)
        require(type(unit.backup_kind) is str and unit.backup_kind in ("native", "allowlisted-file-metadata"),
                "backup-kind-refused")
        require(type(unit.recovery_class) is str and unit.recovery_class in (RESTORE, REBUILD),
                "backup-class-refused")
        require(unit.owner != unit.custodian, "custody-not-independent")
        backups.append(Backup(replace(unit, position_ids=_ids(unit.position_ids, "duplicate-unit-position")),
                              _ids(backup.primary_ids, "duplicate-unit-member"),
                              _ids(backup.incidental_ids, "duplicate-unit-member")))
    _unique(backups, lambda b: b.unit.unit_id, "duplicate-inventory-unit")
    return Coverage(tuple(assets[k] for k in sorted(assets)),
                    tuple(sorted(coverage.positions, key=lambda p: p.positionId)),
                    tuple(sorted(backups, key=lambda b: b.unit.unit_id)),
                    tuple(fences[k] for k in sorted(fences)))


def _shared(deployment, coverage, administrator):
    require(not any(p.kind in OWNER_POSITION_KINDS for p in coverage.positions),
            "shared-owner-position-refused")
    management_ids = set(_ids(deployment.management_ids, "duplicate-management-id"))
    grouped = {management_id: [] for management_id in management_ids}
    if deployment.deputy is not None:
        _ref(deployment.deputy)
    require(not management_ids or (deployment.deputy is not None and deployment.deputy != administrator),
            "management-deputy-unproven")
    kinds = {asset.kind for asset in coverage.assets}
    require(SHARED_BASELINE <= kinds <= SHARED_BASELINE | MANAGEMENT_KINDS | {"environment-dependency"},
            "shared-baseline-mismatch")
    _unique((a for a in coverage.assets if a.kind in ("openbao", "tenant-key-store")),
            lambda a: a.instance_scope, "openbao-scope-conflict")
    for asset in coverage.assets:
        if asset.kind in MANAGEMENT_KINDS:
            require(asset.management_id in management_ids, "management-membership-mismatch")
            grouped[asset.management_id].append(asset)
        else:
            require(asset.management_id is None, "management-membership-mismatch")
        if asset.kind in SURVIVING_STORES | MANAGEMENT_CUSTODY:
            require(asset.recovery_class == LIVE, "survival-required")
        elif asset.kind in MANAGEMENT_DATA or asset.kind == "tenant-key-store":
            require(asset.recovery_class == RESTORE, "restoration-required")
        elif asset.kind != "environment-dependency":
            require(asset.recovery_class in (RESTORE, LIVE), "shared-recovery-class-mismatch")
    for assets in grouped.values():
        require({asset.kind for asset in assets} == MANAGEMENT_KINDS, "management-membership-mismatch")
    # These are different recovery subjects even if the same physical host,
    # operator or backup location participates in more than one procedure.
    management_assets = [asset for assets in grouped.values() for asset in assets]
    _unique(management_assets, lambda a: a.instance_scope, "management-scope-conflict")


def _module(declaration, module_id, coverage):
    require(declaration.module_id == module_id and type(declaration.stateless) is bool,
            "owner-declaration-mismatch")
    for asset in coverage.assets:
        require(asset.owner == module_id and asset.kind in MODULE_KINDS and asset.management_id is None,
                "owner-declaration-mismatch")
        expected = {"rebuild-state": REBUILD, "live-state": LIVE}
        require(asset.kind not in expected or asset.recovery_class == expected[asset.kind],
                "owner-recovery-class-mismatch")
    require(declaration.stateless == all(a.kind == "external-provider" for a in coverage.assets),
            "unknown-module-state")
    require(all(position.ownerModule == module_id for position in coverage.positions)
            and all(backup.unit.owner == module_id for backup in coverage.backups)
            and all(any(asset.asset_id == fence.asset_id for asset in coverage.assets)
                    for fence in coverage.fences), "owner-declaration-mismatch")


def _members(coverage, keys):
    assets = {asset.asset_id: asset for asset in coverage.assets}
    descriptors = {pos.positionId: pos for pos in coverage.positions}
    referenced = set()
    for asset in coverage.assets:
        if asset.position_id is not None:
            pos = descriptors.get(asset.position_id)
            require(pos is not None and pos.ownerModule == asset.owner
                    and pos.recoveryClass == asset.recovery_class, "asset-position-mismatch")
            referenced.add(asset.position_id)
    require(referenced == descriptors.keys(), "asset-position-mismatch")
    require({RESTORE, REBUILD, LIVE} <= {p.recoveryClass for p in coverage.positions}
            and OWNER_POSITION_KINDS <= {p.kind for p in coverage.positions},
            "incomplete-position-census")
    require({f.asset_id for f in coverage.fences} == {
        a.asset_id for a in coverage.assets if a.recovery_class == LIVE
    }, "fence-membership-mismatch")

    covered = {}
    for backup in coverage.backups:
        unit = backup.unit
        primary, incidental = set(backup.primary_ids), set(backup.incidental_ids)
        require(primary and not primary & incidental and primary | incidental <= assets.keys(),
                "invalid-unit-membership")
        require(all(assets[i].owner == unit.owner and assets[i].recovery_class == unit.recovery_class
                    for i in primary), "mixed-unit-coverage")
        require(sum(assets[i].kind in MANAGEMENT_DATA for i in primary) <= 1,
                "management-unit-conflict")
        require(all(assets[i].recovery_class == REBUILD for i in incidental), "invalid-incidental-state")
        expected = {assets[i].position_id for i in primary if assets[i].position_id is not None}
        require(expected and expected == set(unit.position_ids), "unit-position-mismatch")
        for asset_id in primary:
            covered.setdefault(asset_id, []).append(backup)
        if unit.unit_id == keys.unit_id:
            require(all(assets[i].kind == "tenant-key-store" for i in primary), "key-binding-mismatch")
        else:
            require(all(assets[i].kind != "tenant-key-store" for i in primary), "key-binding-mismatch")
    require(all(a.asset_id in covered for a in coverage.assets if a.recovery_class == RESTORE),
            "missing-authoritative-backup")
    require(any(b.unit.unit_id == keys.unit_id for b in coverage.backups), "key-binding-mismatch")
    mirror = assets.get(keys.tombstone_mirror_id)
    require(mirror is not None and mirror.kind == "tombstone-mirror" and mirror.owner == keys.tombstone_authority
            and keys.key_reference_authority != keys.tombstone_authority, "key-binding-mismatch")
    return assets, covered


def _keys(keys):
    require(type(keys) is KeyBindings, "invalid-inventory-shape")
    for value in (keys.unit_id, keys.key_reference_authority, keys.tombstone_mirror_id, keys.tombstone_authority):
        _ref(value)


def _cut(authority, key):
    require(type(key) is CutKey and type(key.target) is Target, "inventory-cut-unproven")
    for value in (key.cut_id, key.target.environment_id, key.target.instance_id):
        _ref(value)
    cut = _call("inventory-cut-unproven", authority.declaration, key)
    require(type(cut) is CutDeclaration and type(cut.key) is CutKey and type(cut.key.target) is Target
            and cut.key == key and type(cut.purpose) is str, "inventory-cut-unproven")
    _time(cut.cut_at)
    _ref(cut.evidence_ref)
    if cut.purpose == RETAINED_DATA:
        _attempt_key(cut.attempt)
        require(cut.attempt.target == key.target, "inventory-cut-unproven")
    else:
        require(cut.attempt is None and (cut.purpose == PERIODIC or (
            cut.purpose == STAGING_PREWRITE and key.target.environment_id == "staging")),
            "inventory-cut-unproven")
    return cut


def _scope(scope):
    require(type(scope) is Scope and type(scope.target) is Target, "inventory-scope-mismatch")
    _ref(scope.target.environment_id)
    _ref(scope.target.instance_id)
    _compatibility(scope.compatibility)


def _verify(submission, key, authority, administrator):
    _ref(administrator)
    cut = _cut(authority, key)
    deployment_ref, deployed = _attested(_call("deployment-unproven", authority.deployment, key),
                                        key, "deployment-unproven", administrator)
    require(type(deployed) is Deployment, "deployment-unproven")
    _scope(deployed.scope)
    require(deployed.scope.target == key.target, "inventory-scope-mismatch")
    require(type(submission) is Submission, "invalid-inventory-shape")
    _scope(submission.scope)
    require(submission.scope == deployed.scope, "inventory-scope-mismatch")
    _keys(deployed.keys)
    _keys(submission.keys)
    require(submission.keys == deployed.keys, "key-binding-mismatch")
    modules = _named(deployed.modules, ModuleEnrollment, "module_id", "duplicate-module-id")
    module_ids = _ids(submission.module_ids, "duplicate-module-id")
    require(set(module_ids) == modules.keys(), "module-census-mismatch")

    schema = schema_validator().evolve(schema={"$ref": "#/$defs/positionDescriptor"})
    shared = _coverage(deployed.shared, schema)
    _shared(deployed, shared, administrator)
    fragments = [shared]
    links = [EvidenceLink("deployment", (key.cut_id,), deployment_ref)]

    def evidence(kind, subject_ids, subject, expected_owner, code):
        ref = _proof(_call(code, authority.evidence, deployed.scope, kind, subject_ids),
                     (deployed.scope, subject), code, expected_owner)
        links.append(EvidenceLink(kind, subject_ids, ref))
        return ref

    declarations = []
    for module_id in module_ids:
        signer = modules[module_id].declaration_authority
        _ref(signer)
        ref, declaration = _attested(_call("owner-declaration-unproven", authority.module, deployed.scope, module_id),
                                     deployed.scope, "owner-declaration-unproven", signer)
        require(type(declaration) is ModuleDeclaration, "owner-declaration-unproven")
        fragment = _coverage(declaration.coverage, schema)
        _module(declaration, module_id, fragment)
        fragments.append(fragment)
        declarations.append((module_id, signer, declaration))
        links.append(EvidenceLink("module", (module_id,), ref))
    expected = _coverage(Coverage(
        tuple(a for f in fragments for a in f.assets),
        tuple(p for f in fragments for p in f.positions),
        tuple(b for f in fragments for b in f.backups),
        tuple(a for f in fragments for a in f.fences),
    ), schema)
    assets, covered = _members(expected, deployed.keys)
    require(_coverage(submission.coverage, schema) == expected, "inventory-membership-mismatch")
    units = {backup.unit.unit_id: backup.unit for backup in expected.backups}
    bindings = _single_operator_bindings(deployed.single_operator_custody, units)

    for module_id, signer, declaration in declarations:
        evidence("integrity", (module_id,), declaration, signer, "owner-integrity-unproven")
        evidence("erasure", (module_id,), declaration, signer, "owner-erasure-unproven")
    management_refs = set()

    def management_evidence(asset, ref):
        if asset.kind in MANAGEMENT_KINDS:
            require(ref not in management_refs, "management-evidence-conflict")
            management_refs.add(ref)

    for asset in expected.assets:
        kind = {RESTORE: "restore", REBUILD: "rebuild", LIVE: "survival"}[asset.recovery_class]
        ref = evidence(kind, (asset.asset_id,), AssetRecovery(asset, tuple(covered.get(asset.asset_id, ()))),
                       asset.owner, "asset-recovery-unproven")
        management_evidence(asset, ref)
    for fence in expected.fences:
        asset = assets[fence.asset_id]
        ref = evidence("fence-reissue", (fence.authority_id,), (asset, fence), fence.owner,
                       "fence-reissue-unproven")
        management_evidence(asset, ref)
        if asset.kind in MANAGEMENT_CUSTODY:
            for role, holder in (("administrator", administrator), ("deputy", deployed.deputy)):
                ref = evidence("custody-" + role, (fence.authority_id,), Custody(asset, fence, role, holder),
                               holder, "management-custody-unproven")
                management_evidence(asset, ref)
    for backup in expected.backups:
        unit = backup.unit
        if unit.unit_id in bindings:
            binding = bindings[unit.unit_id]
            require(binding.operator == administrator, "single-operator-not-enrolled")
            evidence("single-operator-custody", (unit.unit_id,), (cut, backup, binding),
                     unit.custodian, "single-operator-custody-unproven")
        for member in backup.incidental_ids:
            asset = assets[member]
            # The captured state's owner prescribes discard for the exact restore protocol.
            evidence("discard", (backup.unit.unit_id, member), (backup, asset),
                     asset.owner, "discard-unproven")

    verified = replace(submission, module_ids=module_ids, coverage=expected)
    subject = Projection(cut, verified, tuple(sorted(links, key=lambda link: (link.kind, link.subject_ids))))
    ref = _proof(_call("inventory-projection-unproven", authority.projection, key), subject,
                 "inventory-projection-unproven", administrator)
    return Inventory(cut, deployed.scope.compatibility, expected.positions,
                     tuple(backup.unit for backup in expected.backups),
                     deployed.keys.unit_id, deployed.keys.key_reference_authority,
                     deployed.keys.tombstone_authority, ref, deployed.single_operator_custody)


def verify_inventory(submission: Submission, key: CutKey, authority: InventoryAuthority,
                     administrator: str) -> Inventory:
    """Refuse anything short of complete evidence. Only this output is recorder input."""
    try:
        return _verify(submission, key, authority, administrator)
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        raise Refusal("invalid-inventory-shape") from None
