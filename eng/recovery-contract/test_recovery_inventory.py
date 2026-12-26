"""Synthetic inventory intake and recorder handoff. No deployment is authenticated here."""

from dataclasses import replace
import json

import recovery_inventory as ri
import recovery_point as rp
from test_recovery_point import (
    BAO, CUT, ES, KC, LIVE, MEM, POINT, POSITIONS, PROD, RELEASE, UNITS, Artifacts, Case,
    Custody, CutSource, Store, digest, obj, observed, proof, unavailable,
)

ADMIN = "administrator"
DEPUTY = "authorized-deputy"
DECLARATION = rp.CutDeclaration(POINT, rp.PERIODIC, CUT, None, "cut-evidence")
SCOPE = ri.Scope(PROD, RELEASE)
SOLO = rp.SingleOperatorCustody("realm", ADMIN, "realm-writer", "write-credential", "read-credential")
CHECKS = rp.RestoreChecks("read-only-policy", "retained-versions", "isolated-restore")


def descriptor(position):
    return rp.PositionDescriptor(**{k: getattr(position, k) for k in rp.DESCRIPTOR})


def fence(asset):
    return ri.Fence("authority-" + asset.asset_id, asset.asset_id, asset.owner,
                    "reissue-" + asset.asset_id)


def census(fragments):
    return ri.Coverage(
        tuple(sorted((a for f in fragments for a in f.assets), key=lambda a: a.asset_id)),
        tuple(sorted((p for f in fragments for p in f.positions), key=lambda p: p.positionId)),
        tuple(sorted((b for f in fragments for b in f.backups), key=lambda b: b.unit.unit_id)),
        tuple(sorted((fence for f in fragments for fence in f.fences), key=lambda f: f.authority_id)),
    )


class Authority:
    def __init__(self, *, management=False):
        self.cut = DECLARATION
        self.module_records = {
            "eventstore": ri.ModuleDeclaration("eventstore", False, ri.Coverage(
                (ri.Asset("event-db", "database", "prod-stream-db", "eventstore", ri.RESTORE, ES.positionId),
                 ri.Asset("event-file", "file", "prod-stream-files", "eventstore", ri.RESTORE),
                 ri.Asset("event-config", "configuration", "prod-stream-config", "eventstore", ri.RESTORE),
                 ri.Asset("event-live", "live-state", "prod-admission", "eventstore", ri.LIVE, LIVE.positionId)),
                (descriptor(ES), descriptor(LIVE)),
                (ri.Backup(UNITS[0], ("event-config", "event-db", "event-file"), ("search-index",)),),
                (ri.Fence("event-authority", "event-live", "eventstore", "rotate-admission"),),
            )),
            "memories": ri.ModuleDeclaration("memories", False, ri.Coverage(
                (ri.Asset("search-index", "rebuild-state", "prod-search", "memories", ri.REBUILD, MEM.positionId),),
                (descriptor(MEM),), (), (),
            )),
            "client": ri.ModuleDeclaration("client", True, ri.Coverage(
                (ri.Asset("mail", "external-provider", "prod-client-mail", "client", ri.LIVE),),
                (), (), (ri.Fence("mail-authority", "mail", "mail-operator", "rotate-mail"),),
            )),
        }
        shared_live = tuple(
            ri.Asset(kind, kind, "prod-" + kind, "ops-" + kind, ri.LIVE)
            for kind in sorted(ri.SHARED_BASELINE - {"keycloak-db", "tenant-key-store"})
        ) + (
            ri.Asset("openbao-secondary", "openbao", "prod-openbao-secondary", "ops-openbao", ri.LIVE),
            ri.Asset("dns-provider", "environment-dependency", "prod-dns-instance", "ops-network", ri.LIVE),
        )
        shared_restore = (
            ri.Asset("keycloak-db", "keycloak-db", "prod-keycloak-db", "keycloak", ri.RESTORE, KC.positionId),
            ri.Asset("tenant-key-store", "tenant-key-store", "prod-key-escrow", "openbao", ri.RESTORE,
                     BAO.positionId),
        )
        ops_backups = [
            ri.Backup(UNITS[1], ("keycloak-db",)),
            ri.Backup(UNITS[2], ("tenant-key-store",)),
        ]
        ops_positions = []
        if management:
            for kind in sorted(ri.MANAGEMENT_DATA):
                new = rp.Position(kind, "rancher-ops", kind, "module-owned-position", ri.RESTORE,
                                  "native-version", "opaque-boundary", "at-cut")
                ops_positions.append(new)
                shared_restore += (
                    ri.Asset(kind, kind, "prod-" + kind, "rancher-ops", ri.RESTORE, new.positionId, "manager-a"),
                )
                ops_backups.append(ri.Backup(
                    rp.Unit(kind, "rancher-ops", ri.RESTORE, (kind,), "native", "protocol-" + kind, "custody"),
                    (kind,),
                ))
            shared_live += tuple(
                ri.Asset(kind, kind, "prod-" + kind, "rancher-ops", ri.LIVE, management_id="manager-a")
                for kind in sorted(ri.MANAGEMENT_CUSTODY)
            )
        self.all_positions = POSITIONS + tuple(ops_positions)
        shared = ri.Coverage(shared_restore + shared_live, tuple(map(descriptor, (KC, BAO, *ops_positions))),
                             tuple(ops_backups), tuple(map(fence, shared_live)))
        self.plan = ri.Deployment(
            SCOPE, tuple(ri.ModuleEnrollment(i, "owner-" + i) for i in sorted(self.module_records)), shared,
            ("manager-a",) if management else (), DEPUTY if management else None,
            ri.KeyBindings("tenant-keys", "key-lineage", "tombstone-mirror", "ops-tombstone-mirror"),
        )
        # Populate authority evidence from trusted fixture records only.
        self.enroll()

    def enroll(self):
        combined = census((self.plan.shared, *(m.coverage for m in self.module_records.values())))
        self.candidate = ri.Submission(self.plan.scope, tuple(m.module_id for m in self.plan.modules),
                                       combined, self.plan.keys)
        self.evidence_records = {}

        def store(kind, ids, subject, owner):
            self.evidence_records[kind, ids] = proof((self.plan.scope, subject), owner,
                                                     "proof-" + "-".join((kind, *ids)))

        for enrollment in self.plan.modules:
            declaration = self.module_records[enrollment.module_id]
            for kind in ("integrity", "erasure"):
                store(kind, (declaration.module_id,), declaration, enrollment.declaration_authority)
        assets = {asset.asset_id: asset for asset in combined.assets}
        labels = {ri.RESTORE: "restore", ri.REBUILD: "rebuild", ri.LIVE: "survival"}
        for asset in combined.assets:
            backs = tuple(b for b in combined.backups if asset.asset_id in b.primary_ids)
            store(labels[asset.recovery_class], (asset.asset_id,), ri.AssetRecovery(asset, backs), asset.owner)
        for binding in combined.fences:
            asset = assets[binding.asset_id]
            store("fence-reissue", (binding.authority_id,), (asset, binding), binding.owner)
            if asset.kind in ri.MANAGEMENT_CUSTODY:
                for role, holder in (("administrator", ADMIN), ("deputy", self.plan.deputy)):
                    store("custody-" + role, (binding.authority_id,), ri.Custody(asset, binding, role, holder), holder)
        for backup in combined.backups:
            for binding in self.plan.single_operator_custody:
                if binding.unit_id == backup.unit.unit_id:
                    store("single-operator-custody", (binding.unit_id,), (self.cut, backup, binding),
                          backup.unit.custodian)
            for member in backup.incidental_ids:
                store("discard", (backup.unit.unit_id, member), (backup, assets[member]), assets[member].owner)
        links = [ri.EvidenceLink("deployment", (POINT.cut_id,), "deployment-proof")]
        links.extend(ri.EvidenceLink("module", (m.module_id,), "declaration-" + m.module_id) for m in self.plan.modules)
        links.extend(ri.EvidenceLink(k, ids, p.evidence_ref) for (k, ids), p in self.evidence_records.items())
        projection = ri.Projection(self.cut, self.candidate,
                                   tuple(sorted(links, key=lambda e: (e.kind, e.subject_ids))))
        self.projection_proof = proof(projection, ADMIN, "verified-inventory")

    def declaration(self, key):
        return self.cut if key == self.cut.key else None

    def deployment(self, key):
        if key == self.cut.key:
            return observed(key, self.plan, ADMIN, "deployment-proof")
        return None

    def module(self, scope, module_id):
        if scope == self.plan.scope and module_id in self.module_records:
            return observed(scope, self.module_records[module_id], "owner-" + module_id, "declaration-" + module_id)
        return None

    def evidence(self, scope, kind, ids):
        if scope == self.plan.scope:
            return self.evidence_records.get((kind, ids))
        return None

    def projection(self, key):
        if key == self.cut.key:
            return self.projection_proof
        return None

    def change_shared(self, **fields):
        self.plan = replace(self.plan, shared=replace(self.plan.shared, **fields))

    def change_module(self, owner, **fields):
        module = self.module_records[owner]
        self.module_records[owner] = replace(module, coverage=replace(module.coverage, **fields))


class VerifiedCuts(CutSource):
    def __init__(self, authority):
        super().__init__(authority.cut)
        self.authority = authority
        self.current_candidate = authority.candidate

    def inventory(self, key):
        return ri.verify_inventory(self.current_candidate, key, self.authority, ADMIN)

    def position(self, cut, position):
        if position in self.authority.all_positions and cut.declaration == self.declared and cut.compatibility == RELEASE:
            return proof((cut, position), position.ownerModule, "position-" + position.positionId)
        return None

    def current_erasures(self, cut):
        return observed(cut, self.erasures, "ops-tombstone-mirror", "tombstone-proof")


class InventoryTests(Case):
    def setUp(self):
        self.authority = Authority()

    def verify(self, candidate=None, authority=None, key=POINT):
        source = authority or self.authority
        return ri.verify_inventory(candidate or source.candidate, key, source, ADMIN)

    def reject(self, code, candidate=None, authority=None, key=POINT):
        self.assert_refusal(code, self.verify, candidate, authority, key)

    def test_exact_projection_covers_stateless_owner_and_separates_scope_from_positions(self):
        candidate = self.authority.candidate
        inventory = self.verify()
        self.assertEqual(inventory, rp.Inventory(
            DECLARATION, RELEASE, candidate.coverage.positions,
            tuple(b.unit for b in candidate.coverage.backups), "tenant-keys", "key-lineage",
            "ops-tombstone-mirror", "verified-inventory",
        ))
        self.assertIn("client", candidate.module_ids)
        self.assertNotIn("search-index", next(u.position_ids for u in inventory.units if u.unit_id == "streams"))
        self.assertIn("register", {p.positionId for p in inventory.positions})
        self.assertNotIn("event-file", {p.positionId for p in inventory.positions})
        shuffled = replace(candidate.coverage, assets=candidate.coverage.assets[::-1],
                           positions=candidate.coverage.positions[::-1], backups=candidate.coverage.backups[::-1],
                           fences=candidate.coverage.fences[::-1])
        self.assertEqual(inventory, self.verify(replace(candidate, module_ids=candidate.module_ids[::-1],
                                                        coverage=shuffled)))

    def test_inventory_cut_deployment_and_projection_must_be_resolved_independently(self):
        self.reject("inventory-cut-unproven", key=replace(POINT, cut_id="other"))
        source = self.authority
        original = source.deployment
        source.deployment = unavailable
        self.reject("deployment-unproven")
        source.deployment = lambda key: observed(key, source.plan, "not-administrator", "deployment-proof")
        self.reject("deployment-unproven")
        source.deployment = original
        expected = source.projection_proof
        source.projection_proof = replace(expected, subject=replace(expected.subject, cut=replace(
            DECLARATION, cut_at="2026-01-01T00:00:00Z")))
        self.reject("inventory-projection-unproven")
        source.projection_proof = replace(expected, subject=replace(expected.subject, evidence=()))
        self.reject("inventory-projection-unproven")
        source.projection_proof = None
        self.reject("inventory-projection-unproven")

    def test_exact_scope_rejects_environment_instance_release_configuration_and_profile_changes(self):
        candidate = self.authority.candidate
        altered = [replace(SCOPE, target=replace(PROD, environment_id="staging")),
                   replace(SCOPE, target=replace(PROD, instance_id="other"))]
        altered.extend(replace(SCOPE, compatibility=replace(RELEASE, **{k: digest(b"wrong")}))
                       for k in ("release_id", "configuration_digest", "profile_digest"))
        for scope in altered:
            with self.subTest(scope=scope):
                self.reject("inventory-scope-mismatch", replace(candidate, scope=scope))
        self.reject("key-binding-mismatch", replace(candidate, keys=replace(candidate.keys, unit_id="realm")))

    def test_module_census_and_typed_asset_membership_are_exact(self):
        candidate = self.authority.candidate
        coverage = candidate.coverage
        for ids, code in ((("eventstore", "memories"), "module-census-mismatch"),
                          ((*candidate.module_ids, "extra"), "module-census-mismatch"),
                          ((*candidate.module_ids, "client"), "duplicate-module-id")):
            with self.subTest(ids=ids):
                self.reject(code, replace(candidate, module_ids=ids))
        first = coverage.assets[0]
        cases = (
            ("inventory-membership-mismatch", coverage.assets[1:]),
            ("inventory-membership-mismatch", (*coverage.assets, replace(first, asset_id="extra", instance_scope="x"))),
            ("duplicate-inventory-asset", (*coverage.assets, first)),
            ("duplicate-inventory-scope", (*coverage.assets, replace(first, asset_id="extra"))),
            ("inventory-membership-mismatch", (replace(first, owner="other"), *coverage.assets[1:])),
            ("unknown-recovery-class", (replace(first, recovery_class="unknown"), *coverage.assets[1:])),
            ("invalid-reference", (replace(first, instance_scope="private value\n"), *coverage.assets[1:])),
        )
        for code, assets in cases:
            with self.subTest(code=code):
                self.reject(code, replace(candidate, coverage=replace(coverage, assets=assets)))

    def test_explicit_owner_attestation_integrity_and_erasure_are_required(self):
        source = self.authority
        original = source.module
        source.module = lambda scope, module: None if module == "client" else original(scope, module)
        self.reject("owner-declaration-unproven")
        source.module = lambda scope, module: observed(scope, source.module_records[module],
                                                       "owner-eventstore", "declaration-other")
        self.reject("owner-declaration-unproven")
        source.module = original
        client = source.module_records["client"]
        source.module_records["client"] = replace(client, stateless=False)
        self.reject("unknown-module-state")
        source.module_records["client"] = client
        for kind in ("integrity", "erasure"):
            selector = kind, ("memories",)
            old = source.evidence_records.pop(selector)
            with self.subTest(kind=kind):
                self.reject("owner-" + kind + "-unproven")
                source.evidence_records[selector] = replace(old, authority="owner-eventstore")
                self.reject("owner-" + kind + "-unproven")
                source.evidence_records[selector] = replace(old, subject=(replace(SCOPE, target=rp.Target(
                    "production", "other")), source.module_records["memories"]))
                self.reject("owner-" + kind + "-unproven")
            source.evidence_records[selector] = old

    def test_position_census_uses_existing_typed_rules(self):
        candidate = self.authority.candidate
        coverage = candidate.coverage
        es = descriptor(ES)
        for pos, code in ((es, "duplicate-position-id"),
                          (replace(es, positionId="alternate"), "duplicate-position-scope"),
                          (replace(es, positionId="alternate", ownerModule="client"), "invalid-inventory-position")):
            with self.subTest(code=code):
                self.reject(code, replace(candidate, coverage=replace(coverage, positions=(*coverage.positions, pos))))
        self.authority.change_module("eventstore", positions=(replace(es, scope="unrelated"), descriptor(LIVE)),
                                     assets=tuple(replace(a, position_id=None) if a.asset_id == "event-db" else a
                                                  for a in self.authority.module_records["eventstore"].coverage.assets))
        self.reject("asset-position-mismatch")

    def test_shared_coverage_cannot_replace_the_eventstore_and_memories_owner_declarations(self):
        source = self.authority
        owners = {"eventstore", "memories"}
        forged = []
        for owner in sorted(owners):
            coverage = source.module_records.pop(owner).coverage
            forged.append(replace(coverage, assets=tuple(replace(a, kind="environment-dependency")
                                                         for a in coverage.assets)))
        source.plan = replace(source.plan, modules=tuple(m for m in source.plan.modules if m.module_id not in owners),
                              shared=census((source.plan.shared, *forged)))
        source.enroll()
        self.reject("shared-owner-position-refused")

    def test_baseline_and_independently_enumerated_siblings_cannot_be_omitted(self):
        source = self.authority
        candidate = source.candidate
        for asset_id in ("openbao-secondary", "dns-provider", "mail"):
            with self.subTest(asset_id=asset_id):
                submitted = replace(candidate.coverage, assets=tuple(a for a in candidate.coverage.assets
                                                                     if a.asset_id != asset_id))
                self.reject("inventory-membership-mismatch", replace(candidate, coverage=submitted))
        for kind in ri.SHARED_BASELINE:
            with self.subTest(kind=kind):
                original = source.plan
                source.change_shared(assets=tuple(a for a in original.shared.assets if a.kind != kind))
                self.reject("shared-baseline-mismatch")
                source.plan = original

    def test_registry_record_store_and_event_sink_require_surviving_authority(self):
        source = self.authority
        original = source.plan
        for kind in ("registry", "record-store", "event-export-sink"):
            with self.subTest(kind=kind):
                asset = next(a for a in original.shared.assets if a.kind == kind)
                restored = replace(asset, recovery_class=ri.RESTORE, position_id=kind)
                position = rp.PositionDescriptor(kind, asset.owner, asset.instance_scope, "module-owned-position",
                                                 ri.RESTORE, "native-version")
                backup = ri.Backup(rp.Unit(kind, asset.owner, ri.RESTORE, (kind,), "native", "native-v1", "custody"),
                                   (asset.asset_id,))
                source.change_shared(assets=tuple(restored if a == asset else a for a in original.shared.assets),
                                     positions=(*original.shared.positions, position),
                                     backups=(*original.shared.backups, backup),
                                     fences=tuple(f for f in original.shared.fences if f.asset_id != asset.asset_id))
                source.enroll()
                self.reject("survival-required")
                source.plan = original

    def test_key_backup_and_tombstone_bindings_cannot_be_aliased(self):
        source = self.authority
        original = source.plan
        ordinary = next(a for a in original.shared.assets if a.kind == "openbao")
        source.change_shared(assets=tuple(replace(a, instance_scope=ordinary.instance_scope)
                                          if a.kind == "tenant-key-store" else a for a in original.shared.assets))
        self.reject("openbao-scope-conflict")
        for keys in (
            replace(original.keys, unit_id="realm"),
            replace(original.keys, tombstone_mirror_id="record-store"),
            replace(original.keys, key_reference_authority=original.keys.tombstone_authority),
        ):
            with self.subTest(keys=keys):
                source.plan = replace(original, keys=keys)
                self.reject("key-binding-mismatch", replace(source.candidate, keys=keys))

    def test_only_the_designated_backup_unit_can_capture_tenant_keys(self):
        source = self.authority
        backups = source.plan.shared.backups
        designated = next(b for b in backups if b.unit.unit_id == source.plan.keys.unit_id)
        second = replace(designated, unit=replace(designated.unit, unit_id="ordinary-unit"))
        source.change_shared(backups=(*backups, second))
        source.enroll()
        self.reject("key-binding-mismatch")

    def test_survival_restore_and_fence_proofs_bind_the_exact_scope_and_subject(self):
        source = self.authority
        for selector, code in (
            (("restore", ("keycloak-db",)), "asset-recovery-unproven"),
            (("survival", ("openbao-secondary",)), "asset-recovery-unproven"),
            (("rebuild", ("search-index",)), "asset-recovery-unproven"),
            (("fence-reissue", ("mail-authority",)), "fence-reissue-unproven"),
        ):
            original = source.evidence_records.pop(selector)
            with self.subTest(selector=selector):
                self.reject(code)
                source.evidence_records[selector] = replace(original, authority="unverified-owner")
                self.reject(code)
                source.evidence_records[selector] = replace(original, subject=(SCOPE, "wrong-scope"))
                self.reject(code)
            source.evidence_records[selector] = original

    def test_missing_and_conflicting_fence_owners_refuse(self):
        source = self.authority
        original = source.module_records["eventstore"].coverage
        source.change_module("eventstore", fences=())
        self.reject("fence-membership-mismatch")
        first = original.fences[0]
        source.change_module("eventstore", fences=(first, replace(first, authority_id="new", owner="other")))
        self.reject("conflicting-fence-owner")
        source.change_module("eventstore", fences=(first, replace(first, asset_id="event-db")))
        self.reject("duplicate-fence-authority")

    def test_backup_primary_class_owner_and_incidental_membership(self):
        source = self.authority
        original = source.module_records["eventstore"].coverage.backups[0]
        for changed, code in (
            (replace(original, primary_ids=("event-db", "event-live")), "mixed-unit-coverage"),
            (replace(original, primary_ids=("event-db", "keycloak-db")), "mixed-unit-coverage"),
            (replace(original, incidental_ids=("event-live",)), "invalid-incidental-state"),
            (replace(original, incidental_ids=("event-db",)), "invalid-unit-membership"),
            (replace(original, incidental_ids=("no-member",)), "invalid-unit-membership"),
            (replace(original, unit=replace(original.unit, position_ids=(ES.positionId, MEM.positionId))),
             "unit-position-mismatch"),
            (replace(original, primary_ids=("event-db",)), "missing-authoritative-backup"),
            (replace(original, unit=replace(original.unit, recovery_class=ri.LIVE)), "backup-class-refused"),
            (replace(original, unit=replace(original.unit, backup_kind="raw-snapshot")), "backup-kind-refused"),
            (replace(original, unit=replace(original.unit, custodian="eventstore")), "custody-not-independent"),
        ):
            with self.subTest(code=code):
                source.change_module("eventstore", backups=(changed,))
                self.reject(code)
        source.change_module("eventstore", backups=(original,))
        original_proof = source.evidence_records.pop(("discard", ("streams", "search-index")))
        self.reject("discard-unproven")
        source.evidence_records["discard", ("streams", "search-index")] = replace(
            original_proof, authority=original.unit.owner)
        self.reject("discard-unproven")

    def test_management_requires_distinct_scopes_units_and_evidence(self):
        source = Authority(management=True)
        self.verify(authority=source)
        original = source.plan.shared
        managed = {a.kind: a for a in original.assets if a.management_id is not None}
        app = managed["rancher-app"]
        native = managed["workload-native-data"]
        source.change_shared(assets=tuple(replace(a, instance_scope=app.instance_scope) if a == native else a
                                          for a in original.assets))
        self.reject("management-scope-conflict", authority=source)
        source.change_shared(assets=tuple(a for a in original.assets if a != native))
        self.reject("management-membership-mismatch", authority=source)

        app_backup = next(b for b in original.backups if b.unit.unit_id == "rancher-app")
        mixed = replace(app_backup, primary_ids=(app.asset_id, native.asset_id),
                        unit=replace(app_backup.unit, position_ids=(app.position_id, native.position_id)))
        source.change_shared(assets=original.assets,
                             backups=tuple(mixed if b == app_backup else b for b in original.backups))
        self.reject("management-unit-conflict", authority=source)
        source.change_shared(backups=original.backups)
        source.evidence_records["restore", (native.asset_id,)] = source.evidence_records["restore", (app.asset_id,)]
        self.reject("asset-recovery-unproven", authority=source)
        source.enroll()
        original_proof = source.evidence_records["restore", (native.asset_id,)]
        source.evidence_records["restore", (native.asset_id,)] = replace(
            original_proof, evidence_ref=source.evidence_records["restore", (app.asset_id,)].evidence_ref)
        self.reject("management-evidence-conflict", authority=source)

    def test_management_proof_references_cannot_be_reused_across_proof_kinds_or_scopes(self):
        source = Authority(management=True)
        for left, right in (
            (("restore", ("rancher-app",)), ("fence-reissue", ("authority-management-tls",))),
            (("fence-reissue", ("authority-management-tls",)),
             ("custody-deputy", ("authority-management-registration",))),
        ):
            with self.subTest(left=left, right=right):
                original = source.evidence_records[right]
                source.evidence_records[right] = replace(original, evidence_ref=source.evidence_records[left].evidence_ref)
                self.reject("management-evidence-conflict", authority=source)
                source.evidence_records[right] = original

    def test_management_custody_is_independent_for_every_required_authority(self):
        source = Authority(management=True)
        original = source.plan
        for deputy in (None, ADMIN):
            source.plan = replace(original, deputy=deputy)
            self.reject("management-deputy-unproven", authority=source)
        source.plan = original
        for kind in ri.MANAGEMENT_CUSTODY:
            for role in ("administrator", "deputy"):
                selector = "custody-" + role, ("authority-" + kind,)
                old = source.evidence_records.pop(selector)
                with self.subTest(kind=kind, role=role):
                    self.reject("management-custody-unproven", authority=source)
                    source.evidence_records[selector] = replace(old, authority="other-custodian")
                    self.reject("management-custody-unproven", authority=source)
                    boundary, custody = old.subject
                    source.evidence_records[selector] = replace(old, subject=(boundary, replace(
                        custody, fence=replace(custody.fence, procedure_ref="other-procedure"))))
                    self.reject("management-custody-unproven", authority=source)
                source.evidence_records[selector] = old
        admin_selector = "custody-administrator", ("authority-management-tls",)
        deputy_selector = "custody-deputy", ("authority-management-tls",)
        source.evidence_records[deputy_selector] = replace(
            source.evidence_records[deputy_selector], evidence_ref=source.evidence_records[admin_selector].evidence_ref)
        self.reject("management-evidence-conflict", authority=source)

    def enroll_solo(self):
        self.authority.plan = replace(self.authority.plan, single_operator_custody=(SOLO,))
        self.authority.enroll()

    def test_single_operator_requires_distinct_enrolled_access(self):
        self.enroll_solo()
        self.assertEqual(self.verify().single_operator_custody, (SOLO,))
        for bindings, code in (
            ((SOLO, SOLO), "invalid-single-operator-custody"),
            ((replace(SOLO, unit_id="unknown"),), "invalid-single-operator-custody"),
            ((replace(SOLO, operator="other"),), "single-operator-not-enrolled"),
            ((replace(SOLO, writer=ADMIN),), "custody-not-independent"),
            ((replace(SOLO, writer="custody"),), "custody-not-independent"),
            ((replace(SOLO, reader_credential_ref=SOLO.writer_credential_ref),), "custody-not-independent"),
            ((SOLO, replace(SOLO, unit_id="streams", writer_credential_ref=SOLO.reader_credential_ref)),
             "custody-not-independent"),
        ):
            with self.subTest(bindings=bindings):
                self.authority.plan = replace(self.authority.plan, single_operator_custody=bindings)
                self.reject(code)

    def test_single_operator_authority_and_cut_are_bound_into_projection(self):
        previous = self.authority.projection_proof
        self.enroll_solo()
        selector = "single-operator-custody", ("realm",)
        records = self.authority.evidence_records
        original = records.pop(selector)
        self.reject("single-operator-custody-unproven")
        records[selector] = replace(original, authority=ADMIN)
        self.reject("single-operator-custody-unproven")
        scope, (cut, backup, binding) = original.subject
        records[selector] = replace(original, subject=(scope, (replace(cut, evidence_ref="older"), backup, binding)))
        self.reject("single-operator-custody-unproven")
        records[selector] = original
        self.authority.projection_proof = previous
        self.reject("inventory-projection-unproven")

    def test_single_operator_does_not_replace_management_deputy(self):
        source = Authority(management=True)
        source.plan = replace(source.plan, single_operator_custody=(SOLO,))
        source.enroll()
        self.assertEqual(self.verify(authority=source).single_operator_custody, (SOLO,))
        source.plan = replace(source.plan, deputy=ADMIN)
        self.reject("management-deputy-unproven", authority=source)

    def test_single_operator_verifies_exact_isolated_restore_before_publication(self):
        self.enroll_solo()
        artifacts, custody, store = Artifacts(), Custody(), Store()
        recorder = rp.Recorder(VerifiedCuts(self.authority), artifacts, custody, store)
        proposal = rp.Proposal(POINT, POSITIONS, artifacts.chains)
        positions = tuple(sorted(POSITIONS, key=lambda p: p.positionId))
        view = rp.UnitView(rp.CutView(DECLARATION, RELEASE, positions), UNITS[1], artifacts.chains[1])
        subject = (view, SOLO, "independent-decrypt-realm")
        receipt = observed(subject, CHECKS, "custody", "restore-receipt")
        artifact = view.chain.artifacts[0]
        old = replace(artifact, version=replace(artifact.version, version_id="older"))
        old_view = replace(view, chain=replace(view.chain, artifacts=(old,)))
        self.assert_refusal("single-operator-restore-unproven", recorder.record, proposal)
        for result in (
            None,
            observed(subject, CHECKS, SOLO.writer, "restore-receipt"),
            observed(subject, CHECKS, "custody", subject[2]),
            observed((view, SOLO, "old-decrypt"), CHECKS, "custody", "restore-receipt"),
            observed((old_view, SOLO, subject[2]), CHECKS, "custody", "restore-receipt"),
            observed((view, replace(SOLO, writer="other"), subject[2]), CHECKS, "custody", "restore-receipt"),
            observed((replace(view, chain=artifacts.chains[0]), SOLO, subject[2]), CHECKS, "custody", "restore-receipt"),
            observed(subject, replace(CHECKS, isolated_restore_ref=CHECKS.read_only_access_ref),
                     "custody", "restore-receipt"),
        ):
            with self.subTest(result=result):
                custody.verified_restore = lambda *args: result
                self.assert_refusal("single-operator-restore-unproven", recorder.record, proposal)
                self.assertFalse(store.entries)
        for field in ("read_only_access_ref", "immutable_retention_ref", "isolated_restore_ref"):
            with self.subTest(field=field):
                checks = replace(CHECKS, **{field: ""})
                custody.verified_restore = lambda *args: observed(subject, checks, "custody", "restore-receipt")
                self.assert_refusal("invalid-reference", recorder.record, proposal)
                self.assertFalse(store.entries)
        custody.verified_restore = lambda *args: receipt if args == subject else None
        ref = recorder.record(proposal)
        raw = store.read_exact(ref).payload
        refs = {item["unit"]["unit_id"]: item["decrypt_ref"] for item in json.loads(raw)["units"]}
        self.assertEqual(refs["realm"], "restore-receipt")
        self.assertEqual(refs["streams"], "independent-decrypt-streams")
        self.assertNotIn(SOLO.reader_credential_ref.encode(), raw)
        self.assertNotIn(SOLO.writer_credential_ref.encode(), raw)

    def test_recorder_receives_only_verified_projection_and_refuses_matching_omission(self):
        source = Authority(management=True)
        cuts = VerifiedCuts(source)
        artifacts = Artifacts()
        backups = tuple(b.unit for b in source.candidate.coverage.backups)
        for unit in backups:
            if unit not in UNITS:
                artifacts.contents[obj(unit.unit_id)] = unit.unit_id.encode()
                artifacts.chains += (rp.Chain(unit.unit_id, (artifacts.identity(unit.unit_id),)),)
        artifacts.lineage = lambda view: (
            proof(view, view.unit.owner, "chain-" + view.unit.unit_id)
            if view.chain in artifacts.chains and view.unit in backups else None
        )
        store = Store()
        recorder = rp.Recorder(cuts, artifacts, Custody(), store)
        proposal = rp.Proposal(POINT, source.all_positions, artifacts.chains)
        ref = recorder.record(proposal)
        record = json.loads(store.read_exact(ref).payload)
        self.assertEqual(record["inventory_ref"], "verified-inventory")
        self.assertEqual(record["keys"]["unit_id"], "tenant-keys")
        self.assertEqual(record["keys"]["references_authority"], "key-lineage")
        self.assertEqual(record["keys"]["tombstone_authority"], "ops-tombstone-mirror")
        self.assertEqual(len(record["units"]), 7)
        store.forget(ref)

        omitted = "downstream-external-etcd"
        candidate = source.candidate
        coverage = candidate.coverage
        cuts.current_candidate = replace(candidate, coverage=replace(
            coverage, assets=tuple(a for a in coverage.assets if a.asset_id != omitted),
            positions=tuple(p for p in coverage.positions if p.positionId != omitted),
            backups=tuple(b for b in coverage.backups if b.unit.unit_id != omitted),
        ))
        incomplete = replace(proposal, positions=tuple(p for p in proposal.positions if p.positionId != omitted),
                             chains=tuple(c for c in proposal.chains if c.unit_id != omitted))
        self.assert_refusal("inventory-unavailable", recorder.record, incomplete)
        self.assertFalse(store.entries)
        cuts.current_candidate = candidate
        self.assert_refusal("position-inventory-mismatch", recorder.record, incomplete)
        self.assertFalse(store.entries)
