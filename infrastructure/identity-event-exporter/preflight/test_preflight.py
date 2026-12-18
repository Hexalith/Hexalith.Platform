"""Unit tests proving all Story 4.30 offline preflight verification checks."""

from __future__ import annotations

from copy import deepcopy
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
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
    administrator_public_key: Path | None = None

    def freeze(self, manifest: dict, **kwargs) -> dict:
        return vp.freeze_manifest(manifest, administrator_public_key=self.administrator_public_key, **kwargs)

    def verify(self, manifest: dict, **kwargs) -> dict:
        return vp.verify_manifest(manifest, administrator_public_key=self.administrator_public_key, **kwargs)

    def verify_frozen(self, raw: bytes, digest: str, **kwargs) -> dict:
        return vp.verify_frozen_bytes(raw, digest, administrator_public_key=self.administrator_public_key, **kwargs)

    def run_cli(self, args: list[str]) -> int:
        if self.administrator_public_key is not None:
            args = [*args, "--administrator-public-key", str(self.administrator_public_key)]
        return vp.main(args)

    def _build_synthetic_workspace(self) -> tuple[Path, dict]:
        """Create an isolated temporary repo copy with a complete synthetic 12-binding manifest."""
        workspace = Path(self.enterContext(tempfile.TemporaryDirectory()))
        root = workspace / "packet"
        administrator_key = workspace / "synthetic-administrator"
        subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(administrator_key)],
                       capture_output=True, check=True)
        self.administrator_public_key = administrator_key.with_suffix(".pub")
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
        monitor_rel = "synthetic/monitor-appointment.json"
        monitor = vp.load_json_file(root / draft["monitorAppointment"]["requestPath"])
        monitor["schema"] = vp.MONITOR_APPOINTMENT_SCHEMA
        monitor["status"] = "APPOINTED"
        monitor["appointedOwner"] = "synthetic-independent-monitor-owner"
        monitor["scopedPrincipal"] = "sp:hx419:readonly-monitor"
        monitor["credentialReference"] = "ref:vault/hx419/synth-run-001/monitor-ro"
        del monitor["appointmentEvidence"]
        manifest = deepcopy(draft)
        manifest["runId"] = "synth-run-001"
        manifest["attemptId"] = "attempt-001"
        manifest["freezeStatus"] = "WITHHELD_INCOMPLETE_EVIDENCE"
        manifest["frozenManifestSha256"] = None

        manifest["pinnedInputs"].update(artifact_digests)

        manifest["monitorAppointment"]["requestPath"] = monitor_rel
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
            "primaryLossClaimScope": vp.PRIMARY_LOSS_CLAIM_SCOPE,
            "disposablePrimaryDomain": {
                "clusterId": "cluster-disposable-primary-a",
                "hosts": ["primary-host-01"],
                "storageDomains": ["primary-pg-vol-a"],
                "sites": ["primary-site"],
                "powerDomains": ["primary-power"],
                "networkZones": ["vpc-primary-a"],
                "dnsZones": ["primary.hx419.internal"],
                "tlsTrustRoots": ["ca-disposable-primary-a"],
                "identityDomains": ["idp-disposable-primary"],
                "kmsKeyArnsOrRefs": ["kms-ref:primary-db-key"],
                "adminDomains": ["admin-domain-primary-a"],
            },
            "evidenceDestination": {
                "proposedFuturePath": "_bmad-output/implementation-artifacts/evidence/epic-4/4-19/synth-run-001/attempt-001/",
                "custodianRole": "Evidence custodian",
                "destinationId": "evidence-vault-independent-c",
                "clusterId": "cluster-evidence-custody-c",
                "hosts": ["custody-host-01"],
                "storageDomains": ["evidence-store-vol-c"],
                "sites": ["custody-site"],
                "powerDomains": ["custody-power"],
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
                "sites": ["sink-site"],
                "powerDomains": ["sink-power"],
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
                "sites": ["observer-site"],
                "powerDomains": ["observer-power"],
                "networkZones": ["vpc-observer-d"],
                "dnsZones": ["observer.hx419.external"],
                "tlsTrustRoots": ["ca-independent-observer-d"],
                "identityDomains": ["idp-independent-observer"],
                "kmsKeyArnsOrRefs": ["kms-ref:observer-local-key"],
                "adminDomains": ["admin-domain-observer-d"],
            },
        }

        scope = {"runId": manifest["runId"], "attemptId": manifest["attemptId"]}
        placement = manifest["evidenceDestinationAndPlacement"]
        sink = placement["sinkAndCheckpointPlacement"]
        source_id = manifest["providerIdentities"]["source"]["id"]
        observer_id = placement["independentObserverPlacement"]["observerRuntimeId"]
        realm = "hx419-synth-run-001-attempt-001"
        prefix = "hx419/synth-run-001/attempt-001/"
        issuer = "https://synthetic.invalid/realms/" + realm
        endpoint = "https://synthetic-sink.invalid"
        kms_key = "kms-ref:sink-custodian-sse-kms"
        monitor.update(scope)
        monitor["resourceScope"] = {
            "realm": realm, "sinkPrefix": prefix, "sourceId": source_id, "issuer": issuer,
            "sinkStoreId": sink["sinkStoreId"], "checkpointStoreId": sink["checkpointStoreId"], "kmsKeyRef": kms_key,
            "endpoint": endpoint, "bucket": "fixture-bucket",
            "excludedScopes": monitor["resourceScope"]["excludedScopes"],
        }
        _write_json(root / monitor_rel, monitor)
        subprocess.run(
            ["/usr/bin/ssh-keygen", "-Y", "sign", "-f", str(administrator_key), "-n", vp.MONITOR_SIGNATURE_NAMESPACE,
             str(root / monitor_rel)],
            capture_output=True, check=True,
        )
        signature_rel = monitor_rel + ".sig"
        for rel_path in (monitor_rel, signature_rel):
            manifest["pinnedInputs"][rel_path] = vp.sha256_bytes((root / rel_path).read_bytes())
        manifest["monitorAppointment"]["signature"] = {
            "path": signature_rel, "sha256": manifest["pinnedInputs"][signature_rel],
        }

        tool_path = "synthetic/exporter-integrated.json"
        tool = {"path": tool_path, "sha256": artifact_digests[tool_path]}
        destination = {
            "evidenceDestinationId": placement["evidenceDestination"]["destinationId"],
            "evidenceDestinationPath": placement["evidenceDestination"]["proposedFuturePath"],
        }
        store_ids = {"sinkStoreId": sink["sinkStoreId"], "checkpointStoreId": sink["checkpointStoreId"]}
        provider = manifest["providerIdentities"]
        producer_paths = ["removal", "witnessed-re-add", "login", "logout"]
        row_inputs = {
            "attempt-unbound": ("synthetic-platform-maintainer", {"command": tool, "tool": tool, **destination}),
            "isolated-source-unbound": ("synthetic-administrator-source-owner", {
                "provider": provider["source"], "issuer": issuer, "realm": realm,
                "images": {"keycloak": "keycloak-image", "postgres": "postgres-image"},
                "effectiveSettings": {"eventsEnabled": True}, "replicas": {"replica-1": "keycloak-fixture-1"},
                "retention": "2h", "sourceInventory": {"store": "postgres-fixture"},
                "contentionAndFailover": "bounded synthetic concurrency and failover",
            }),
            "exporter-or-staging-equivalence-unproven": ("synthetic-exporter-owner", {
                "provider": provider["exporter"], "revision": "synthetic-integrated-r1",
                "stagingBaseline": tool, "settings": {"pageSize": 2, "batchSize": 1}, "equivalence": "fixture projection",
            }),
            "effect-coverage-unproven": ("synthetic-administrator-policy-owner", {
                "producerPaths": producer_paths, "effectWitness": "separate fixture transaction",
                "outcomeMapping": {"commit": "expected effects", "rollback": "no effects"},
            }),
            "common-cut-unproven": ("synthetic-administrator-source-owner", {
                "producerPaths": producer_paths, "generationEnrollment": "before fixture effect",
                "retainedReader": "retained fixture JPA stream by native ID", "effectReadPath": "fixture witness",
                "baseline": "closed-cut-0", "epoch": "epoch-1", "streams": {"admin": "a", "user": "u"},
                "cursors": {"admin": "a0", "user": "u0"},
            }),
            "checkpoint-lineage-unproven": ("synthetic-checkpoint-publisher-owner", {
                "checkpointStoreId": sink["checkpointStoreId"], "headProtocol": "epoch and predecessor CAS",
                "generationLineage": "cut, predecessor and object version receipts",
            }),
            "durable-inventory-unproven": ("synthetic-administrator-storage-custodian", {
                "provider": provider["sink"], **store_ids, "account": "fixture-account", "region": "fixture-region",
                "endpoint": endpoint, "bucket": "fixture-bucket", "prefix": prefix,
                "kmsKeyRef": kms_key, "retention": "2h", "durableCommit": "conditional create and exact-version receipt",
            }),
            "failure-domain-independence-unproven": ("synthetic-recovery-observer", {
                **destination, **store_ids, "observerRuntimeId": observer_id,
                "dependencyMapSha256": vp.sha256_bytes(vp.canonical_json_bytes(placement)),
                "readDecryptRoute": "observer to fixture sink via independent identity and key",
                "isolatedPrimaryLossProcedure": "read and decrypt fixture versions after isolating fixture source",
            }),
            "access-scope-unproven": ("synthetic-access-owner", {
                "principalScopes": {
                    role: {"principal": entry["principal"], "scope": realm + "/" + role}
                    for role, entry in manifest["principals"].items()
                },
                "accessExpiry": "within attempt window", "cleanupRights": "run-owned inventory only",
                "negativeChecks": ["cross-realm", "cross-prefix", "exporter-delete", "observer-mutation"],
            }),
            "workload-or-fault-envelope-unbound": ("synthetic-workload-owner", {
                "stagingLoad": {"fixtureOpsPerSecond": 2}, "faultCases": ["normal", "backlog", "retry", "restart", "unavailable"],
                "executionWindow": {"startUtc": "2030-01-01T00:00:00Z", "hardStopUtc": "2030-01-01T00:01:00Z"},
                "budgets": {"records": 256, "queue": 4, "bytes": 131072, "cost": 1, "setupMs": 5000,
                            "caseMs": 5000, "catchUpMs": 5000, "teardownMs": 5000},
                "rerunRules": "repeat unsupported cases as separately reviewed attempts",
            }),
            "monitor-or-clock-unproven": ("synthetic-independent-monitor-owner", {
                "provider": provider["observer"], "observerRuntimeId": observer_id, "cadenceMs": 1000,
                "timingMethods": {"authoritativeEffect": "fixture commit", "preSubmit": "separate client clock"},
                "clockUncertaintyMs": 5, "originalAgeContinuity": "original monotonic start retained",
                "verdictReplay": "compare exact E, D and C membership",
            }),
            "disposal-or-evidence-unbound": ("synthetic-cleanup-owner", {
                **destination, "syntheticFields": ["alias", "timestamp"], "copyInventory": ["fixture event versions"],
                "retention": "2h", "accessExpiry": "within attempt window", "independentCloseout": "version inventory after expiry",
            }),
        }

        for row in manifest["bindings"][:12]:
            refusal = row["refusal"]
            owner_name, fields = row_inputs[refusal]
            row["owner"] = owner_name
            row["binding"] = {"scope": scope, **fields}
            covers = sorted(set(fields) | vp.INTEGRATION_CLAIMS.get(refusal, frozenset())
                            | {f"producer:{path}" for path in fields.get("producerPaths", [])})
            evidence_path = f"synthetic/proof/{refusal}.json"
            _write_json(root / evidence_path, {"fixture": refusal, "checkedClaims": covers})
            evidence_digest = vp.sha256_bytes((root / evidence_path).read_bytes())
            manifest["pinnedInputs"][evidence_path] = evidence_digest
            row["evidence"] = [
                {
                    "path": evidence_path, "sha256": evidence_digest, "owner": owner_name, "scope": scope,
                    "bindingSha256": vp.sha256_bytes(vp.canonical_json_bytes(row["binding"])), "covers": covers,
                }
            ]
            row["missingOfflineOwnerEvidence"] = []

        return root, vp.load_json_bytes(vp.canonical_json_bytes(manifest), "synthetic manifest")

    # --- Row 6 (C2): Repo draft check ---

    def test_repo_draft_packet_is_valid_withheld_and_holds_intact(self):
        manifest = vp.load_json_file(HERE / "attempt-manifest.draft.json")
        report = self.verify(manifest, repo_root=REPO_ROOT)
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
        self.assertIn("Independent recovery observer", report["unresolvedBindings"][0]["responsibleRoles"])
        self.assertIn("Evidence custodian", report["unresolvedBindings"][7]["responsibleRoles"])

        # Attempting to freeze the checked-in draft must refuse and withhold.
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=REPO_ROOT)
        self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertIsNone(ctx.exception.details["frozenManifestSha256"])
        self.assertEqual(len(ctx.exception.details["unresolvedBindings"]), 12)

    def test_cli_default_reports_repo_draft_withheld(self):
        stdout = io.StringIO()
        with patch("sys.stdout", stdout):
            code = self.run_cli([])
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

    def test_nonfinite_and_excessively_nested_json_refuse_even_with_a_matching_digest(self):
        draft = vp.DEFAULT_MANIFEST.read_bytes().strip()
        for value in (b"NaN", b"Infinity", b"-Infinity", b"1e500", b"-1e500",
                      b"[" * 600 + b"0" + b"]" * 600, b"[" * 3000 + b"0" + b"]" * 3000):
            with self.subTest(value=value[:10], length=len(value)):
                raw = draft[:-1] + b',"extra":' + value + b"}"
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.verify(vp.load_json_bytes(raw, "draft"))
                self.assertEqual(ctx.exception.code, "malformed-json")
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.verify_frozen(raw, "sha256:" + hashlib.sha256(raw).hexdigest())
                self.assertEqual(ctx.exception.code, "fresh-review-required")

        nested = []
        for _ in range(1500):
            nested = [nested]
        for invalid in (nested, float("nan"), float("inf")):
            manifest = vp.load_json_file(vp.DEFAULT_MANIFEST)
            manifest["bindings"][0]["binding"] = {"nested": invalid}
            for check in (self.verify, self.freeze):
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    check(manifest)
                self.assertEqual(ctx.exception.code, "malformed-json")

    def test_json_nesting_boundary_in_canonical_frozen_bytes(self):
        root, manifest = self._build_synthetic_workspace()
        for leaf in ([], {}, [1], {"item": 1}):
            with self.subTest(leaf=leaf):
                nested = leaf
                for _ in range(126):
                    nested = [nested]
                manifest["extra"] = nested
                frozen = self.freeze(manifest, repo_root=root)
                self.verify_frozen(frozen["canonicalBytes"], frozen["frozenManifestSha256"], repo_root=root)
                changed = json.loads(frozen["canonicalBytes"])
                changed["extra"] = [nested]
                raw = json.dumps(changed, sort_keys=True, separators=(",", ":")).encode()
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.verify_frozen(raw, vp.sha256_bytes(raw), repo_root=root)
                self.assertEqual(ctx.exception.code, "fresh-review-required")
                self.assertIn("nesting", ctx.exception.message)
        manifest["extra"] = (nested,)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "malformed-json")

    def test_cli_rejects_conflicting_and_unused_options_before_io(self):
        for args in (
            ["--freeze", "--verify-frozen", "file", "--expected-digest", "digest"],
            ["--write-frozen", "unused"],
            ["--expected-digest", "unused"],
            ["--freeze", "--expected-digest", "unused"],
            ["--verify-frozen", "file", "--expected-digest", "digest", "--write-frozen", "unused"],
            ["--verify-frozen", "file", "--expected-digest", "digest", "--manifest", str(vp.DEFAULT_MANIFEST)],
            ["--manifest", "a", "--manifest", "b"],
            ["--verify-frozen", "a", "--verify-frozen", "b", "--expected-digest", "digest"],
            ["--verify-frozen", "file", "--expected-digest", "a", "--expected-digest", "b"],
            ["--administrator-public-key", "a", "--administrator-public-key", "b"],
            ["--freeze", "--write-frozen", "a", "--write-frozen", "b"],
            ["--repo-root", "a", "--repo-root", "b"],
        ):
            with self.subTest(args=args), patch("sys.stderr", io.StringIO()) as err, patch("sys.stdout", io.StringIO()):
                with patch.object(vp, "_read_file") as read, patch.object(Path, "open") as opened:
                    self.assertEqual(self.run_cli(args), 1)
                    read.assert_not_called()
                    opened.assert_not_called()
                self.assertEqual(json.loads(err.getvalue())["code"], "invalid-arguments")

    def test_digest_rejects_trailing_newline(self):
        draft = vp.load_json_file(vp.DEFAULT_MANIFEST)
        draft["pinnedInputs"][vp.TEMPLATE_PATH] += "\n"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify(draft)
        self.assertEqual(ctx.exception.code, "invalid-digest-format")
        self.assertFalse(vp.is_sha256_digest("sha256:" + "a" * 64 + "\n"))

    # --- Row 1 (R3): Monitor appointment ---

    def test_pending_appointment_alone_blocks_freeze(self):
        root, manifest = self._build_synthetic_workspace()
        manifest["monitorAppointment"] = vp.load_json_file(vp.DEFAULT_MANIFEST)["monitorAppointment"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
        self.assertIsNone(ctx.exception.details["frozenManifestSha256"])
        self.assertEqual(ctx.exception.details["blockers"], ["monitor-appointment-pending"])

    def test_operational_owners_cannot_also_own_the_monitor(self):
        root, manifest = self._build_synthetic_workspace()
        for role in ("operator", "cleanupOwner"):
            with self.subTest(role=role):
                changed = deepcopy(manifest)
                changed["principals"][role]["owner"] = manifest["monitorAppointment"]["appointedOwner"]
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(changed, repo_root=root)
                self.assertEqual(ctx.exception.code, "monitor-owner-overlap")

    def test_monitor_appointment_accepts_readonly_distinct_and_refuses_overlap_or_write_authority(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = self.freeze(manifest, repo_root=root)
        self.assertEqual(frozen["status"], "FROZEN_FOR_REVIEW")
        self.assertTrue(frozen["monitorAppointment"]["appointed"])

        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        def mutate_monitor_and_repin(mutator):
            m_copy = deepcopy(manifest)
            mon = vp.load_json_file(root / monitor_rel)
            mutator(mon, m_copy)
            _write_json(root / monitor_rel, mon)
            self._repin_with_citations(root, m_copy, monitor_rel)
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
                self.freeze(bad, repo_root=root)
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
                self.freeze(bad, repo_root=root)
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
                self.freeze(bad, repo_root=root)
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
                        self.freeze(bad, repo_root=root)
                    self.assertEqual(ctx.exception.code, "monitor-write-or-publish-authority-forbidden")
                finally:
                    (root / monitor_rel).write_bytes(orig_monitor_bytes)

        for expected_code, mutate in (
            ("monitor-resource-scope-invalid", lambda mon, _: mon["resourceScope"].update(sinkPrefix="hx419/")),
            ("monitor-permissions-incomplete", lambda mon, _: mon["permissionsMatrix"]["allowedOperations"].pop("source")),
            ("monitor-verdict-boundary-mismatch", lambda mon, _: mon["verdictBoundary"]["reads"].remove("head")),
            ("monitor-attempt-scope-mismatch", lambda mon, _: mon.update(attemptId="different-attempt")),
        ):
            with self.subTest(expected_code=expected_code):
                try:
                    bad = mutate_monitor_and_repin(mutate)
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        self.freeze(bad, repo_root=root)
                    self.assertEqual(ctx.exception.code, expected_code)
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
                self.freeze(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-unknown-permission-domain")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Non-read-only mode refused.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, _man: mon["permissionsMatrix"].__setitem__("mode", "read-write")
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-authority-not-read-only")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

        # Authority boundary flag tampered refused.
        try:
            bad = mutate_monitor_and_repin(
                lambda mon, _man: mon["authorityBoundaries"].__setitem__("canPublishCheckpoint", True)
            )
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "monitor-authority-boundary-invalid")
        finally:
            (root / monitor_rel).write_bytes(orig_monitor_bytes)

    # --- Row 2 (R3): Incomplete binding withholds freeze ---

    def test_each_workload_ceiling_is_required_even_with_current_binding_digest(self):
        root, manifest = self._build_synthetic_workspace()
        for name in ("records", "queue", "bytes", "cost", "setupMs", "caseMs", "catchUpMs", "teardownMs"):
            with self.subTest(name=name):
                changed = deepcopy(manifest)
                row = changed["bindings"][9]
                del row["binding"]["budgets"][name]
                row["evidence"][0]["bindingSha256"] = vp.sha256_bytes(vp.canonical_json_bytes(row["binding"]))
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(changed, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIsNone(ctx.exception.details["frozenManifestSha256"])
                self.assertEqual(ctx.exception.details["blockers"], [row["refusal"]])
                self.assertEqual(ctx.exception.details["unresolvedBindings"][0]["reasons"],
                                 [f"binding-budget-missing-or-invalid:{name}"])

    def test_historical_evidence_cannot_substitute_for_current_owner_proof(self):
        root, manifest = self._build_synthetic_workspace()
        for path, digest in vp.load_json_file(vp.DEFAULT_MANIFEST)["pinnedInputs"].items():
            with self.subTest(path=path):
                changed = deepcopy(manifest)
                row = changed["bindings"][6]
                row["evidence"][0].update(path=path, sha256=digest)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(changed, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIn("evidence[0]-historical-input", ctx.exception.details["unresolvedBindings"][0]["reasons"])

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
                    self.freeze(incomplete, repo_root=root)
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
                    self.freeze(incomplete, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                unresolved = ctx.exception.details["unresolvedBindings"]
                self.assertEqual(unresolved[0]["refusal"], expected_refusal)
                self.assertIn(expected_reason, unresolved[0]["reasons"])

    # --- Row 3 (R15): Provider & placement trace ---

    def test_reviewed_sink_map_must_include_the_appointed_key(self):
        root, manifest = self._build_synthetic_workspace()
        placement = manifest["evidenceDestinationAndPlacement"]
        placement["sinkAndCheckpointPlacement"]["kmsKeyArnsOrRefs"] = ["kms-ref:unrelated"]
        row = manifest["bindings"][7]
        row["binding"]["dependencyMapSha256"] = vp.sha256_bytes(vp.canonical_json_bytes(placement))
        row["evidence"][0]["bindingSha256"] = vp.sha256_bytes(vp.canonical_json_bytes(row["binding"]))
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.details["blockers"], ["durable-inventory-unproven"])
        self.assertIn("binding-placement-or-resource-mismatch:kmsKeyRef",
                      ctx.exception.details["unresolvedBindings"][0]["reasons"])

    def test_provider_identities_and_evidence_destination_placement_independence(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = self.freeze(manifest, repo_root=root)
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
                    self.freeze(shared, repo_root=root)
                self.assertEqual(ctx.exception.code, "evidence-destination-primary-dependency")
                self.assertIn(dim, ctx.exception.details["sharedDependencies"])

        # Shared primary dependency on sink or observer placement also refuses.
        shared_sink = deepcopy(manifest)
        shared_sink["evidenceDestinationAndPlacement"]["sinkAndCheckpointPlacement"]["dnsZones"].append(
            "primary.hx419.internal"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(shared_sink, repo_root=root)
        self.assertEqual(ctx.exception.code, "sink-placement-primary-dependency")

        shared_obs = deepcopy(manifest)
        shared_obs["evidenceDestinationAndPlacement"]["independentObserverPlacement"]["identityDomains"].append(
            "idp-disposable-primary"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(shared_obs, repo_root=root)
        self.assertEqual(ctx.exception.code, "observer-placement-primary-dependency")

        # Unpinned provider identity refuses.
        bad_provider = deepcopy(manifest)
        bad_provider["providerIdentities"]["sink"]["artifactPath"] = "synthetic/unpinned-file.json"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_provider, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-unpinned")

    # --- Row 4 (R3): Complete freeze & authority/hold invariants ---

    def test_complete_freeze_canonical_digest_and_authority_hold_guards(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = self.freeze(manifest, repo_root=root)
        canonical = frozen["canonicalBytes"]
        digest = frozen["frozenManifestSha256"]

        self.assertTrue(vp.is_sha256_digest(digest))
        self.assertEqual("sha256:" + hashlib.sha256(canonical).hexdigest(), digest)
        self.assertFalse(frozen["runReady"])
        self.assertIsNone(frozen["ratifiedMaximumMs"])
        self.assertTrue(frozen["detachedAuthorizationUnset"])
        self.assertTrue(frozen["story414HoldsIntact"])
        payload = json.loads(canonical)
        for field in ("ratifiedMaximumMs", "frozenManifestSha256"):
            self.assertIsNone(payload[field])
            changed = deepcopy(manifest)
            del changed[field]
            with self.assertRaises(vp.PreflightRefusal):
                self.freeze(changed, repo_root=root)

        # Independent rehash verifies exact frozen bytes.
        verified = self.verify_frozen(canonical, digest, repo_root=root)
        self.assertEqual(verified["status"], "VERIFIED_FROZEN")
        self.assertEqual(verified["frozenManifestSha256"], digest)
        noncanonical = json.dumps(json.loads(canonical), indent=2).encode()
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify_frozen(noncanonical, "sha256:" + hashlib.sha256(noncanonical).hexdigest(), repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

        # CLI round-trip: --freeze --write-frozen -> --verify-frozen --expected-digest.
        manifest_file = root / "complete-manifest.json"
        frozen_file = root / "frozen-manifest.json"
        _write_json(manifest_file, manifest)
        out_freeze = io.StringIO()
        with patch("sys.stdout", out_freeze):
            rc = self.run_cli([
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
            rc2 = self.run_cli([
                "--repo-root", str(root),
                "--verify-frozen", str(frozen_file),
                "--expected-digest", cli_digest,
            ])
        self.assertEqual(rc2, 0)
        self.assertEqual(json.loads(out_verify.getvalue())["status"], "VERIFIED_FROZEN")

        archive = root / vp.EXPORTER_ARTIFACT_PATH
        original_archive = archive.read_bytes()
        with patch("sys.stderr", io.StringIO()):
            rc = self.run_cli([
                "--repo-root", str(root), "--manifest", str(manifest_file),
                "--freeze", "--write-frozen", str(archive),
            ])
        self.assertEqual(rc, 1)
        self.assertEqual(archive.read_bytes(), original_archive)

        # Detached row #13 set must refuse.
        for field in ("owner", "binding", "evidence"):
            with self.subTest(detached_field=field):
                bad = deepcopy(manifest)
                bad["bindings"][12][field] = "unauthorized-prefill"
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(bad, repo_root=root)
                self.assertEqual(ctx.exception.code, "detached-authorization-must-be-unset")

        # A caller cannot repin a template that relabels the detached row.
        original_template = (root / vp.TEMPLATE_PATH).read_bytes()
        try:
            tampered_template = vp.load_json_bytes(original_template, vp.TEMPLATE_PATH)
            tampered_template["bindings"][12]["detached"] = False
            _write_json(root / vp.TEMPLATE_PATH, tampered_template)
            bad = deepcopy(manifest)
            bad["bindings"][12]["detached"] = False
            bad["pinnedInputs"][vp.TEMPLATE_PATH] = vp.sha256_bytes((root / vp.TEMPLATE_PATH).read_bytes())
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(bad, repo_root=root)
            self.assertEqual(ctx.exception.code, "binding-template-mismatch")
        finally:
            (root / vp.TEMPLATE_PATH).write_bytes(original_template)

        # runReady=True must refuse.
        bad_ready = deepcopy(manifest)
        bad_ready["runReady"] = True
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_ready, repo_root=root)
        self.assertEqual(ctx.exception.code, "run-ready-must-be-false")

        # ratifiedMaximumMs != null must refuse.
        bad_max = deepcopy(manifest)
        bad_max["ratifiedMaximumMs"] = 5000
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_max, repo_root=root)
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
                    self.freeze(bad_hold, repo_root=root)
                self.assertEqual(ctx.exception.code, "story-414-hold-changed")

    # --- Row 5 (R3): Changed input invalidates prior review ---

    def test_cli_requires_reviewed_digest_even_for_valid_canonical_edit(self):
        root, manifest = self._build_synthetic_workspace()
        original = self.freeze(manifest, repo_root=root)
        limits = manifest["bindings"][0]["offlineLimits"]
        limits[0] = limits[0][0].swapcase() + limits[0][1:]
        changed = self.freeze(manifest, repo_root=root)
        path = root / "changed.json"
        path.write_bytes(changed["canonicalBytes"])
        args = ["--repo-root", str(root), "--verify-frozen", str(path), "--expected-digest"]
        with patch("sys.stdout", io.StringIO()):
            self.assertEqual(self.run_cli([*args, changed["frozenManifestSha256"]]), 0)
        with patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(self.run_cli([*args, original["frozenManifestSha256"]]), 1)
            self.assertEqual(json.loads(err.getvalue())["code"], "fresh-review-required")

    def test_one_byte_mutation_to_frozen_manifest_or_any_pinned_input_invalidates_review(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = self.freeze(manifest, repo_root=root)
        canonical = frozen["canonicalBytes"]
        digest = frozen["frozenManifestSha256"]

        # Mutate 1 byte of the frozen canonical manifest bytes.
        mutated_bytes = canonical + b" "
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify_frozen(mutated_bytes, digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

        # Flip 1 byte inside the frozen manifest text.
        flipped = canonical.replace(b"attempt-001", b"attempt-002", 1)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify_frozen(flipped, digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

        # Mutate 1 byte of pinned input files on disk while frozen manifest stays unchanged.
        for rel_path in manifest["pinnedInputs"]:
            with self.subTest(mutated_input=rel_path):
                target = root / rel_path
                original = target.read_bytes()
                try:
                    target.write_bytes(original + b"\n")
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        self.verify_frozen(canonical, digest, repo_root=root)
                    self.assertEqual(ctx.exception.code, "fresh-review-required")
                finally:
                    target.write_bytes(original)

        # CLI --verify-frozen returns exit code 1 with fresh-review-required on mutated manifest.
        bad_file = root / "tampered-frozen.json"
        bad_file.write_bytes(mutated_bytes)
        stderr = io.StringIO()
        with patch("sys.stderr", stderr):
            rc = self.run_cli([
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
                self.freeze(re_pinned, repo_root=root)
            self.assertEqual(ctx.exception.code, "story-414-hold-changed")
        finally:
            verif_path.write_bytes(orig)

        # Path traversal in pinnedInputs is refused.
        traversal = deepcopy(manifest)
        traversal["pinnedInputs"]["../outside.txt"] = "sha256:" + "0" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(traversal, repo_root=root)
        self.assertEqual(ctx.exception.code, "path-out-of-scope")

    def test_invalid_paths_and_unreadable_inputs_refuse_and_invalidate_review(self):
        root, manifest = self._build_synthetic_workspace()
        frozen = self.freeze(manifest, repo_root=root)
        raw = frozen["canonicalBytes"]
        for path in ("bad\x00path", "loop", "x" * 4096, "absent/../" + vp.TEMPLATE_PATH):
            if path == "loop":
                (root / path).symlink_to(path)
            with self.subTest(path=path[:10]):
                bad = json.loads(raw)
                bad["pinnedInputs"][path] = manifest["pinnedInputs"][vp.TEMPLATE_PATH]
                with self.assertRaises(vp.PreflightRefusal):
                    self.verify(bad, repo_root=root)
                modified = vp.canonical_json_bytes(bad)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.verify_frozen(modified, vp.sha256_bytes(modified), repo_root=root)
                self.assertEqual(ctx.exception.code, "fresh-review-required")
        with patch.object(Path, "read_bytes", side_effect=PermissionError("read refused")):
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(manifest, repo_root=root)
            self.assertEqual(ctx.exception.code, "pinned-input-digest-mismatch")
            self.assertIn(ctx.exception.details["path"], manifest["pinnedInputs"])
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.verify_frozen(raw, frozen["frozenManifestSha256"], repo_root=root)
            self.assertEqual(ctx.exception.code, "fresh-review-required")
        with patch("sys.stderr", io.StringIO()) as err:
            self.assertEqual(self.run_cli(["--verify-frozen", str(root / "absent"),
                                           "--expected-digest", frozen["frozenManifestSha256"]]), 1)
            self.assertEqual(json.loads(err.getvalue())["code"], "fresh-review-required")

    def test_unreadable_offline_citation_invalidates_review(self):
        root, manifest = self._build_synthetic_workspace()
        citation = manifest["bindings"][0]["availableOfflineEvidence"][0]
        copy = root / "citation.json"
        shutil.copyfile(root / citation["path"], copy)
        citation["path"] = copy.name
        frozen = self.freeze(manifest, repo_root=root)
        copy.unlink()
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "available-offline-evidence-digest-mismatch")
        self.assertEqual(ctx.exception.details["path"], copy.name)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify_frozen(frozen["canonicalBytes"], frozen["frozenManifestSha256"], repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")

    def test_story414_rejects_repinned_case_or_reference_substitution(self):
        root, manifest = self._build_synthetic_workspace()
        path = root / vp.VERIFICATION_S414_PATH
        original = json.loads(path.read_bytes())
        for field in ("negativeCases", "requiredPublicReferences"):
            with self.subTest(field=field):
                changed = deepcopy(original)
                if field == "negativeCases":
                    changed[field][0][1] = "substitute-operation"
                else:
                    changed[field] = {"substitute-reference": None}
                _write_json(path, changed)
                manifest["pinnedInputs"][vp.VERIFICATION_S414_PATH] = vp.sha256_bytes(path.read_bytes())
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(manifest, repo_root=root)
                self.assertEqual(ctx.exception.code, "story-414-hold-changed")

    def test_story414_hold_types_are_exact(self):
        for field, value in (("replacementApproved", 0), ("downstreamGatesOpen", 0.0),
                             ("outstandingAccessChecks", 17.0)):
            with self.subTest(field=field):
                draft = vp.load_json_file(vp.DEFAULT_MANIFEST)
                draft["story414"][field] = value
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.verify(draft)
                self.assertEqual(ctx.exception.code, "story-414-hold-changed")

    def test_story429_rejects_substituted_revisions_and_repinned_observations(self):
        root, manifest = self._build_synthetic_workspace()
        for field in ("acceptedCandidateRevision", "landedCommit"):
            with self.subTest(field=field):
                changed = deepcopy(manifest)
                changed["story429Candidate"][field] = "0" * 40
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(changed, repo_root=root)
                self.assertEqual(ctx.exception.code, "candidate-provenance-mismatch")
        path = root / vp.OBSERVATIONS_PATH
        path.write_bytes(path.read_bytes() + b"\n")
        self._repin_with_citations(root, manifest, vp.OBSERVATIONS_PATH)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "candidate-provenance-mismatch")

    def _repin_with_citations(self, root: Path, manifest: dict, name: str) -> str:
        digest = vp.sha256_bytes((root / name).read_bytes())
        manifest["pinnedInputs"][name] = digest
        for row in manifest["bindings"][:12]:
            for citation in row["availableOfflineEvidence"] + row["evidence"]:
                if citation["path"] == name:
                    citation["sha256"] = digest
        return digest

    def test_story429_consistently_repinned_substitute_and_false_length_refuse(self):
        for substitute in (False, True):
            with self.subTest(substitute=substitute):
                root, manifest = self._build_synthetic_workspace()
                archive = root / vp.EXPORTER_ARTIFACT_PATH
                if substitute:
                    archive.write_bytes(archive.read_bytes() + b"X")
                digest = self._repin_with_citations(root, manifest, vp.EXPORTER_ARTIFACT_PATH)
                size = archive.stat().st_size + (0 if substitute else 1)
                manifest["story429Candidate"]["artifact"].update(sha256=digest, size=size)
                receipt = vp.load_json_file(root / vp.BUILD_RECEIPT_PATH)
                receipt["artifact"].update(sha256=digest[7:], size=size)
                for name in (vp.ISOLATED_PROFILE_PATH, vp.STAGING_PROFILE_PATH):
                    profile = vp.load_json_file(root / name)
                    profile["candidate"]["artifact"] = receipt["artifact"]
                    _write_json(root / name, profile)
                    pin = self._repin_with_citations(root, manifest, name)
                    receipt["renderedSettingsSha256"][Path(name).name] = pin[7:]
                _write_json(root / vp.BUILD_RECEIPT_PATH, receipt)
                self._repin_with_citations(root, manifest, vp.BUILD_RECEIPT_PATH)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(manifest, repo_root=root)
                self.assertEqual(ctx.exception.code, "candidate-provenance-mismatch")
                if not substitute:
                    self.assertIn("size", ctx.exception.message)

    def test_principals_completeness_and_omission_are_enforced(self):
        root, manifest = self._build_synthetic_workspace()

        # Omitted principals block or omitted role refuses structurally.
        omitted_block = deepcopy(manifest)
        del omitted_block["principals"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(omitted_block, repo_root=root)
        self.assertEqual(ctx.exception.code, "principals-invalid")

        omitted_role = deepcopy(manifest)
        del omitted_role["principals"]["exporter"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(omitted_role, repo_root=root)
        self.assertEqual(ctx.exception.code, "principals-invalid")

        # Null or blank owner/principal on any required role withholds freeze.
        for role in ("operator", "exporter", "checkpointPublisher", "cleanupOwner"):
            for field, expected_prefix in (("owner", "principal-owner-missing"), ("principal", "principal-id-missing")):
                with self.subTest(role=role, field=field):
                    null_entry = deepcopy(manifest)
                    null_entry["principals"][role][field] = None
                    with self.assertRaises(vp.PreflightRefusal) as ctx:
                        self.freeze(null_entry, repo_root=root)
                    self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                    self.assertIn(f"{expected_prefix}:{role}", ctx.exception.details["blockers"])

        # Null independentMonitor entry fails registry match against appointed monitor.
        null_monitor = deepcopy(manifest)
        null_monitor["principals"]["independentMonitor"]["principal"] = None
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(null_monitor, repo_root=root)
        self.assertEqual(ctx.exception.code, "monitor-principal-registry-mismatch")

    def test_unpinned_or_mismatched_evidence_and_provider_paths_refuse(self):
        root, manifest = self._build_synthetic_workspace()

        # Unpinned binding.evidence reference refuses.
        unpinned_ev = deepcopy(manifest)
        unpinned_ev["bindings"][0]["evidence"] = [
            {"reference": "synthetic/not-in-pinned-inputs.json", "sha256": "sha256:" + "a" * 64}
        ]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(unpinned_ev, repo_root=root)
        self.assertEqual(ctx.exception.code, "evidence-unpinned")

        # Mismatched binding.evidence digest refuses.
        bad_ev_digest = deepcopy(manifest)
        bad_ev_digest["bindings"][0]["evidence"][0]["sha256"] = "sha256:" + "b" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_ev_digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "evidence-digest-mismatch")

        # Omitted providerIdentities.<role>.artifactPath refuses.
        omitted_art = deepcopy(manifest)
        del omitted_art["providerIdentities"]["source"]["artifactPath"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(omitted_art, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-unpinned")

        # Mismatched providerIdentities.<role>.sha256 refuses.
        bad_prov_digest = deepcopy(manifest)
        bad_prov_digest["providerIdentities"]["exporter"]["sha256"] = "sha256:" + "c" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_prov_digest, repo_root=root)
        self.assertEqual(ctx.exception.code, "provider-identity-digest-mismatch")

        for signature, expected_code in (
            (None, "monitor-signature-missing"),
            ({"path": "synthetic/unpinned.sig", "sha256": "sha256:" + "d" * 64}, "monitor-signature-unpinned"),
            ({**manifest["monitorAppointment"]["signature"], "sha256": "sha256:" + "e" * 64},
             "monitor-signature-digest-mismatch"),
        ):
            with self.subTest(expected_code=expected_code):
                modified = deepcopy(manifest)
                modified["monitorAppointment"]["signature"] = signature
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(modified, repo_root=root)
                self.assertEqual(ctx.exception.code, expected_code)

    def test_signed_appointment_requires_independent_trust_and_exact_bytes(self):
        root, manifest = self._build_synthetic_workspace()
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "monitor-administrator-key-required")

        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(manifest, repo_root=root, administrator_public_key=root.parent)
        self.assertEqual(ctx.exception.code, "monitor-administrator-key-invalid")

        packet_key = root / "packet-key.pub"
        shutil.copy2(self.administrator_public_key, packet_key)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(manifest, repo_root=root, administrator_public_key=packet_key)
        self.assertEqual(ctx.exception.code, "monitor-administrator-key-in-packet")

        other_key = root.parent / "other-synthetic-key"
        subprocess.run(["/usr/bin/ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(other_key)],
                       capture_output=True, check=True)
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            vp.freeze_manifest(manifest, repo_root=root, administrator_public_key=other_key.with_suffix(".pub"))
        self.assertEqual(ctx.exception.code, "monitor-signature-invalid")

        monitor_path = manifest["monitorAppointment"]["requestPath"]
        record = vp.load_json_file(root / monitor_path)
        record["notes"] = "Changed bytes with the same appointment fields."
        _write_json(root / monitor_path, record)
        manifest["pinnedInputs"][monitor_path] = vp.sha256_bytes((root / monitor_path).read_bytes())
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "monitor-signature-invalid")

        signature_path = manifest["monitorAppointment"]["signature"]["path"]
        (root / signature_path).unlink()
        subprocess.run(
            ["/usr/bin/ssh-keygen", "-Y", "sign", "-f", str(self.administrator_public_key.with_suffix("")),
             "-n", "synthetic-other-decision", str(root / monitor_path)],
            capture_output=True, check=True,
        )
        signature_digest = vp.sha256_bytes((root / signature_path).read_bytes())
        manifest["pinnedInputs"][signature_path] = signature_digest
        manifest["monitorAppointment"]["signature"]["sha256"] = signature_digest
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(manifest, repo_root=root)
        self.assertEqual(ctx.exception.code, "monitor-signature-invalid")

    def test_structured_evidence_covers_each_claim_and_matches_exact_inputs(self):
        root, manifest = self._build_synthetic_workspace()
        rows = {row["refusal"]: index for index, row in enumerate(manifest["bindings"])}
        for refusal, claim in (
            ("effect-coverage-unproven", "producer:login"),
            ("common-cut-unproven", "producer:witnessed-re-add"),
            ("durable-inventory-unproven", "exact-version-readback"),
            ("durable-inventory-unproven", "fenced-head-publication"),
        ):
            with self.subTest(refusal=refusal, claim=claim):
                modified = deepcopy(manifest)
                modified["bindings"][rows[refusal]]["evidence"][0]["covers"].remove(claim)
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(modified, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertEqual(ctx.exception.details["unresolvedBindings"][0]["refusal"], refusal)
                self.assertIn(f"owner-proof-missing:{claim}", ctx.exception.details["unresolvedBindings"][0]["reasons"])

        for refusal, mutate, reason in (
            ("common-cut-unproven", lambda row: row["evidence"][0].update(scope={"runId": "other", "attemptId": "a"}),
             "evidence[0]-attempt-scope-mismatch"),
            ("common-cut-unproven", lambda row: row["binding"].update(epoch="changed"),
             "evidence[0]-binding-digest-mismatch"),
            ("durable-inventory-unproven", lambda row: row["evidence"][0].update(owner="different-owner"),
             "evidence[0]-owner-mismatch"),
            ("isolated-source-unbound", lambda row: row.update(binding="placeholder"), "binding-invalid-type"),
        ):
            with self.subTest(reason=reason):
                modified = deepcopy(manifest)
                mutate(modified["bindings"][rows[refusal]])
                with self.assertRaises(vp.PreflightRefusal) as ctx:
                    self.freeze(modified, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIn(reason, ctx.exception.details["unresolvedBindings"][0]["reasons"])

        unrelated = deepcopy(manifest)
        unrelated["providerIdentities"]["sink"] = unrelated["providerIdentities"]["source"]
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(unrelated, repo_root=root)
        self.assertIn("provider-identity-binding-mismatch:sink", ctx.exception.details["unresolvedBindings"][0]["reasons"])

        other_destination = deepcopy(manifest)
        other_destination["evidenceDestinationAndPlacement"]["evidenceDestination"]["proposedFuturePath"] += "other/"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(other_destination, repo_root=root)
        reasons = {row["refusal"]: row["reasons"] for row in ctx.exception.details["unresolvedBindings"]}
        self.assertIn("binding-placement-or-resource-mismatch:evidenceDestinationPath", reasons["attempt-unbound"])
        self.assertIn("binding-placement-or-resource-mismatch:dependencyMapSha256", reasons["failure-domain-independence-unproven"])

    def test_freeze_status_and_frozen_manifest_sha_validation(self):
        root, manifest = self._build_synthetic_workspace()

        # verify_manifest refuses non-null/tampered frozenManifestSha256 under FROZEN_FOR_REVIEW.
        tampered_verify = deepcopy(manifest)
        tampered_verify["freezeStatus"] = "FROZEN_FOR_REVIEW"
        tampered_verify["frozenManifestSha256"] = "sha256:" + "f" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify(tampered_verify, repo_root=root)
        self.assertEqual(ctx.exception.code, "frozen-manifest-sha-must-be-null")

        # freeze_manifest refuses invalid freezeStatus and non-null frozenManifestSha256.
        bad_status = deepcopy(manifest)
        bad_status["freezeStatus"] = "UNKNOWN_STATUS"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_status, repo_root=root)
        self.assertEqual(ctx.exception.code, "freeze-status-invalid")

        bad_sha = deepcopy(manifest)
        bad_sha["frozenManifestSha256"] = "sha256:" + "1" * 64
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_sha, repo_root=root)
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
                    self.freeze(incomplete, repo_root=root)
                self.assertEqual(ctx.exception.code, "WITHHELD_INCOMPLETE_EVIDENCE")
                self.assertIn(expected_reason, ctx.exception.details["unresolvedBindings"][0]["reasons"])

    def test_story429_provenance_verdict_boundary_and_downstream_gates_cross_checks(self):
        root, manifest = self._build_synthetic_workspace()
        monitor_rel = manifest["monitorAppointment"]["requestPath"]

        # Tampered downstreamGates refuses.
        bad_gates = deepcopy(manifest)
        bad_gates["downstreamGates"]["story49Ratification"] = "RATIFIED"
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.freeze(bad_gates, repo_root=root)
        self.assertEqual(ctx.exception.code, "downstream-gates-changed")

        # Tampered build-receipt.json renderedSettingsSha256 refuses even if re-pinned.
        receipt_path = root / vp.BUILD_RECEIPT_PATH
        orig_receipt = receipt_path.read_bytes()
        try:
            doc = vp.load_json_bytes(orig_receipt, vp.BUILD_RECEIPT_PATH)
            doc["renderedSettingsSha256"]["staging-intended.json"] = "0" * 64
            _write_json(receipt_path, doc)
            m_copy = deepcopy(manifest)
            self._repin_with_citations(root, m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(m_copy, repo_root=root)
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
            self._repin_with_citations(root, m_copy, vp.STAGING_PROFILE_PATH)
            self._repin_with_citations(root, m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(m_copy, repo_root=root)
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
            self._repin_with_citations(root, m_copy, vp.STAGING_PROFILE_PATH)
            self._repin_with_citations(root, m_copy, vp.BUILD_RECEIPT_PATH)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(m_copy, repo_root=root)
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
            self._repin_with_citations(root, m_copy, monitor_rel)
            with self.assertRaises(vp.PreflightRefusal) as ctx:
                self.freeze(m_copy, repo_root=root)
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
                    self.freeze(bad, repo_root=root)
                self.assertEqual(ctx.exception.code, "placement-field-invalid")

        # Even when reconciliationStatus is UNRESOLVED_PLACEMENT_PENDING, sink/observer overlap with primary refuses.
        pending_sink_overlap = deepcopy(manifest)
        pending_sink_overlap["evidenceDestinationAndPlacement"]["reconciliationStatus"] = "UNRESOLVED_PLACEMENT_PENDING"
        pending_sink_overlap["evidenceDestinationAndPlacement"]["sinkAndCheckpointPlacement"]["tlsTrustRoots"].append(
            "ca-disposable-primary-a"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify(pending_sink_overlap, repo_root=root)
        self.assertEqual(ctx.exception.code, "sink-placement-primary-dependency")

        pending_obs_overlap = deepcopy(manifest)
        pending_obs_overlap["evidenceDestinationAndPlacement"]["reconciliationStatus"] = "UNRESOLVED_PLACEMENT_PENDING"
        pending_obs_overlap["evidenceDestinationAndPlacement"]["independentObserverPlacement"]["tlsTrustRoots"].append(
            "ca-disposable-primary-a"
        )
        with self.assertRaises(vp.PreflightRefusal) as ctx:
            self.verify(pending_obs_overlap, repo_root=root)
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
                self.freeze(m_copy, repo_root=root)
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
                        self.freeze(m_copy, repo_root=root)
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
            self.verify_frozen(raw_malformed, vp.sha256_bytes(raw_malformed), repo_root=root)
        self.assertEqual(ctx.exception.code, "fresh-review-required")


if __name__ == "__main__":
    unittest.main()
