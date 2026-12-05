"""Synthetic authority fixtures. No provider, executor, or clock is qualified here."""

from contextlib import contextmanager
from dataclasses import dataclass, replace
from hashlib import sha256
from io import BytesIO
import json
import unittest

import recovery_point as rp


LOCK = "2026-01-01T00:00:00Z"
CUT = "2026-01-01T00:00:01Z"
VERIFIED = "2026-01-01T00:00:02Z"
PUBLISHED = "2026-01-01T00:00:03Z"
READ = "2026-01-01T00:00:04Z"
EFFECT = "2026-01-01T00:00:05Z"
PROD = rp.Target("production", "prod-a")
STAGING = rp.Target("staging", "stage-a")
KEY = rp.AttemptKey(PROD, "promotion-a", 7)
POINT = rp.CutKey(PROD, "cut-a")


def digest(value):
    return "sha256:" + sha256(value).hexdigest()


RELEASE = rp.Compatibility(digest(b"release"), digest(b"config"), digest(b"profile"))
STATE = rp.AttemptState(KEY, "r7", LOCK, None, "administrator-approval", RELEASE)
ES = rp.Position("events", "eventstore", "streams", "eventstore-position",
                 "authoritative-restore", "event-position-v1", "opaque:3", "at-cut")
MEM = rp.Position("register", "memories", "register", "memories-register-sequence",
                  "rebuild-only", "sequence-v1", "3", "before-cut")
LIVE = rp.Position("admission", "eventstore", "admission", "module-owned-position",
                   "live-authority-only", "admission-v1", "3", "at-cut")
KC = rp.Position("realm", "keycloak", "realm", "module-owned-position",
                 "authoritative-restore", "event-frontier-v1", "frontier-77", "before-cut")
BAO = rp.Position("keys", "openbao", "keys", "module-owned-position",
                  "authoritative-restore", "native-sequence-v1", "88", "at-cut")
POSITIONS = (ES, MEM, LIVE, KC, BAO)
UNITS = (
    rp.Unit("streams", "eventstore", "authoritative-restore", ("events",), "native", "wal-v1", "custody"),
    rp.Unit("realm", "keycloak", "authoritative-restore", ("realm",), "native", "pg-v1", "custody"),
    rp.Unit("tenant-keys", "openbao", "authoritative-restore", ("keys",), "allowlisted-file-metadata",
            "escrow-v1", "custody"),
)
LIVE_KEY = rp.Generation("tenant-1", "gen-5", "lineage-a")
ERASED_KEY = rp.Generation("tenant-1", "gen-4", "lineage-a")
ERASURE = rp.Erasure(ERASED_KEY, "tombstone-gen-4")


def obj(name):
    return rp.ObjectVersion("offsite", name, "v1")


def proof(subject, authority, ref):
    return rp.Proof(subject, authority, ref)


def observed(subject, value, authority, ref):
    return proof((subject, value), authority, ref), value


def unavailable(*args):
    raise OSError("raw-secret-must-not-leak")


class CutSource:
    def __init__(self, declaration):
        self.declared = declaration
        self.descriptors = tuple(rp.PositionDescriptor(**{k: getattr(p, k) for k in rp.DESCRIPTOR})
                                 for p in POSITIONS)
        self.units = UNITS
        self.compatibility = RELEASE
        self.erasures = (ERASURE,)
        self.references = (LIVE_KEY, ERASED_KEY)
        self.max_lag_ms = 80
        self.lag_ms = 80

    def declaration(self, key):
        return self.declared

    def inventory(self, key):
        return rp.Inventory(self.declared, self.compatibility, self.descriptors, self.units,
                            "tenant-keys", "key-lineage", "surviving-mirror", "inventory-a")

    def position(self, cut, position):
        if position not in POSITIONS or cut.declaration != self.declared or cut.compatibility != RELEASE:
            return None
        return proof((cut, position), position.ownerModule, f"proof-{position.positionId}")

    def memories(self, cut):
        return observed(cut, rp.MemoriesPopulation("population-abc", "register"), "memories", "memories-proof")

    def key_references(self, cut):
        return observed(cut, self.references, "key-lineage", "key-refs")

    def current_erasures(self, cut):
        return observed(cut, self.erasures, "surviving-mirror", "tombstone-proof")

    def lag_policy(self, target):
        return rp.LagPolicy(self.declared.key.target, "approved-lag", self.max_lag_ms)

    def export_frontier(self, cut, policy):
        frontier = rp.ExportFrontier("approved-lag", "durable-frontier", self.lag_ms)
        return observed((cut, policy), frontier, "keycloak", "export-proof")

    def now(self):
        return VERIFIED


class Artifacts:
    def __init__(self):
        self.contents = {obj(name): name.encode() for name in ("full", "increment", "realm", "tenant-keys")}
        self.chains = (
            rp.Chain("streams", tuple(self.identity(name) for name in ("full", "increment"))),
            rp.Chain("realm", (self.identity("realm"),)),
            rp.Chain("tenant-keys", (self.identity("tenant-keys"),)),
        )

    def identity(self, name):
        version = obj(name)
        return rp.Artifact(version, digest(self.contents[version]))

    def lineage(self, view):
        if view.chain not in self.chains or view.unit not in UNITS:
            return None
        return proof(view, view.unit.owner, f"verified-chain-{view.unit.unit_id}")

    def open_exact(self, version):
        return BytesIO(self.contents[version])


class Custody:
    def __init__(self):
        self.generations = (LIVE_KEY,)

    def test_decrypt(self, view):
        return proof(view, "custody", f"independent-decrypt-{view.unit.unit_id}")

    def backup_coverage(self, view):
        return observed(view, self.generations, "custody", "verified-key-escrow")


class Store:
    def __init__(self):
        self.entries = {}
        self.dependencies = {}
        self.published_at = PUBLISHED
        self.read_at = READ
        self.before_read = lambda: None

    def publish(self, key, payload, dependencies):
        ref = rp.PointRef(key, obj(f"{key.target.instance_id}-{key.cut_id}"), digest(payload))
        if key in self.entries and self.entries[key] != (ref, payload):
            return None
        self.entries[key] = (ref, payload)
        self.dependencies[ref] = dependencies
        return ref

    def read_exact(self, ref):
        self.before_read()
        if ref.key not in self.entries:
            return None
        stored, payload = self.entries[ref.key]
        return rp.StoredPoint(stored, payload, self.dependencies[stored], self.published_at, self.read_at)

    def forget(self, ref):
        del self.entries[ref.key]
        del self.dependencies[ref]


class Boundary:
    def __init__(self, store):
        self.store = store
        self.state = STATE
        self.inside = False
        self.before_commit = lambda: None
        self.pins = set()
        self.effect_at = EFFECT

    @contextmanager
    def serialize(self, attempt):
        assert not self.inside
        self.inside = True
        try:
            yield self
        finally:
            self.inside = False

    def current(self):
        assert self.inside
        return self.state

    def commit_first_mutation(self, expected, point, confirmed_at, mutation):
        assert self.inside
        self.before_commit()
        if (self.state != expected or point not in self.store.dependencies
                or rp.timestamp(confirmed_at) >= rp.timestamp(self.effect_at)):
            raise OSError("fence rejected")
        self.pins.add(point)
        self.state = replace(self.state, revision="next", first_mutation_at=self.effect_at)
        return rp.FirstMutationCommit(expected.key, point, self.effect_at, mutation())


class Case(unittest.TestCase):
    def assert_refusal(self, code, operation, *args):
        with self.assertRaises(rp.Refusal) as failure:
            operation(*args)
        self.assertEqual(code, str(failure.exception))


class RecorderCase(Case):
    def init_fixture(self, declaration=None):
        self.cuts = CutSource(declaration or rp.CutDeclaration(POINT, rp.PERIODIC, CUT, None, "cut-evidence"))
        self.artifacts = Artifacts()
        self.custody = Custody()
        self.store = Store()
        self.boundary = Boundary(self.store)
        self.recorder = rp.Recorder(self.cuts, self.artifacts, self.custody, self.store)
        self.proposal = rp.Proposal(self.cuts.declared.key, POSITIONS, self.artifacts.chains)


class RecordingTests(RecorderCase):
    def setUp(self):
        self.init_fixture()

    def reject(self, code, proposal=None):
        self.assert_refusal(code, self.recorder.record, proposal or self.proposal)
        self.assertFalse(self.store.entries)

    def test_complete_cut_retains_exact_identities_and_proofs(self):
        ref = self.recorder.record(self.proposal)
        payload = self.store.read_exact(ref).payload
        record = json.loads(payload)
        self.assertEqual(ref.sha256, digest(payload))
        self.assertEqual(record["contractVersion"], rp.VERSION)
        self.assertEqual(record["recoveryHookVersion"], rp.HOOK_VERSION)
        self.assertEqual("cut-a", record["cut"]["cutId"])
        self.assertEqual({"admission", "events", "realm", "register", "keys"},
                         {p["positionId"] for p in record["cut"]["positions"]})
        self.assertEqual({"release_id": RELEASE.release_id, "configuration_digest": RELEASE.configuration_digest,
                          "profile_digest": RELEASE.profile_digest}, record["compatibility"])
        self.assertEqual("population-abc", record["memories"]["population_id"])
        self.assertEqual("register", record["memories"]["sequence_position_id"])
        self.assertEqual("durable-frontier", record["keycloak_frontier"]["frontier_ref"])
        self.assertEqual(80, record["keycloak_policy"]["max_lag_ms"])
        self.assertEqual(80, record["keycloak_frontier"]["lag_ms"])
        self.assertEqual("gen-5", record["keys"]["covered"][0]["generation_id"])
        self.assertEqual("tombstone-gen-4", record["keys"]["erased"][0]["tombstone_ref"])
        streams = next(x for x in record["units"] if x["unit"]["unit_id"] == "streams")
        self.assertEqual(["full", "increment"],
                         [x["version"]["object_id"] for x in streams["chain"]["artifacts"]])
        self.assertEqual("independent-decrypt-streams", streams["decrypt_ref"])
        self.assertEqual(frozenset(self.artifacts.contents), self.store.dependencies[ref])
        reordered = replace(self.proposal, positions=tuple(reversed(self.proposal.positions)),
                            chains=tuple(reversed(self.proposal.chains)))
        self.assertEqual(ref, self.recorder.record(reordered))

    def test_manifest_and_position_refusals(self):
        extra = replace(KC, positionId="extra", scope="extra")
        cases = (
            ("invalid-cut", (ES, MEM, KC, BAO)),
            ("position-inventory-mismatch", POSITIONS + (extra,)),
            ("position-inventory-mismatch", (ES, MEM, LIVE, KC)),
            ("duplicate-position-id", POSITIONS + (ES,)),
            ("duplicate-position-scope", POSITIONS + (replace(ES, positionId="overlap"),)),
            ("position-inventory-mismatch", tuple(replace(p, encoding="wrong") if p == ES else p for p in POSITIONS)),
            ("position-unproven", tuple(replace(p, value="wrong") if p == ES else p for p in POSITIONS)),
            ("position-unproven", tuple(replace(p, relationToCut="before-cut") if p == ES else p for p in POSITIONS)),
        )
        for code, observed_positions in cases:
            with self.subTest(code=code, positions=observed_positions):
                self.reject(code, replace(self.proposal, positions=observed_positions))

    def test_proposal_cannot_replace_verified_artifacts_after_a_check(self):
        first, *rest = self.proposal.chains
        self.reject("invalid-point-input", replace(self.proposal,
                    chains=(replace(first, artifacts=list(first.artifacts)), *rest)))

    def test_independent_inventory_cannot_be_missing_or_from_another_cut(self):
        with self.subTest("missing"):
            self.cuts.inventory = lambda key: None
            self.reject("inventory-binding-mismatch")
        self.init_fixture()
        original = self.cuts.inventory
        self.cuts.inventory = lambda key: replace(original(key), declaration=replace(self.cuts.declared, cut_at=LOCK))
        self.reject("inventory-binding-mismatch")
        self.init_fixture()
        self.cuts.descriptors += (self.cuts.descriptors[0],)
        self.reject("duplicate-inventory-position")

    def test_release_config_profile_and_memories_are_bound(self):
        for field in ("release_id", "configuration_digest", "profile_digest"):
            with self.subTest(field=field):
                self.init_fixture()
                self.cuts.compatibility = replace(RELEASE, **{field: digest(b"wrong")})
                self.reject("position-unproven")
        self.init_fixture()
        self.cuts.memories = lambda cut: observed(cut, rp.MemoriesPopulation("other", "events"), "memories", "proof")
        self.reject("memories-unproven")
        self.cuts.memories = lambda cut: None
        self.reject("memories-unproven")

    def test_unit_membership_and_native_or_allowlisted_chains(self):
        chains = self.proposal.chains
        for code, provided in (
            ("unit-inventory-mismatch", chains[:2]),
            ("unit-inventory-mismatch", chains + (replace(chains[0], unit_id="extra"),)),
            ("duplicate-chain", chains + (chains[0],)),
            ("empty-chain", (replace(chains[0], artifacts=()),) + chains[1:]),
            ("duplicate-artifact-version", (replace(chains[0], artifacts=chains[0].artifacts * 2),) + chains[1:]),
            ("chain-unproven", (replace(chains[0], artifacts=chains[0].artifacts[1:]),) + chains[1:]),
            ("chain-unproven", (replace(chains[0], artifacts=chains[0].artifacts[::-1]),) + chains[1:]),
        ):
            with self.subTest(code=code):
                self.reject(code, replace(self.proposal, chains=provided))
        self.cuts.units = (replace(UNITS[0], backup_kind="raw-volume-snapshot"),) + UNITS[1:]
        self.reject("backup-kind-refused")
        self.cuts.units = (replace(UNITS[0], position_ids=("register",)),) + UNITS[1:]
        self.reject("unit-position-mismatch")

    def test_exact_bytes_and_independent_decrypt_are_required(self):
        self.artifacts.contents[obj("full")] = b"corrupt"
        self.reject("artifact-checksum-mismatch")
        self.init_fixture()
        del self.artifacts.contents[obj("increment")]
        self.reject("artifact-unavailable")
        self.init_fixture()
        self.custody.test_decrypt = lambda view: None
        self.reject("decrypt-unproven")
        self.custody.test_decrypt = lambda view: proof(view, view.unit.owner, "not-independent")
        self.reject("decrypt-unproven")
        self.cuts.units = (replace(UNITS[0], custodian=UNITS[0].owner),) + UNITS[1:]
        self.reject("custody-not-independent")

    def test_key_coverage_requires_current_tombstone_and_known_lineage(self):
        self.cuts.erasures = ()
        self.reject("unexplained-key-omission")
        self.cuts.erasures = (replace(ERASURE, generation=replace(ERASED_KEY, lineage_id="unknown")),)
        self.reject("key-lineage-mismatch")
        self.cuts.erasures = (ERASURE,)
        self.custody.generations = (replace(LIVE_KEY, lineage_id="other"),)
        self.reject("key-lineage-mismatch")
        self.custody.generations = (LIVE_KEY, ERASED_KEY, LIVE_KEY)
        self.reject("duplicate-key-generation")
        self.custody.generations = (LIVE_KEY, ERASED_KEY)
        self.cuts.current_erasures = unavailable
        self.reject("tombstone-authority-unavailable")

    def test_an_archived_generation_is_never_restorable_when_erased(self):
        self.custody.generations = (LIVE_KEY, ERASED_KEY)
        record = json.loads(self.store.read_exact(self.recorder.record(self.proposal)).payload)
        self.assertEqual(["gen-5"], [row["generation_id"] for row in record["keys"]["covered"]])
        self.assertEqual(["gen-4"], [row["generation"]["generation_id"] for row in record["keys"]["erased"]])

    def test_ratified_policy_and_durable_frontier_are_both_required(self):
        for lag, code in ((81, "export-lag-exceeded"), (-1, "export-unproven"), (True, "export-unproven"),
                          (float("inf"), "export-unproven")):
            with self.subTest(lag=lag):
                self.cuts.lag_ms = lag
                self.reject(code)
        self.cuts.export_frontier = lambda cut, policy: None
        self.reject("export-unproven")
        self.cuts.lag_policy = lambda target: None
        self.reject("lag-policy-unavailable")

    def test_owner_proofs_cannot_be_substituted_across_subjects(self):
        def incorrect_frontier(cut, policy):
            stale = replace(policy, max_lag_ms=policy.max_lag_ms + 1)
            return observed((cut, stale), rp.ExportFrontier(policy.policy_ref, "observed", 0), "keycloak", "proof")

        self.cuts.export_frontier = incorrect_frontier
        self.reject("export-unproven")
        self.init_fixture()
        self.cuts.current_erasures = lambda cut: observed(cut, (ERASURE,), "restored-register", "proof")
        self.reject("tombstone-authority-unavailable")
        self.init_fixture()
        self.custody.backup_coverage = lambda unit: observed(replace(unit, chain=self.artifacts.chains[0]),
                                                             (LIVE_KEY,), "custody", "proof")
        self.reject("key-backup-unproven")

    def test_lost_ack_and_failed_readback_never_return_usable_reference(self):
        original = self.store.publish

        def lost_ack(*args):
            original(*args)
            unavailable()
        self.store.publish = lost_ack
        self.assert_refusal("point-publication-unconfirmed", self.recorder.record, self.proposal)
        self.assertIn(POINT, self.store.entries)
        self.store.publish = original
        read = self.store.read_exact
        self.store.read_exact = lambda ref: None
        self.assert_refusal("point-unconfirmed", self.recorder.record, self.proposal)
        self.store.read_exact = lambda ref: replace(read(ref), payload=b"wrong")
        self.assert_refusal("point-unconfirmed", self.recorder.record, self.proposal)
        self.store.read_exact = lambda ref: replace(read(ref), dependencies=frozenset())
        self.assert_refusal("point-unconfirmed", self.recorder.record, self.proposal)
        self.store.read_exact = read
        self.store.read_at = LOCK
        self.assert_refusal("invalid-point-timeline", self.recorder.record, self.proposal)

    def test_adapter_reconciles_exact_bytes_after_lost_ack_and_readback(self):
        requests = []
        lost_readbacks = []

        class ReconcilingStore(Store):
            def reconcile(self, ref, key, payload, dependencies):
                receipt = super().read_exact(ref)
                if (receipt.ref == ref and ref.key == key and ref.sha256 == digest(payload)
                        and receipt.payload == payload and receipt.dependencies == dependencies):
                    return receipt
                return None

            def publish(self, key, payload, dependencies):
                requests.append((key, payload, dependencies))
                try:
                    super().publish(key, payload, dependencies)
                    unavailable()  # The response was lost after committing.
                except OSError:
                    ref, _ = self.entries[key]
                    receipt = self.reconcile(ref, key, payload, dependencies)
                    return receipt.ref if receipt else None

            def read_exact(self, ref):
                try:
                    lost_readbacks.append(ref)
                    unavailable()
                except OSError:
                    return self.reconcile(ref, *requests[-1])

        store = ReconcilingStore()
        ticks = iter((VERIFIED, PUBLISHED))
        self.cuts.now = lambda: next(ticks)
        recorder = rp.Recorder(self.cuts, self.artifacts, self.custody, store)
        ref = recorder.record(self.proposal)
        self.assertEqual([ref], lost_readbacks)
        self.assertEqual([(POINT, store.entries[POINT][1], store.dependencies[ref])], requests)
        self.assertEqual(VERIFIED, json.loads(requests[0][1])["verified_at"])
        self.assertEqual(PUBLISHED, next(ticks))

    def test_extended_and_nested_authority_records_are_refused_before_publish(self):
        @dataclass(frozen=True)
        class ExtendedCompatibility(rp.Compatibility):
            credentials: str = "fixture-secret"

        @dataclass(frozen=True)
        class ExtendedTarget(rp.Target):
            credentials: str = "fixture-secret"

        @dataclass(frozen=True)
        class ExtendedPopulation(rp.MemoriesPopulation):
            credentials: str = "fixture-secret"

        @dataclass(frozen=True)
        class ExtendedGeneration(rp.Generation):
            credentials: str = "fixture-secret"

        def extend_generation():
            generation = ExtendedGeneration(ERASED_KEY.tenant_id, ERASED_KEY.generation_id, ERASED_KEY.lineage_id)
            self.cuts.references = (LIVE_KEY, generation)
            self.cuts.erasures = (replace(ERASURE, generation=generation),)

        cases = (
            ("invalid-compatibility", lambda: setattr(self.cuts, "compatibility", ExtendedCompatibility(
                RELEASE.release_id, RELEASE.configuration_digest, RELEASE.profile_digest))),
            ("lag-policy-unavailable", lambda: setattr(self.cuts, "lag_policy", lambda target: rp.LagPolicy(
                ExtendedTarget(target.environment_id, target.instance_id), "approved-lag", 80))),
            ("memories-unproven", lambda: setattr(self.cuts, "memories", lambda cut: observed(
                cut, ExtendedPopulation("population-abc", "register"), "memories", "memories-proof"))),
            ("invalid-key-coverage", extend_generation),
            ("invalid-reference", lambda: setattr(self.cuts, "erasures", (replace(ERASURE, tombstone_ref=LIVE_KEY),))),
        )
        for code, change in cases:
            with self.subTest(code=code):
                self.init_fixture()
                publications = []
                self.store.publish = lambda *request: publications.append(request)
                change()
                self.reject(code)
                self.assertEqual([], publications)
                self.assertFalse(self.store.dependencies)

    def test_immutable_conflict_refused(self):
        ref = self.recorder.record(self.proposal)
        self.cuts.now = lambda: PUBLISHED
        self.assert_refusal("point-publication-unconfirmed", self.recorder.record, self.proposal)
        self.assertEqual(ref, self.store.read_exact(ref).ref)


class ExecutorTests(RecorderCase):
    def setUp(self):
        self.init_fixture(rp.CutDeclaration(POINT, rp.RETAINED_DATA, CUT, KEY, "attested-post-lock"))

    def record_attempt(self):
        return self.recorder.record_for_attempt(self.proposal, KEY, self.boundary)

    def activate(self, ref, mutation):
        return rp.execute_first_mutation(self.boundary, self.store, KEY, ref, mutation)

    def test_bound_post_lock_record_is_committed_with_first_effect(self):
        ref = self.record_attempt()
        effects = []
        self.assertNotIn(ref, self.boundary.pins)
        self.assertEqual("effect-result", self.activate(ref, lambda: effects.append("one") or "effect-result"))
        self.assertEqual(["one"], effects)
        self.assertIn(ref, self.boundary.pins)
        self.assert_refusal("attempt-already-mutated", self.activate, ref, lambda: effects.append("two"))
        self.assert_refusal("attempt-already-mutated", self.record_attempt)
        self.assertEqual(["one"], effects)

    def test_recorder_refuses_wrong_attempt_and_non_post_lock_cut(self):
        for declaration, code in (
            (replace(self.cuts.declared, cut_at=LOCK), "point-not-post-lock"),
            (replace(self.cuts.declared, cut_at="2025-12-31T23:59:59Z"), "point-not-post-lock"),
            (replace(self.cuts.declared, purpose=rp.PERIODIC, attempt=None), "attempt-binding-mismatch"),
            (replace(self.cuts.declared, attempt=replace(KEY, epoch=6)), "attempt-binding-mismatch"),
            (replace(self.cuts.declared, attempt=replace(KEY, attempt_id="other")), "attempt-binding-mismatch"),
            (replace(self.cuts.declared, key=replace(POINT, target=replace(PROD, instance_id="other"))),
             "attempt-binding-mismatch"),
        ):
            with self.subTest(declaration=declaration):
                self.init_fixture(declaration)
                self.assert_refusal(code, self.record_attempt)
                self.assertFalse(self.store.entries)

    def test_no_attempt_bound_points_through_periodic_entry(self):
        self.assert_refusal("attempt-binding-required", self.recorder.record, self.proposal)

    def test_executor_rejects_periodic_stale_epoch_cross_attempt_prelock_and_wrong_instance(self):
        retained = self.cuts.declared
        other = replace(PROD, instance_id="other-prod")
        bad = (
            (replace(retained, purpose=rp.PERIODIC, attempt=None), "attempt-binding-mismatch"),
            (replace(retained, attempt=replace(KEY, epoch=6)), "attempt-binding-mismatch"),
            (replace(retained, attempt=replace(KEY, attempt_id="other-attempt")), "attempt-binding-mismatch"),
            (replace(retained, cut_at=LOCK), "point-not-post-lock"),
            (replace(retained, key=replace(POINT, target=other), attempt=replace(KEY, target=other)),
             "attempt-binding-mismatch"),
        )
        for declaration, code in bad:
            with self.subTest(declaration=declaration):
                self.init_fixture(declaration)
                if declaration.attempt is None:
                    ref = self.recorder.record(self.proposal)
                else:
                    # Produce a real confirmed record under the historical authority,
                    # then present it to the current executor.
                    self.boundary.state = replace(STATE, key=declaration.attempt, acquired_at="2025-12-31T23:59:58Z")
                    ref = self.recorder.record_for_attempt(self.proposal, declaration.attempt, self.boundary)
                self.boundary.state = STATE
                self.assert_refusal(code, self.activate, ref, lambda: self.fail("unexpected effect"))
                self.assertFalse(self.boundary.pins)

    def test_missing_holder_changed_restore_binding_or_missing_point_refuses(self):
        ref = self.record_attempt()
        self.boundary.state = None
        self.assert_refusal("attempt-binding-mismatch", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.boundary.state = replace(STATE, restore_compatibility=replace(RELEASE, profile_digest=digest(b"bad")))
        self.assert_refusal("attempt-restore-mismatch", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.boundary.state = STATE
        self.store.forget(ref)
        self.assert_refusal("point-unavailable", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.boundary.current = unavailable
        self.assert_refusal("attempt-authority-unavailable", self.activate, ref, lambda: self.fail("unexpected effect"))

    def test_takeover_during_readback_and_at_effect_boundary_cannot_commit(self):
        ref = self.record_attempt()
        successor = replace(STATE, key=replace(KEY, epoch=8))
        self.store.before_read = lambda: setattr(self.boundary, "state", successor)
        self.assert_refusal("attempt-binding-mismatch", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.store.before_read = lambda: None
        self.boundary.state = STATE
        self.boundary.before_commit = lambda: setattr(self.boundary, "state", successor)
        self.assert_refusal("first-mutation-unconfirmed", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.assertFalse(self.boundary.pins)

    def test_effect_boundary_fences_concurrent_deletion_and_premature_effect(self):
        ref = self.record_attempt()
        self.boundary.effect_at = READ
        self.assert_refusal("first-mutation-unconfirmed", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.boundary.effect_at = EFFECT
        self.boundary.before_commit = lambda: self.store.forget(ref)
        self.assert_refusal("first-mutation-unconfirmed", self.activate, ref, lambda: self.fail("unexpected effect"))
        self.assertFalse(self.boundary.pins)

    def test_unconfirmed_effect_is_not_success(self):
        ref = self.record_attempt()
        self.boundary.commit_first_mutation = lambda *_: None
        self.assert_refusal("first-mutation-unconfirmed", self.activate, ref, lambda: self.fail("unexpected effect"))


class References:
    def __init__(self, snapshot):
        self.state = snapshot
        self.before_delete = lambda: None
        self.deleted = None

    def snapshot(self):
        return self.state

    def delete_if_current(self, revision, deletion):
        self.before_delete()
        if self.state.revision != revision:
            return None
        self.deleted = deletion
        return deletion


class PruningTests(Case):
    def setUp(self):
        def point(name, *deps):
            return rp.RetainedPoint(rp.PointRef(rp.CutKey(STAGING, name), obj(name), digest(name.encode())),
                                    frozenset(obj(d) for d in deps))

        self.first = point("earliest", "shared-base", "old-only", "first-private")
        self.next = point("rerun", "shared-base", "old-only", "rerun-private")
        self.last = point("later", "shared-base", "later-private")
        self.snapshot = rp.ReferenceSnapshot("rev-1", (self.first, self.next, self.last), (), ())
        self.authority = References(self.snapshot)

    def test_unreferenced_delete_keeps_transitive_ancestors_of_all_retained_points(self):
        result = rp.prune(self.authority, (self.first.ref, self.next.ref))
        self.assertEqual(rp.Deletion(frozenset((self.next.ref, self.first.ref)),
                                    frozenset(obj(x) for x in ("old-only", "first-private", "rerun-private"))),
                         result)
        self.assertEqual(result, self.authority.deleted)

    def test_all_reference_kinds_skip_pinned_points_and_prune_eligible_ones(self):
        for kind in ("open-recovery", "pending-named-recovery", "unadopted-staging-reset"):
            with self.subTest(kind=kind):
                self.authority.deleted = None
                self.authority.state = replace(self.snapshot, pins=(rp.Pin(kind, self.first.ref),))
                self.assertEqual(rp.Deletion(frozenset(), frozenset()),
                                 rp.prune(self.authority, (self.first.ref,)))
                self.assertIsNone(self.authority.deleted)
                self.assertEqual(rp.Deletion(frozenset((self.next.ref,)), frozenset((obj("rerun-private"),))),
                                 rp.prune(self.authority, (self.first.ref, self.next.ref)))

    def test_same_candidate_rerun_retains_earliest_since_verified_reset(self):
        window = rp.StagingWindow(STAGING, RELEASE.release_id, LOCK, "verified-reset", (
            rp.StagingPrewrite(self.next.ref, VERIFIED), rp.StagingPrewrite(self.first.ref, CUT),
        ))
        self.authority.state = replace(self.snapshot, staging=(window,))
        self.assertEqual(rp.Deletion(frozenset(), frozenset()), rp.prune(self.authority, (self.first.ref,)))
        result = rp.prune(self.authority, (self.next.ref,))
        self.assertEqual(frozenset((obj("rerun-private"),)), result.artifacts)
        self.authority.state = replace(self.snapshot, revision="rev-2")
        self.assertEqual(frozenset((self.first.ref,)), rp.prune(self.authority, (self.first.ref,)).points)

    def test_pruned_later_prewrites_may_remain_in_history_but_missing_earliest_refuses(self):
        window = rp.StagingWindow(STAGING, RELEASE.release_id, LOCK, "verified-reset", (
            rp.StagingPrewrite(self.first.ref, CUT), rp.StagingPrewrite(self.next.ref, VERIFIED),
        ))
        self.authority.state = replace(self.snapshot, retained=(self.first, self.last), staging=(window,))
        self.assertEqual(frozenset((self.last.ref,)), rp.prune(self.authority, (self.last.ref,)).points)
        self.authority.state = replace(self.snapshot, retained=(self.last,), staging=(window,))
        self.assert_refusal("inconsistent-references", rp.prune, self.authority, (self.last.ref,))

    def test_unknown_stale_or_concurrently_changed_references_cannot_delete(self):
        self.authority.state = None
        self.assert_refusal("references-unavailable", rp.prune, self.authority, (self.first.ref,))
        self.authority.state = replace(self.snapshot, pins=(rp.Pin("unknown-kind", self.first.ref),))
        self.assert_refusal("inconsistent-references", rp.prune, self.authority, (self.first.ref,))
        self.authority.state = self.snapshot
        self.authority.before_delete = lambda: setattr(self.authority, "state", replace(
            self.snapshot, revision="rev-2", pins=(rp.Pin("open-recovery", self.first.ref),)))
        self.assert_refusal("deletion-unconfirmed", rp.prune, self.authority, (self.first.ref,))
        self.assertIsNone(self.authority.deleted)

    def test_staging_windows_disagreeing_about_last_verified_reset_refuse(self):
        first = rp.StagingWindow(STAGING, RELEASE.release_id, LOCK, "verified-reset",
                                 (rp.StagingPrewrite(self.first.ref, CUT),))
        second = rp.StagingWindow(STAGING, digest(b"next release"), CUT, "other-reset",
                                  (rp.StagingPrewrite(self.next.ref, VERIFIED),))
        self.authority.state = replace(self.snapshot, staging=(first, second))
        self.assert_refusal("inconsistent-references", rp.prune, self.authority, (self.last.ref,))
        self.assertIsNone(self.authority.deleted)

    def test_staging_windows_must_agree_on_exact_cut_version_and_instant(self):
        correct = rp.StagingPrewrite(self.first.ref, CUT)
        first = rp.StagingWindow(STAGING, RELEASE.release_id, LOCK, "verified-reset",
                                 (correct, rp.StagingPrewrite(self.next.ref, VERIFIED)))
        second = rp.StagingWindow(STAGING, digest(b"next release"), LOCK, "verified-reset",
                                  (correct, rp.StagingPrewrite(self.last.ref, "2026-01-01T00:00:00.5Z")))
        for incorrect in (replace(correct, cut_at=PUBLISHED),
                          replace(correct, point=replace(correct.point, sha256=digest(b"different metadata")))):
            with self.subTest(incorrect=incorrect):
                self.authority.state = replace(self.snapshot, staging=(
                    replace(first, prewrites=(incorrect, first.prewrites[1])), second,
                ))
                self.assert_refusal("inconsistent-references", rp.prune, self.authority, (self.first.ref,))
                self.assertIsNone(self.authority.deleted)
        equivalent = replace(correct, cut_at="2025-12-31T19:00:01-05:00")
        self.authority.state = replace(self.snapshot, staging=(
            first, replace(second, prewrites=(equivalent, second.prewrites[1])),
        ))
        self.assertEqual(frozenset((self.next.ref,)), rp.prune(self.authority, (self.first.ref, self.next.ref)).points)


if __name__ == "__main__":
    unittest.main()
