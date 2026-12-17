"""Unit tests proving all Story 4.30 offline preflight verification checks."""

from __future__ import annotations

from copy import deepcopy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

try:
    from preflight import verify_preflight as vp
except ImportError:
    import verify_preflight as vp


HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parents[2]


def _write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


class PreflightChecks(unittest.TestCase):
    def _build_synthetic_workspace(self) -> tuple[Path, dict]:
        """Create an isolated temporary repo copy with a complete synthetic 12-binding manifest."""
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        draft = vp.load_json_file(HERE / "attempt-manifest.draft.json")

        # Copy every checked-in pinned input into the disposable synthetic workspace.
        for rel_path in draft["pinnedInputs"]:
            src = REPO_ROOT / rel_path
            dst = root / rel_path
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)

        # Create synthetic provider adapter / monitor artifacts in the disposable workspace.
        synthetic_artifacts = {
            "synthetic/source-hook-adapter.json": {"adapter": "synthetic-keycloak-jpa-barrier", "version": "0.1-synth"},
            "synthetic/exporter-integrated.json": {"exporter": "synthetic-integrated-candidate", "version": "0.1-synth"},
            "synthetic/s3-sink-adapter.json": {"adapter": "synthetic-s3-versioned-cas", "version": "0.1-synth"},
            "synthetic/monitor-tool.json": {"monitor": "synthetic-readonly-observer", "version": "0.1-synth"},
        }
        artifact_digests: dict[str, str] = {}
        for rel_path, content in synthetic_artifacts.items():
            target = root / rel_path
            _write_json(target, content)
            artifact_digests[rel_path] = vp.sha256_bytes(target.read_bytes())

        # Populate a valid appointed read-only monitor record distinct from exporter and checkpoint publisher.
        monitor_rel = draft["monitorAppointment"]["requestPath"]
        monitor = vp.load_json_file(root / monitor_rel)
        monitor["status"] = "APPOINTED"
        monitor["appointedOwner"] = "synthetic-independent-monitor-owner"
        monitor["scopedPrincipal"] = "sp:hx419:readonly-monitor"
        monitor["credentialReference"] = "ref:vault/hx419/synth-run-001/monitor-ro"
        monitor["appointmentEvidence"] = {
            "reference": "synthetic/monitor-tool.json",
            "sha256": artifact_digests["synthetic/monitor-tool.json"],
        }
        monitor["distinctFrom"]["disallowedOwners"] = [
            "synthetic-exporter-owner",
            "synthetic-checkpoint-publisher-owner",
        ]
        monitor["distinctFrom"]["disallowedPrincipals"] = [
            "sp:hx419:exporter-writer",
            "sp:hx419:checkpoint-publisher",
            "sp:hx419:operator",
            "sp:hx419:cleanup",
        ]
        _write_json(root / monitor_rel, monitor)

        manifest = deepcopy(draft)
        manifest["runId"] = "hx419-synth-run-001"
        manifest["attemptId"] = "attempt-001"
        manifest["freezeStatus"] = "WITHHELD_INCOMPLETE_EVIDENCE"
        manifest["frozenManifestSha256"] = None

        # Refresh pinned inputs with updated monitor appointment and synthetic provider artifacts.
        manifest["pinnedInputs"][monitor_rel] = vp.sha256_bytes((root / monitor_rel).read_bytes())
        manifest["pinnedInputs"].update(artifact_digests)

        manifest["monitorAppointment"]["status"] = "APPOINTED"
        manifest["monitorAppointment"]["appointedOwner"] = monitor["appointedOwner"]
        manifest["monitorAppointment"]["scopedPrincipal"] = monitor["scopedPrincipal"]

        manifest["principals"] = {
            "operator": {"owner": "synthetic-platform-maintainer", "principal": "sp:hx419:operator"},
            "exporter": {"owner": "synthetic-exporter-owner", "principal": "sp:hx419:exporter-writer"},
            "checkpointPublisher": {
                "owner": "synthetic-checkpoint-publisher-owner",
                "principal": "sp:hx419:checkpoint-publisher",
            },
            "independentMonitor": {
                "owner": "synthetic-independent-monitor-owner",
                "principal": "sp:hx419:readonly-monitor",
            },
            "cleanupOwner": {"owner": "synthetic-cleanup-owner", "principal": "sp:hx419:cleanup"},
        }

        manifest["providerIdentities"] = {
            "source": {
                "id": "synthetic-keycloak-26.6.4-postgres-15.15",
                "artifactPath": "synthetic/source-hook-adapter.json",
                "sha256": artifact_digests["synthetic/source-hook-adapter.json"],
            },
            "exporter": {
                "id": "synthetic-story-419-exporter-integrated",
                "artifactPath": "synthetic/exporter-integrated.json",
                "sha256": artifact_digests["synthetic/exporter-integrated.json"],
            },
            "sink": {
                "id": "synthetic-s3-standard-versioned-kms",
                "artifactPath": "synthetic/s3-sink-adapter.json",
                "sha256": artifact_digests["synthetic/s3-sink-adapter.json"],
            },
            "observer": {
                "id": "synthetic-independent-readonly-monitor",
                "artifactPath": "synthetic/monitor-tool.json",
                "sha256": artifact_digests["synthetic/monitor-tool.json"],
            },
        }

        manifest["evidenceDestinationAndPlacement"] = {
            "reconciliationStatus": "INDEPENDENT_VERIFIED",
            "primaryLossClaimScope": "isolated-read-decrypt-procedure-bound",
            "disposablePrimaryDomain": {
                "clusterId": "cluster-disposable-primary-a",
                "hosts": ["primary-host-01"],
                "storageDomains": ["primary-pg-vol-a"],
                "networkZones": ["vpc-primary-a"],
                "dnsZones": ["primary.hx419.internal"],
                "tlsTrustRoots": ["ca-disposable-primary-a"],
                "identityDomains": ["idp-disposable-primary"],
                "kmsKeyArnsOrRefs": ["kms-ref:primary-db-key"],
                "adminDomains": ["admin-domain-primary-a"],
            },
            "evidenceDestination": {
                "proposedFuturePath": "_bmad-output/implementation-artifacts/evidence/epic-4/4-19/hx419-synth-run-001/attempt-001/",
                "custodianRole": "Evidence custodian",
                "destinationId": "evidence-vault-independent-c",
                "clusterId": "cluster-evidence-custody-c",
                "hosts": ["custody-host-01"],
                "storageDomains": ["evidence-store-vol-c"],
                "networkZones": ["vpc-custody-c"],
                "dnsZones": ["custody.hx419.external"],
                "tlsTrustRoots": ["ca-evidence-custody-c"],
                "identityDomains": ["idp-evidence-custodian"],
                "kmsKeyArnsOrRefs": ["kms-ref:evidence-custody-key"],
                "adminDomains": ["admin-domain-custody-c"],
            },
            "sinkAndCheckpointPlacement": {
                "sinkStoreId": "s3-bucket-hx419-isolated-b",
                "checkpointStoreId": "s3-bucket-hx419-isolated-b-checkpoints",
                "clusterId": "aws-region-independent-b",
                "hosts": ["s3-endpoint-b"],
                "storageDomains": ["s3-storage-domain-b"],
                "networkZones": ["vpc-sink-b"],
                "dnsZones": ["s3.region-b.external"],
                "tlsTrustRoots": ["ca-aws-s3-root-b"],
                "identityDomains": ["iam-account-sink-b"],
                "kmsKeyArnsOrRefs": ["kms-ref:sink-custodian-sse-kms"],
                "adminDomains": ["admin-domain-sink-b"],
            },
            "independentObserverPlacement": {
                "observerRuntimeId": "observer-runner-independent-d",
                "clusterId": "cluster-observer-d",
                "hosts": ["observer-host-01"],
                "storageDomains": ["observer-ephemeral-vol-d"],
                "networkZones": ["vpc-observer-d"],
                "dnsZones": ["observer.hx419.external"],
                "tlsTrustRoots": ["ca-independent-observer-d"],
                "identityDomains": ["idp-independent-observer"],
                "kmsKeyArnsOrRefs": ["kms-ref:observer-local-key"],
                "adminDomains": ["admin-domain-observer-d"],
            },
        }

        owner_by_refusal = {
            "attempt-unbound": ("synthetic-platform-maintainer", "synthetic/exporter-integrated.json"),
            "isolated-source-unbound": ("synthetic-administrator-source-owner", "synthetic/source-hook-adapter.json"),
            "exporter-or-staging-equivalence-unproven": ("synthetic-exporter-owner", "synthetic/exporter-integrated.json"),
            "effect-coverage-unproven": ("synthetic-administrator-policy-owner", "synthetic/source-hook-adapter.json"),
            "common-cut-unproven": ("synthetic-administrator-source-owner", "synthetic/source-hook-adapter.json"),
            "checkpoint-lineage-unproven": ("synthetic-checkpoint-publisher-owner", "synthetic/s3-sink-adapter.json"),
            "durable-inventory-unproven": ("synthetic-administrator-storage-custodian", "synthetic/s3-sink-adapter.json"),
            "failure-domain-independence-unproven": ("synthetic-recovery-observer", "synthetic/s3-sink-adapter.json"),
            "access-scope-unproven": ("synthetic-access-owner", monitor_rel),
            "workload-or-fault-envelope-unbound": ("synthetic-workload-owner", "synthetic/exporter-integrated.json"),
            "monitor-or-clock-unproven": ("synthetic-independent-monitor-owner", "synthetic/monitor-tool.json"),
            "disposal-or-evidence-unbound": ("synthetic-cleanup-owner", "synthetic/s3-sink-adapter.json"),
        }

        for row in manifest["bindings"][:12]:
            refusal = row["refusal"]
            owner_name, ev_path = owner_by_refusal[refusal]
            row["owner"] = owner_name
            row["binding"] = {
                "refusal": refusal,
                "scope": "hx419-synth-run-001/attempt-001",
                "artifactPath": ev_path,
            }
            row["evidence"] = [
                {
                    "path": ev_path,
                    "sha256": manifest["pinnedInputs"][ev_path],
                    "summary": f"Synthetic offline evidence for {refusal}.",
                }
            ]
            row["missingOfflineOwnerEvidence"] = []
            # Keep monitor availableOfflineEvidence digest synced with updated synthetic monitor request file.
            for item in row["availableOfflineEvidence"]:
                if item["path"] == monitor_rel:
                    item["sha256"] = manifest["pinnedInputs"][monitor_rel]

        return root, manifest

    # --- Row 6 (C2): Repo draft check ---

    def test_repo_draft_packet_is_valid_withheld_and_holds_intact(self):
        manifest = vp.load_json_file(HERE / "attempt-manifest.draft.json")
        report = vp.verify_manifest(manifest, repo_root=REPO_ROOT)
        self.assertEqual(report["status"], "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertIsNone(report["frozenManifestSha256"])
        self.assertFalse(report["runReady"])
        self.assertIsNone(report["ratifiedMaximumMs"])
        self.assertTrue(report["detachedAuthorizationUnset"])
        self.assertTrue(report["story414HoldsIntact"])
        self.assertEqual(report["monitorAppointment"]["status"], "PENDING_ADMINISTRATOR_APPOINTMENT")
        self.assertFalse(report["monitorAppointment"]["appointed"])
        self.assertEqual(report["placementReconciliation"]["status"], "UNRESOLVED_PLACEMENT_PENDING")
        self.assertEqual(report["pinnedInputsVerified"], 10)
        self.assertEqual(report["unresolvedCount"], 12)
        self.assertEqual(len(report["unresolvedBindings"]), 12)
        for item in report["unresolvedBindings"]:
            self.assertTrue(item["ownerRole"])
            self.assertTrue(item["responsibleRoles"])

        # Attempting to freeze the checked-in draft must refuse and withhold.
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(manifest, repo_root=REPO_ROOT)
        self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertIsNone(ctx.exception.details["frozenManifestSha256"])
        self.assertEqual(len(ctx.exception.details["unresolvedBindings"]), 12)

    def test_cli_default_reports_repo_draft_withheld(self):
        stdout = io.StringIO()
        with patch("sys.stdout", stdout):
            code = vp.main([])
        self.assertEqual(code, 0)
        payload = json.loads(stdout.getvalue())
        self.assertEqual(payload["status"], "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertEqual(payload["unresolvedCount"], 12)
        self.assertFalse(payload["runReady"])
        self.assertIsNone(payload["ratifiedMaximumMs"])
        self.assertTrue(payload["story414HoldsIntact"])

    def test_duplicate_json_keys_are_refused(self):
        duplicate_bytes = b'{"schema": "a", "schema": "b"}'
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.load_json_bytes(duplicate_bytes, "duplicate-test")
        self.assertEqual(ctx.exception.code, "duplicate-json-field")

    # --- Row 1 (R3): Monitor appointment ---

    def test_monitor_appointment_accepts_readonly_distinct_and_refuses_overlap_or_write_authority(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = vp.freeze_manifest(manifest, repo_root=root)
        self.assertEqual(frozen["status"], "FROZEN_FOR_REVIEW")
        self.assertTrue(frozen["monitorAppointment"]["appointed"])

        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        def mutate_monitor_and_repin(mutator):
            m_copy = deepcopy(manifest)
            mon = vp.load_json_file(root / monitor_rel)
            mutator(mon, m_copy)
            _write_json(root / monitor_rel, mon)
            new_digest = vp.sha256_bytes((root / monitor_rel).read_bytes())
            m_copy["pinnedInputs"][monitor_rel] = new_digest
            for row in m_copy["bindings"][:12]:
                for ev in row["availableOfflineEvidence"]:
                    if ev["path"] == monitor_rel:
                        ev["sha256"] = new_digest
                for ev in row["evidence"]:
                    if ev.get("path") == monitor_rel:
                        ev["sha256"] = new_digest
            return m_copy

        # Owner overlap with exporter owner.
        orig_monitor_bytes = (root / monitor_rel).read_bytes()
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, man: (
                    mon.__setitem__("appointedOwner", "synthetic-exporter-owner"),
                    man["monitorAppointment"].__setitem__("appointedOwner", "synthetic-exporter-owner"),
                    man["principals"]["independentMonitor"].__setitem__("owner", "synthetic-exporter-owner"),
                )
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-owner-overlap")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Owner overlap with checkpoint publisher owner.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, man: (
                    mon.__setitem__("appointedOwner", "synthetic-checkpoint-publisher-owner"),
                    man["monitorAppointment"].__setitem__("appointedOwner", "synthetic-checkpoint-publisher-owner"),
                    man["principals"]["independentMonitor"].__setitem__(
                        "owner", "synthetic-checkpoint-publisher-owner"
                    ),
                )
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-owner-overlap")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Principal overlap with exporter principal.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, man: (
                    mon.__setitem__("scopedPrincipal", "sp:hx419:exporter-writer"),
                    man["monitorAppointment"].__setitem__("scopedPrincipal", "sp:hx419:exporter-writer"),
                    man["principals"]["independentMonitor"].__setitem__("principal", "sp:hx419:exporter-writer"),
                )
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-principal-overlap")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Write/publish/delete/unlisted operations forbidden by closed allowlist.
        for bad_op in (
            "put-sink-object",
            "publish-checkpoint-generation",
            "delete-object-or-version",
            "read-and-write-head",
            "read-and-overwrite-head",
            "read-purge-prefix",
        ):
            with self.subTest(bad_op=bad_op):
                try:
                    bad = mutate_monitor_and_repin(
                        lambda mon, _man, op=bad_op: mon["permissionsMatrix"]["allowedOperations"]["sink"].append(op)
                    )
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        vp.freeze_manifest(bad, repo_root=root)
                    self.assertEqual(ctx.exception.code, "monitor-write-or-publish-authority-forbidden")
                finally:
                    (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Unknown permission domain refused.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, _man: mon["permissionsMatrix"]["allowedOperations"].__setitem__(
                    "clusterAdmin", ["read-retained-events"]
                )
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-unknown-permission-domain")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Non-read-only mode refused.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, _man: mon["permissionsMatrix"].__setitem__("mode", "read-write")
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-authority-not-read-only")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Authority boundary flag tampered refused.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, _man: mon["authorityBoundaries"].__setitem__("canPublishCheckpoint", True)
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-authority-boundary-invalid")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

    # --- Row 2 (R3): Incomplete binding withholds freeze ---

    def test_removing_any_single_required_item_withholds_freeze(self):
        root, manifest = self._build_synthetic_workspace()

        # Removing owner from each of the 12 bindings withholds freeze and names that refusal and role.
        for idx in range(12):
            refusal_name = manifest["bindings"][idx]["refusal"]
            owner_role = manifest["bindings"][idx]["ownerRole"]
            with self.subTest(missing_owner=refusal_name):
                incomplete = deepcopy(manifest)
                incomplete["bindings"][idx]["owner"] = None
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(incomplete, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIsNone(ctx.exception.details["frozenManifestSha256"])
                unresolved = ctx.exception.details["unresolvedBindings"]
                self.assertEqual(len(unresolved), 1)
                self.assertEqual(unresolved[0]["refusal"], refusal_name)
                self.assertEqual(unresolved[0]["ownerRole"], owner_role)
                self.assertIn("owner-missing", unresolved[0]["reasons"])

        # Removing binding, evidence digest, offline limit, or deferred check withholds freeze.
        mutations = [
            ("binding-missing", lambda m: m["bindings"][1].__setitem__("binding", None), "isolated-source-unbound"),
            (
                "evidence[0]-digest-missing-or-invalid",
                lambda m: m["bindings"][2]["evidence"][0].__setitem__("sha256", "not-a-digest"),
                "exporter-or-staging-equivalence-unproven",
            ),
            (
                "offline-limits-missing",
                lambda m: m["bindings"][4].__setitem__("offlineLimits", []),
                "common-cut-unproven",
            ),
            (
                "deferred-isolated-attempt-proof-missing",
                lambda m: m["bindings"][6].__setitem__("deferredIsolatedAttemptProof", []),
                "durable-inventory-unproven",
            ),
            (
                "missing-offline-owner-evidence",
                lambda m: m["bindings"][9].__setitem__(
                    "missingOfflineOwnerEvidence",
                    [{"item": "Missing workload burst envelope", "responsibleRole": "Staging workload and fault owners"}],
                ),
                "workload-or-fault-envelope-unbound",
            ),
        ]
        for expected_reason, mutate, expected_refusal in mutations:
            with self.subTest(case=expected_reason):
                incomplete = deepcopy(manifest)
                mutate(incomplete)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(incomplete, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                unresolved = ctx.exception.details["unresolvedBindings"]
                self.assertEqual(unresolved[0]["refusal"], expected_refusal)
                self.assertIn(expected_reason, unresolved[0]["reasons"])

    # --- Row 3 (R15): Provider & placement trace ---

    def test_provider_identities_and_evidence_destination_placement_independence(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = vp.freeze_manifest(manifest, repo_root=root)
        self.assertEqual(set(frozen["providerIdentities"]), {"source", "exporter", "sink", "observer"})
        for key, entry in frozen["providerIdentities"].items():
            self.assertTrue(vp.is_sha256_digest(entry["sha256"]), key)
        self.assertTrue(frozen["placementReconciliation"]["verified"])

        # Shared disposable-primary dependency on ANY dimension of evidenceDestination must refuse.
        for dim in vp.PLACEMENT_DIMENSIONS:
            with self.subTest(shared_dimension=dim):
                shared = deepcopy(manifest)
                primary_val = shared["evidenceDestinationAndPlacement"]["disposablePrimaryDomain"][dim]
                if dim == "clusterId":
                    shared["evidenceDestinationAndPlacement"]["evidenceDestination"][dim] = primary_val
                else:
                    shared["evidenceDestinationAndPlacement"]["evidenceDestination"][dim].append(primary_val[0])
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(shared, repo_root=root)
                self.assertEqual(ctx.exception.code, "evidence-destination-primary-dependency")
                self.assertIn(dim, ctx.exception.details["sharedDependencies"])

        # Shared primary dependency on sink or observer placement also refuses.
        shared_sink = deepcopy(manifest)
        shared_sink["evidenceDestinationAndPlacement"]["sinkAndCheckpointPlacement"]["dnsZones"].append(
            "primary.hx419.internal"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(shared_sink, repo_root=root)
        self.assertEqual(ctx.exception.code, "sink-placement-primary-dependency")

        shared_obs = deepcopy(manifest)
        shared_obs["evidenceDestinationAndPlacement"]["independentObserverPlacement"]["identityDomains"].append(
            "idp-disposable-primary"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(shared_obs, repo_root=root)
        self.assertEqual(ctx.exception.code, "observer-placement-primary-dependency")

        # Unpinned provider identity refuses.
        bad_provider = deepcopy(manifest)
        bad_provider["providerIdentities"]["sink"]["artifactPath"] = "synthetic/unpinned-file.json"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_provider, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-unpinned")

    # --- Row 4 (R3): Complete freeze & authority/hold invariants ---

    def test_complete_freeze_canonical_digest_and_authority_hold_guards(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = vp.freeze_manifest(manifest, repo_root=root)
        canonical = frozen["canonicalBytes"]
        digest = frozen["frozenManifestSha256"]

        self.assertTrue(vp.is_sha256_digest(digest))
        self.assertEqual(vp.sha256_bytes(canonical), digest)
        self.assertFalse(frozen["runReady"])
        self.assertIsNone(frozen["ratifiedMaximumMs"])
        self.assertTrue(frozen["detachedAuthorizationUnset"])
        self.assertTrue(frozen["story414HoldsIntact"])

        # Independent rehash verifies exact frozen bytes.
        verified = vp.verify_frozen_bytes(canonical, digest, repo_root=root)
        self.assertEqual(verified["status"], "VERIFIED_FROZEN")
        self.assertEqual(verified["frozenManifestSha256"], digest)

        # CLI round-trip: --freeze --write-frozen -> --verify-frozen --expected-digest.
        manifest_file = root / "complete-manifest.json"
        frozen_file = root / "frozen-manifest.json"
        _write_json(manifest_file, manifest)
        out_freeze = io.StringIO()
        with patch("sys.stdout", out_freeze):
            rc = vp.main([
                "--manifest", str(manifest_file),
                "--repo-root", str(root),
                "--freeze",
                "--write-frozen", str(frozen_file),
            ])
        self.assertEqual(rc, 0)
        cli_digest = json.loads(out_freeze.getvalue())["frozenManifestSha256"]
        self.assertEqual(cli_digest, digest)

        out_verify = io.StringIO()
        with patch("sys.stdout", out_verify):
            rc2 = vp.main([
                "--repo-root", str(root),
                "--verify-frozen", str(frozen_file),
                "--expected-digest", cli_digest,
            ])
        self.assertEqual(rc2, 0)
        self.assertEqual(json.loads(out_verify.getvalue())["status"], "VERIFIED_FROZEN")

        # Detached row #13 set must refuse.
        for field in ("owner", "binding", "evidence"):
            with self.subTest(detached_field=field):
                bad = deepcopy(manifest)
                bad["bindings"][12][field] = "unauthorized-prefill"
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(bad, repo_root=root)
                self.assertEqual(ctx.exception.code, "detached-authorization-must-be-unset")

        # runReady=True must refuse.
        bad_ready = deepcopy(manifest)
        bad_ready["runReady"] = True
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_ready, repo_root=root)
        self.assertEqual(ctx.exception.code, "run-ready-must-be-false")

        # ratifiedMaximumMs != null must refuse.
        bad_max = deepcopy(manifest)
        bad_max["ratifiedMaximumMs"] = 5000
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_max, repo_root=root)
        self.assertEqual(ctx.exception.code, "ratified-maximum-must-be-null")

        # Any Story 4.14 hold drift must refuse.
        hold_mutations = [
            ("status", "done"),
            ("provisioning", "OPEN"),
            ("liveQualification", "OPEN"),
            ("credentialIssuance", "OPEN"),
            ("stage1", "OPEN"),
            ("outstandingAccessChecks", 16),
            ("scalewayFrPar", "OPEN"),
            ("replacementApproved", True),
            ("downstreamGatesOpen", True),
        ]
        for key, bad_val in hold_mutations:
            with self.subTest(story414_field=key):
                bad_hold = deepcopy(manifest)
                bad_hold["story414"][key] = bad_val
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(bad_hold, repo_root=root)
                self.assertEqual(ctx.exception.code, "story-414-hold-changed")

    # --- Row 5 (R3): Changed input invalidates prior review ---

    def test_one_byte_mutation_to_frozen_manifest_or_any_pinned_input_invalidates_review(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = vp.freeze_manifest(manifest, repo_root=root)
        canonical = frozen["canonicalBytes"]
        digest = frozen["frozenManifestSha256"]

        # Mutate 1 byte of the frozen canonical manifest bytes.
        mutated_bytes = canonical + b" "
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_frozen_bytes(mutated_bytes, digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

        # Flip 1 byte inside the frozen manifest text.
        flipped = canonical.replace(b"attempt-001", b"attempt-002", 1)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_frozen_bytes(flipped, digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

        # Mutate 1 byte of pinned input files on disk while frozen manifest stays unchanged.
        targets = (
            vp.EXPORTER_ARTIFACT_PATH,
            vp.BUILD_RECEIPT_PATH,
            vp.TEMPLATE_PATH,
            vp.VERIFICATION_S414_PATH,
            manifest["monitorAppointment"]["requestPath"],
            "synthetic/s3-sink-adapter.json",
        )
        for rel_path in targets:
            with self.subTest(mutated_input=rel_path):
                target = root / rel_path
                original = target.read_bytes()
                try:
                    target.write_bytes(original + b"\n")
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        vp.verify_frozen_bytes(canonical, digest, repo_root=root)
                    self.assertEqual(ctx.exception.code, "fresh-review-required")
                finally:
                    target.write_bytes(original)

        # CLI --verify-frozen returns exit code 1 with fresh-review-required on mutated manifest.
        bad_file = root / "tampered-frozen.json"
        bad_file.write_bytes(mutated_bytes)
        stderr = io.StringIO()
        with patch("sys.stderr", stderr):
            rc = vp.main([
                "--repo-root", str(root),
                "--verify-frozen", str(bad_file),
                "--expected-digest", digest,
            ])
        self.assertEqual(rc, 1)
        self.assertEqual(json.loads(stderr.getvalue())["code"], "fresh-review-required")

    def test_story414_verification_file_drift_and_path_traversal_are_refused(self):
        root, manifest = self._build_synthetic_workspace()

        # Even if re-pinned, altering Story 4.14 verification.draft.json fails closed.
        verif_path = root / vp.VERIFICATION_S414_PATH
        orig = verif_path.read_bytes()
        try:
            verif_doc = vp.load_json_bytes(orig, vp.VERIFICATION_S414_PATH)
            verif_doc["liveTestsAuthorized"] = True
            _write_json(verif_path, verif_doc)
            re_pinned = deepcopy(manifest)
            re_pinned["pinnedInputs"][vp.VERIFICATION_S414_PATH] = vp.sha256_bytes(verif_path.read_bytes())
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(re_pinned, repo_root=root)
            self.assertEqual(ctx.exception.code, "story-414-hold-changed")
        finally:
            verif_path.write_bytes(orig)

        # Path traversal in pinnedInputs is refused.
        traversal = deepcopy(manifest)
        traversal["pinnedInputs"]["../outside.txt"] = "sha256:" + "0" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(traversal, repo_root=root)
        self.assertEqual(ctx.exception.code, "path-out-of-scope")

    def test_principals_completeness_and_omission_are_enforced(self):
        root, manifest = self._build_synthetic_workspace()

        # Omitted principals block or omitted role refuses structurally.
        omitted_block = deepcopy(manifest)
        del omitted_block["principals"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(omitted_block, repo_root=root)
        self.assertEqual(ctx.exception.code, "principals-invalid")

        omitted_role = deepcopy(manifest)
        del omitted_role["principals"]["exporter"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(omitted_role, repo_root=root)
        self.assertEqual(ctx.exception.code, "principals-invalid")

        # Null or blank owner/principal on any required role withholds freeze.
        for role in ("operator", "exporter", "checkpointPublisher", "cleanupOwner"):
            for field, expected_prefix in (("owner", "principal-owner-missing"), ("principal", "principal-id-missing")):
                with self.subTest(role=role, field=field):
                    null_entry = deepcopy(manifest)
                    null_entry["principals"][role][field] = None
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        vp.freeze_manifest(null_entry, repo_root=root)
                    self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                    self.assertIn(f"{expected_prefix}:{role}", ctx.exception.details["blockers"])

        # Null independentMonitor entry fails registry match against appointed monitor.
        null_monitor = deepcopy(manifest)
        null_monitor["principals"]["independentMonitor"]["principal"] = None
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(null_monitor, repo_root=root)
        self.assertEqual(ctx.exception.code, "monitor-principal-registry-mismatch")

    def test_unpinned_or_mismatched_evidence_and_provider_paths_refuse(self):
        root, manifest = self._build_synthetic_workspace()
        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        # Unpinned binding.evidence reference refuses.
        unpinned_ev = deepcopy(manifest)
        unpinned_ev["bindings"][0]["evidence"] = [
            {"reference": "synthetic/not-in-pinned-inputs.json", "sha256": "sha256:" + "a" * 64}
        ]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(unpinned_ev, repo_root=root)
        self.assertEqual(ctx.exception.code, "evidence-unpinned")

        # Mismatched binding.evidence digest refuses.
        bad_ev_digest = deepcopy(manifest)
        bad_ev_digest["bindings"][0]["evidence"][0]["sha256"] = "sha256:" + "b" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_ev_digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "evidence-digest-mismatch")

        # Omitted providerIdentities.<role>.artifactPath refuses.
        omitted_art = deepcopy(manifest)
        del omitted_art["providerIdentities"]["source"]["artifactPath"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(omitted_art, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-unpinned")

        # Mismatched providerIdentities.<role>.sha256 refuses.
        bad_prov_digest = deepcopy(manifest)
        bad_prov_digest["providerIdentities"]["exporter"]["sha256"] = "sha256:" + "c" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_prov_digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-digest-mismatch")

        # Unpinned or mismatched monitor appointmentEvidence refuses.
        orig_mon = (root / monitor_rel).read_bytes()
        for bad_ref, bad_sha, expected_code in (
            ("synthetic/unpinned-monitor-proof.json", "sha256:" + "d" * 64, "monitor-evidence-unpinned"),
            ("synthetic/monitor-tool.json", "sha256:" + "e" * 64, "monitor-evidence-digest-mismatch"),
        ):
            with self.subTest(expected_code=expected_code):
                try:
                    mon = vp.load_json_bytes(orig_mon, monitor_rel)
                    mon["appointmentEvidence"] = {"reference": bad_ref, "sha256": bad_sha}
                    _write_json(root / monitor_rel, mon)
                    new_digest = vp.sha256_bytes((root / monitor_rel).read_bytes())
                    m_copy = deepcopy(manifest)
                    m_copy["pinnedInputs"][monitor_rel] = new_digest
                    for row in m_copy["bindings"][:12]:
                        for ev in row["availableOfflineEvidence"]:
                            if ev["path"] == monitor_rel:
                                ev["sha256"] = new_digest
                        for ev in row["evidence"]:
                            if ev.get("path") == monitor_rel:
                                ev["sha256"] = new_digest
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        vp.freeze_manifest(m_copy, repo_root=root)
                    self.assertEqual(ctx.exception.code, expected_code)
                finally:
                    (root / monitor_rel).write_bytes(orig_mon)

    def test_freeze_status_and_frozen_manifest_sha_validation(self):
        root, manifest = self._build_synthetic_workspace()

        # verify_manifest refuses non-null/tampered frozenManifestSha256 under FROZEN_FOR_REVIEW.
        tampered_verify = deepcopy(manifest)
        tampered_verify["freezeStatus"] = "FROZEN_FOR_REVIEW"
        tampered_verify["frozenManifestSha256"] = "sha256:" + "f" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_manifest(tampered_verify, repo_root=root)
        self.assertEqual(ctx.exception.code, "frozen-manifest-sha-must-be-null")

        # freeze_manifest refuses invalid freezeStatus and non-null frozenManifestSha256.
        bad_status = deepcopy(manifest)
        bad_status["freezeStatus"] = "UNKNOWN_STATUS"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_status, repo_root=root)
        self.assertEqual(ctx.exception.code, "freeze-status-invalid")

        bad_sha = deepcopy(manifest)
        bad_sha["frozenManifestSha256"] = "sha256:" + "1" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_sha, repo_root=root)
        self.assertEqual(ctx.exception.code, "frozen-manifest-sha-must-be-null")

    def test_nested_incomplete_binding_values_withhold_freeze(self):
        root, manifest = self._build_synthetic_workspace()
        cases = [
            ({"sourceDatabase": {"verifiedServerSettings": None}}, "binding-contains-null"),
            ({"nested": {"items": []}}, "binding-contains-empty-list"),
            ({"nested": {"name": "   "}}, "binding-contains-blank-string"),
            ({"nested": {}}, "binding-contains-empty-dict"),
            (True, "binding-invalid-type"),
            (42, "binding-invalid-type"),
        ]
        for bad_binding, expected_reason in cases:
            with self.subTest(expected_reason=expected_reason, bad_binding=bad_binding):
                incomplete = deepcopy(manifest)
                incomplete["bindings"][1]["binding"] = bad_binding
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(incomplete, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIn(expected_reason, ctx.exception.details["unresolvedBindings"][0]["reasons"])

    def test_story429_provenance_verdict_boundary_and_downstream_gates_cross_checks(self):
        root, manifest = self._build_synthetic_workspace()
        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        def repin(m_copy: dict, rel_path: str) -> None:
            new_digest = vp.sha256_bytes((root / rel_path).read_bytes())
            m_copy["pinnedInputs"][rel_path] = new_digest
            for row in m_copy["bindings"][:12]:
                for ev in row["availableOfflineEvidence"]:
                    if ev["path"] == rel_path:
                        ev["sha256"] = new_digest
                for ev in row["evidence"]:
                    if ev.get("path") == rel_path:
                        ev["sha256"] = new_digest

        # Tampered downstreamGates refuses.
        bad_gates = deepcopy(manifest)
        bad_gates["downstreamGates"]["story49Ratification"] = "RATIFIED"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(bad_gates, repo_root=root)
        self.assertEqual(ctx.exception.code, "downstream-gates-changed")

        # Tampered build-receipt.json renderedSettingsSha256 refuses even if re-pinned.
        receipt_path = root / vp.BUILD_RECEIPT_PATH
        orig_receipt = receipt_path.read_bytes()
        try:
            doc = vp.load_json_bytes(orig_receipt, vp.BUILD_RECEIPT_PATH)
            doc["renderedSettingsSha256"]["staging-intended.json"] = "0" * 64
            _write_json(receipt_path, doc)
            m_copy = deepcopy(manifest)
            repin(m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(m_copy, repo_root=root)
            self.assertEqual(ctx.exception.code, "candidate-provenance-mismatch")
        finally:
            receipt_path.write_bytes(orig_receipt)

        # Tampered profile stagingQualified=True refuses even if re-pinned alongside receipt.
        staging_path = root / vp.STAGING_PROFILE_PATH
        orig_staging = staging_path.read_bytes()
        try:
            s_doc = vp.load_json_bytes(orig_staging, vp.STAGING_PROFILE_PATH)
            s_doc["stagingQualified"] = True
            _write_json(staging_path, s_doc)
            r_doc = vp.load_json_bytes(orig_receipt, vp.BUILD_RECEIPT_PATH)
            r_doc["renderedSettingsSha256"]["staging-intended.json"] = (
                vp.sha256_bytes(staging_path.read_bytes()).split(":", 1)[1]
            )
            _write_json(receipt_path, r_doc)
            m_copy = deepcopy(manifest)
            repin(m_copy, vp.STAGING_PROFILE_PATH)
            repin(m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(m_copy, repo_root=root)
            self.assertEqual(ctx.exception.code, "candidate-profile-authority-drift")
        finally:
            staging_path.write_bytes(orig_staging)
            receipt_path.write_bytes(orig_receipt)

        # Tampered profile candidate block refuses even if re-pinned alongside receipt.
        try:
            s_doc = vp.load_json_bytes(orig_staging, vp.STAGING_PROFILE_PATH)
            s_doc["candidate"]["sourceSha256"] = "0" * 64
            _write_json(staging_path, s_doc)
            r_doc = vp.load_json_bytes(orig_receipt, vp.BUILD_RECEIPT_PATH)
            r_doc["renderedSettingsSha256"]["staging-intended.json"] = (
                vp.sha256_bytes(staging_path.read_bytes()).split(":", 1)[1]
            )
            _write_json(receipt_path, r_doc)
            m_copy = deepcopy(manifest)
            repin(m_copy, vp.STAGING_PROFILE_PATH)
            repin(m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(m_copy, repo_root=root)
            self.assertEqual(ctx.exception.code, "candidate-provenance-mismatch")
        finally:
            staging_path.write_bytes(orig_staging)
            receipt_path.write_bytes(orig_receipt)

        # Tampered monitor verdictBoundary.offlineCandidateSha256 refuses even if re-pinned.
        mon_path = root / monitor_rel
        orig_mon = mon_path.read_bytes()
        try:
            mon_doc = vp.load_json_bytes(orig_mon, monitor_rel)
            mon_doc["verdictBoundary"]["offlineCandidateSha256"] = "sha256:" + "9" * 64
            _write_json(mon_path, mon_doc)
            m_copy = deepcopy(manifest)
            repin(m_copy, monitor_rel)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(m_copy, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-verdict-boundary-mismatch")
        finally:
            mon_path.write_bytes(orig_mon)

    def test_placement_tls_overlap_pending_checks_and_malformed_entries_refuse(self):
        root, manifest = self._build_synthetic_workspace()

        # Malformed placement list entries (blank string, non-string, null) are refused rather than dropped.
        for bad_item in ("   ", 123, None):
            with self.subTest(bad_item=bad_item):
                bad = deepcopy(manifest)
                bad["evidenceDestinationAndPlacement"]["evidenceDestination"]["tlsTrustRoots"].append(bad_item)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    vp.freeze_manifest(bad, repo_root=root)
                self.assertEqual(ctx.exception.code, "placement-field-invalid")

        # Even when reconciliationStatus is UNRESOLVED_PLACEMENT_PENDING, sink/observer overlap with primary refuses.
        pending_sink_overlap = deepcopy(manifest)
        pending_sink_overlap["evidenceDestinationAndPlacement"]["reconciliationStatus"] = "UNRESOLVED_PLACEMENT_PENDING"
        pending_sink_overlap["evidenceDestinationAndPlacement"]["sinkAndCheckpointPlacement"]["tlsTrustRoots"].append(
            "ca-disposable-primary-a"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_manifest(pending_sink_overlap, repo_root=root)
        self.assertEqual(ctx.exception.code, "sink-placement-primary-dependency")

        pending_obs_overlap = deepcopy(manifest)
        pending_obs_overlap["evidenceDestinationAndPlacement"]["reconciliationStatus"] = "UNRESOLVED_PLACEMENT_PENDING"
        pending_obs_overlap["evidenceDestinationAndPlacement"]["independentObserverPlacement"]["tlsTrustRoots"].append(
            "ca-disposable-primary-a"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_manifest(pending_obs_overlap, repo_root=root)
        self.assertEqual(ctx.exception.code, "observer-placement-primary-dependency")

    def test_malformed_json_structures_raise_preflight_refusal_not_raw_exceptions(self):
        root, manifest = self._build_synthetic_workspace()
        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        # Malformed verification.draft.json negativeCases raises PreflightRefusal (not TypeError).
        verif_path = root / vp.VERIFICATION_S414_PATH
        orig_verif = verif_path.read_bytes()
        try:
            doc = vp.load_json_bytes(orig_verif, vp.VERIFICATION_S414_PATH)
            doc["negativeCases"] = [123] * 17
            _write_json(verif_path, doc)
            m_copy = deepcopy(manifest)
            m_copy["pinnedInputs"][vp.VERIFICATION_S414_PATH] = vp.sha256_bytes(verif_path.read_bytes())
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                vp.freeze_manifest(m_copy, repo_root=root)
            self.assertEqual(ctx.exception.code, "story-414-hold-changed")
        finally:
            verif_path.write_bytes(orig_verif)

        # Malformed monitor distinctFrom and prohibitedOperations raise PreflightRefusal.
        mon_path = root / monitor_rel
        orig_mon = mon_path.read_bytes()
        for mutator, expected_code in (
            (lambda d: d.__setitem__("distinctFrom", ["not-a-dict"]), "monitor-distinct-from-invalid"),
            (
                lambda d: d["permissionsMatrix"].__setitem__("prohibitedOperations", [["unhashable"]]),
                "monitor-prohibitions-missing",
            ),
        ):
            with self.subTest(expected_code=expected_code):
                try:
                    mon_doc = vp.load_json_bytes(orig_mon, monitor_rel)
                    mutator(mon_doc)
                    _write_json(mon_path, mon_doc)
                    m_copy = deepcopy(manifest)
                    new_digest = vp.sha256_bytes(mon_path.read_bytes())
                    m_copy["pinnedInputs"][monitor_rel] = new_digest
                    for row in m_copy["bindings"][:12]:
                        for ev in row["availableOfflineEvidence"]:
                            if ev["path"] == monitor_rel:
                                ev["sha256"] = new_digest
                        for ev in row["evidence"]:
                            if ev.get("path") == monitor_rel:
                                ev["sha256"] = new_digest
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        vp.freeze_manifest(m_copy, repo_root=root)
                    self.assertEqual(ctx.exception.code, expected_code)
                finally:
                    mon_path.write_bytes(orig_mon)

        # Malformed frozen manifest payload inside verify_frozen_bytes raises fresh-review-required.
        malformed_frozen = deepcopy(manifest)
        malformed_frozen["freezeStatus"] = "FROZEN_FOR_REVIEW"
        malformed_frozen["frozenManifestSha256"] = None
        malformed_frozen["principals"] = ["not-a-dict"]
        raw_malformed = vp.canonical_json_bytes(malformed_frozen)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.verify_frozen_bytes(raw_malformed, vp.sha256_bytes(raw_malformed), repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")


if __name__ == "__main__":
    unittest.main()
