"""Offline behavior tests for the two Story 4.14 decision packages."""

import copy
from datetime import timedelta
import importlib.util
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
from uuid import uuid4

import candidate
import staging_stage1_prep as prep


def repo_refs(value):
    if isinstance(value, dict):
        if set(value) == {"path", "sha256"}:
            yield value["path"]
        for item in value.values():
            yield from repo_refs(item)
    elif isinstance(value, list):
        for item in value:
            yield from repo_refs(item)


class FakeNativeClient:
    ca = b"synthetic CA never written"
    context = "synthetic@node1"

    def __init__(self):
        self.uid = prep.CLUSTER_UID
        self.username = prep.ADMIN
        self.direct_bindings = []
        self.group_bindings = []
        self.pins = {}
        self.collision = None
        self.calls = []

    def whoami(self):
        return {"username": self.username, "groups": prep.GROUPS, "credentialPublicIdentitySha256": "a" * 64}

    def get(self, endpoint, *, optional=False):
        self.calls.append(endpoint)
        suffix = endpoint.rsplit("/", 1)[-1]
        if endpoint == "/api/v1/namespaces/kube-system":
            return {"metadata": {"name": "kube-system", "uid": self.uid, "token": "SECRET RESPONSE SENTINEL"}}
        if endpoint == "/version":
            return {"gitVersion": "v1.36.7", "token": "SECRET RESPONSE SENTINEL"}
        if suffix in prep.CONTROLLERS:
            return {"metadata": {"name": suffix, "uid": prep.CONTROLLERS[suffix], "resourceVersion": "123", "secret": "SECRET RESPONSE SENTINEL"}}
        if endpoint == prep.CSR_RESOURCE:
            return {"items": []}
        if endpoint.endswith("/clusterrolebindings"):
            groups = [{"metadata": {"name": name}, "roleRef": {"apiGroup": "rbac.authorization.k8s.io", "kind": "ClusterRole", "name": name},
                       "subjects": [{"kind": "Group", "name": "system:authenticated"}]} for name in self.group_bindings]
            return {"items": self.direct_bindings + groups}
        if endpoint.endswith("/rolebindings"):
            return {"items": []}
        if suffix in prep.BUILTIN_RULES:
            return {"metadata": {"name": suffix}, "rules": copy.deepcopy(prep.BUILTIN_RULES[suffix])}
        if endpoint in self.pins:
            return {"metadata": {"name": suffix, **self.pins[endpoint]}}
        if endpoint == self.collision:
            return {"metadata": {"name": suffix}}
        if optional:
            return None
        raise AssertionError(endpoint)


class StageOnePreparationTests(unittest.TestCase):
    def setUp(self):
        self.temp = self.enterContext(tempfile.TemporaryDirectory())
        self.root = Path(self.temp) / "repository"
        self.root.mkdir()
        self.evidence = self.root / "stage1-evidence"
        self.evidence.mkdir()
        self.custody = Path(self.temp) / "custody"
        self.custody.mkdir(mode=0o700)
        checkpoint = (prep.ROOT / prep.CHECKPOINT).read_bytes()
        checkpoint_data = prep.object_json(checkpoint)
        _, raw = prep.verified_ref(checkpoint_data["identities"]["qualificationEvidence"])
        self.qualification = prep.object_json(raw)
        baseline = self.qualification["expectedInheritedRbacBaselineVerified"]
        self.client = FakeNativeClient()
        self.client.group_bindings = baseline["systemAuthenticatedClusterRoleBindings"]
        for name, endpoint in (("passthroughBinding", f"{prep.RBAC_API}/clusterrolebindings/calico-tiered-policy-passthrough"),
                               ("passthroughRole", f"{prep.RBAC_API}/clusterroles/calico-tiered-policy-passthrough"),
                               ("aggregateAPIService", "/apis/apiregistration.k8s.io/v1/apiservices/v3.projectcalico.org")):
            self.client.pins[endpoint] = baseline["calicoPins"][name]
        paths = {prep.CHECKPOINT, prep.TOOL, *candidate.OFF_HOST_DESIGN, "eng/staging-secrets/source-evidence.json",
                 *repo_refs(checkpoint_data), *(f"eng/staging-foundation/{name}" for name in candidate.SOURCE_PINS),
                 *(f"eng/staging-foundation/{name}" for name in ("gates.assessed.json", "unblocking.assessed.json", "candidate.py",
                                                               "candidate_probe.py", "preflight.py", "cni_probe.py"))}
        for path in paths:
            source = prep.ROOT / path
            target = self.root / path
            target.parent.mkdir(parents=True, exist_ok=True)
            if source.is_file():
                shutil.copyfile(source, target)
        self.checkpoint = checkpoint
        self.enterContext(mock.patch.object(prep, "revision", return_value="a" * 40))
        self.tls = self.enterContext(mock.patch.object(prep, "target_tls", return_value={
            "ipSans": [prep.SERVER_IP], "tlsVersion": "TLSv1.3", "serverCertificateDerSha256": "b" * 64,
        }))
        self.native = self.enterContext(mock.patch.object(prep, "NativeClient", return_value=self.client))

    def observe(self):
        return prep.observe_target(self.evidence / "observation", root=self.root)

    def test_read_only_target_projection_preserves_checkpoint_and_excludes_secrets(self):
        input_path = self.observe()
        receipt_path = input_path.with_name("target-observation.json")
        receipt = prep.object_json(receipt_path.read_bytes())
        observed = prep.object_json(input_path.read_bytes())
        original = prep.object_json(self.checkpoint)
        self.assertEqual(prep.repo_ref(receipt_path, self.root), observed.pop("target")["identityEvidence"])
        original.pop("target")
        self.assertEqual(original, observed)
        self.assertEqual(self.checkpoint, (self.root / prep.CHECKPOINT).read_bytes())
        self.assertFalse(receipt["clusterMutationPerformed"])
        self.assertFalse(receipt["secretsQueried"])
        self.assertTrue(all("secret" not in call for call in self.client.calls))
        self.assertNotIn(b"SECRET RESPONSE SENTINEL", receipt_path.read_bytes())
        self.assertNotIn(b"SECRET RESPONSE SENTINEL", input_path.read_bytes())
        self.assertEqual(receipt["before"], receipt["after"])
        self.assertEqual(set(prep.COLLISIONS), set(receipt["collisions"]))

    def test_observer_refuses_collision_identity_ca_and_inherited_grant_drift(self):
        output = self.evidence / "observation"
        self.client.collision = prep.COLLISIONS["ClusterRole/staging-shared-deploy"]
        with self.assertRaisesRegex(prep.Refusal, "collision"):
            self.observe()
        self.client.collision = None
        self.client.uid = str(uuid4())
        with self.assertRaisesRegex(prep.Refusal, "UID mismatch"):
            self.observe()
        self.client.uid = prep.CLUSTER_UID
        self.client.group_bindings = [*self.client.group_bindings, "unexpected-grant"]
        with self.assertRaisesRegex(prep.Refusal, "RBAC bindings drifted"):
            self.observe()
        self.client.group_bindings.pop()
        self.tls.side_effect = prep.Refusal("native target CA digest mismatch")
        with self.assertRaisesRegex(prep.Refusal, "CA digest"):
            self.observe()
        self.assertFalse(output.exists())

    def test_native_ca_drift_refuses_before_socket(self):
        with mock.patch.object(prep.socket, "create_connection") as connection:
            with self.assertRaisesRegex(prep.Refusal, "CA digest"):
                self.real_target_tls(b"wrong CA")
            connection.assert_not_called()

    real_target_tls = staticmethod(prep.target_tls)

    def test_target_refresh_verifies_operational_csr_uids_and_fingerprints_and_refuses_reissuance(self):
        initial = self.observe()
        operations = self.evidence / "initial-operations"
        decision = prep.prepare_op_certs(initial, operations, self.custody / "new", root=self.root)
        now = prep.utcnow().replace(microsecond=0)
        expiry = prep.utc(now + timedelta(seconds=prep.EXPIRATION_SECONDS))
        cert_start = prep.utc(now - timedelta(seconds=300))
        certs = {role: {"username": prep.PRINCIPALS[role], "groups": prep.GROUPS, "csrName": prep.CSR_NAMES[role],
                        "csrUid": str(uuid4()), "credentialPublicIdentitySha256": str(index) * 64,
                        "notAfterUtc": expiry, "notBeforeUtc": cert_start,
                        **{key: decision["requests"][role][key] for key in ("csrPemSha256", "publicKeySpkiDerSha256", "requestJsonSha256")}}
                 for index, role in enumerate(prep.ROLES, start=1)}
        auth = operations / "authorization.json"
        sig = operations / "authorization.json.sig"
        prep.write_json(auth, {**decision, "status": "authorized-signed", "authorizationGranted": True,
                               "windowStartUtc": decision["targetBinding"]["observedAt"], "windowEndUtc": prep.utc(now + timedelta(minutes=5))})
        prep.write(sig, b"synthetic signature")
        receipt = operations / "issuance-readback.json"
        prep.write_json(receipt, {"kind": "s414-operational-certificates-issued-v1", "decisionId": prep.OP_CERTS,
                                  "clusterUid": prep.CLUSTER_UID, "caSha256": prep.CA_SHA,
                                  "observedAtUtc": prep.utc(now), "applicationPrincipalIssued": False, "applicationPrincipalBound": False,
                                  "certificates": certs, "signedDecision": {"authorization": prep.repo_ref(auth, self.root), "signature": prep.repo_ref(sig, self.root)}})
        inventory = [{"name": cert["csrName"], "uid": cert["csrUid"], "principal": cert["username"], "conditions": ["Approved"],
                      "certificateNotAfterUtc": expiry, "certificateNotBeforeUtc": cert_start,
                      "certificateDerSha256": cert["credentialPublicIdentitySha256"],
                      **{key: cert[key] for key in ("csrPemSha256", "publicKeySpkiDerSha256", "requestJsonSha256")}}
                     for cert in certs.values()]
        with mock.patch.object(prep, "csr_inventory", return_value=inventory), mock.patch.object(prep, "verify_signature") as signature:
            path = prep.observe_target(self.evidence / "refresh", receipt, root=self.root)
            signature.assert_called_with(auth.read_bytes(), sig.read_bytes(), prep.NAMESPACES[prep.OP_CERTS])
            decision = prep.prepare_stage1(path, self.evidence / "stage1", root=self.root)
            self.assertEqual(prep.repo_ref(receipt, self.root), decision["operationalObserver"])
            with self.assertRaisesRegex(prep.Refusal, "already issued"):
                prep.prepare_op_certs(path, self.evidence / "operations", self.custody / "new", root=self.root)
            for key, value in (("uid", str(uuid4())), ("certificateDerSha256", "a" * 64)):
                with self.subTest(key=key):
                    with mock.patch.dict(inventory[0], {key: value}):
                        with self.assertRaisesRegex(prep.Refusal, "differs from issuance"):
                            prep.observe_target(self.evidence / "drift", receipt, root=self.root)
            inventory.append({"name": "unapproved-application", "principal": prep.PRINCIPALS["app"],
                              "conditions": ["Approved"], "certificateNotAfterUtc": expiry})
            with self.assertRaisesRegex(prep.Refusal, "existing active or pending"):
                prep.observe_target(self.evidence / "drift", receipt, root=self.root)
            old_end = prep.object_json(auth.read_bytes())
            auth.write_bytes(candidate.encoded({**old_end, "windowEndUtc": prep.utc(now)}))
            issuance = prep.object_json(receipt.read_bytes())
            with self.assertRaisesRegex(prep.Refusal, "artifact digest mismatch"):
                prep.issuance_receipt(prep.repo_ref(receipt, self.root), now, self.root)
            issuance["signedDecision"]["authorization"] = prep.repo_ref(auth, self.root)
            receipt.write_bytes(candidate.encoded(issuance))
            with self.assertRaisesRegex(prep.Refusal, "window is inactive"):
                prep.issuance_receipt(prep.repo_ref(receipt, self.root), now, self.root)

    def test_stage1_package_binds_five_rendered_manifests_and_only_four_grants(self):
        input_path = self.observe()
        directory = self.evidence / "stage1"
        doc = prep.prepare_stage1(input_path, directory, root=self.root)
        files = directory / "rendered-manifests"
        self.assertEqual(set(candidate.FILES), {path.name for path in files.iterdir()})
        grants = prep.stage1_documents((files / "00-access-cluster.yaml").read_bytes())
        self.assertEqual(prep.STAGE1_KEYS, {(grant["kind"], grant["metadata"]["name"]) for grant in grants})
        self.assertEqual(grants, doc["stage1Objects"])
        self.assertNotIn(prep.PRINCIPALS["app"].encode(), (files / "00-access-cluster.yaml").read_bytes())
        plan = prep.object_json((directory / "plan.json").read_bytes())
        self.assertEqual(doc["planSha256"], plan["planSha256"])
        self.assertEqual(prep.sha(candidate.encoded({key: value for key, value in plan.items() if key != "planSha256"})), plan["planSha256"])
        self.assertIn(prep.repo_ref(self.root / prep.DESIGN, self.root), plan["sources"]["custodyDesign"])
        self.assertEqual(doc["prerequisiteEvidence"].keys(), {"targetObservation", *(f"predecessor-{story}" for story in candidate.DEPENDENCIES)})
        self.assertIsNone(doc["currentRecoveryPoint"])
        self.assertIsNone(doc["operationalObserver"])
        self.assertFalse(plan["executable"])
        for value in (doc, plan, plan["assessment"]):
            self.assertFalse(value["approvalGranted"])
            self.assertFalse(value["liveAcceptance"])
        signer = self.load_signer()
        with mock.patch.object(signer, "_find_matching_ssh_key", return_value="synthetic-public-only"):
            result = signer.prepare_decisions([directory], window_hours=0.1, refresh=False, dry_run=True,
                                              ssh_dir=Path(self.temp), project_root=self.root)
        self.assertTrue(result["ok"])
        self.assertFalse((directory / "authorization.json").exists())
        self.assertFalse((directory / "authorization.json.sig").exists())
        self.assertEqual("create", doc["operations"]["createExactBytes"][0])
        self.assertEqual("create", doc["operations"]["serverDryRun"][0])

    def test_three_op_certs_are_cn_only_p256_with_private_custody_and_app_excluded(self):
        input_path = self.observe()
        directory = self.evidence / "operational"
        custody = self.custody / "new"
        doc = prep.prepare_op_certs(input_path, directory, custody, root=self.root)
        self.assertEqual({"shared", "env", "observer"}, set(doc["requests"]))
        self.assertFalse(doc["applicationPrincipalIssued"])
        self.assertFalse(doc["applicationPrincipalBound"])
        self.assertEqual({"signerName": "kubernetes.io/kube-apiserver-client", "usages": ["client auth"],
                          "expirationSeconds": 14400, "expectedNotAfterMinusNotBeforeSeconds": 14700}, doc["certificateContract"])
        self.assertEqual(0o700, custody.stat().st_mode & 0o777)
        self.assertEqual(9, len(list(custody.iterdir())))
        self.assertTrue(all(path.stat().st_mode & 0o777 == 0o600 for path in custody.iterdir()))
        for role in prep.ROLES:
            key = (custody / f"{role}.key.pem").read_bytes()
            pem = (custody / f"{role}.csr.pem").read_bytes()
            raw = (custody / f"{role}.csr.json").read_bytes()
            self.assertEqual(f"subject=CN={prep.PRINCIPALS[role]}", prep.cert_subject(pem, "req"))
            self.assertEqual(doc["requests"][role], prep.inspect_request(role, key, pem, raw))
        for artifact in directory.iterdir():
            self.assertNotIn(b"BEGIN PRIVATE KEY", artifact.read_bytes())
            self.assertNotIn(b"BEGIN CERTIFICATE REQUEST", artifact.read_bytes())
        signer = self.load_signer()
        with mock.patch.object(signer, "_find_matching_ssh_key", return_value="synthetic-public-only"):
            result = signer.prepare_decisions([directory], window_hours=0.1, refresh=False, dry_run=True,
                                              ssh_dir=Path(self.temp), project_root=self.root)
        self.assertTrue(result["ok"])
        self.assertFalse((directory / "authorization.json").exists())
        kept = {path.name: prep.sha(path.read_bytes()) for path in custody.iterdir()}
        refresh = prep.prepare_op_certs(input_path, self.evidence / "operational-refresh", custody, root=self.root, reuse=True)
        self.assertEqual(doc["requests"], refresh["requests"])
        self.assertEqual(kept, {path.name: prep.sha(path.read_bytes()) for path in custody.iterdir()})
        self.assertNotEqual(doc["custodyDirectory"], doc["observerCustodyDirectory"])

    def test_no_executor_api_contact_on_missing_bad_unpinned_expired_drift_or_recovery(self):
        input_path = self.observe()
        self.native.reset_mock()
        stage = self.evidence / "stage1"
        operations = self.evidence / "operational"
        stage_doc = prep.prepare_stage1(input_path, stage, root=self.root)
        op_doc = prep.prepare_op_certs(input_path, operations, self.custody / "new", root=self.root)
        for directory, doc, execute in (
            (stage, stage_doc, lambda: prep.execute_stage1(stage, Path("unused"), root=self.root)),
            (operations, op_doc, lambda: prep.execute_op_certs(operations, root=self.root)),
        ):
            with self.subTest(decision=doc["decisionId"]):
                signers = directory / "allowed-signers"
                correct_signers = signers.read_bytes()
                signers.write_bytes(correct_signers.replace(prep.PUBLIC_KEY.encode(), b"untrusted-key"))
                with self.assertRaisesRegex(prep.Refusal, "pinned Ed25519"):
                    execute()
                signers.write_bytes(correct_signers)
                authorization = directory / "authorization.json"
                signature = directory / "authorization.json.sig"
                with self.assertRaisesRegex(prep.Refusal, "regular file"):
                    execute()
                now = prep.utcnow()
                signed = {**doc, "status": "authorized-signed", "authorizationGranted": True,
                          "windowStartUtc": doc["targetBinding"]["observedAt"], "windowEndUtc": prep.utc(now + timedelta(minutes=2))}
                authorization.write_bytes(candidate.encoded(signed))
                with self.assertRaisesRegex(prep.Refusal, "regular file"):
                    execute()
                signature.write_bytes(b"not a detached OpenSSH signature")
                with self.assertRaisesRegex(prep.Refusal, "signature verification failed"):
                    execute()
                with mock.patch.object(prep, "command", return_value=b"test trusted signature"):
                    stale = {**signed, "windowStartUtc": prep.utc(now - timedelta(minutes=2)), "windowEndUtc": prep.utc(now - timedelta(minutes=1))}
                    authorization.write_bytes(candidate.encoded(stale))
                    with self.assertRaisesRegex(prep.Refusal, "window is inactive"):
                        execute()
                    drift = copy.deepcopy(signed)
                    drift["artifacts"]["inputs"]["sha256"] = "0" * 64
                    authorization.write_bytes(candidate.encoded(drift))
                    with self.assertRaisesRegex(prep.Refusal, "artifact digest mismatch"):
                        execute()
                    authorization.write_bytes(candidate.encoded({**signed, "sourceRevision": "b" * 40}))
                    with self.assertRaisesRegex(prep.Refusal, "Git base revision differs"):
                        execute()
                    if directory == stage:
                        authorization.write_bytes(candidate.encoded(signed))
                        with self.assertRaisesRegex(prep.Refusal, "currentRecoveryPoint"):
                            execute()
                    else:
                        authorization.write_bytes(candidate.encoded({**signed, "operations": {"create": ["apply"]}}))
                        with self.assertRaisesRegex(prep.Refusal, "issuance scope mismatch"):
                            execute()
        self.native.assert_not_called()

    def test_plan_rejects_an_application_binding_even_with_four_objects(self):
        path = self.observe()
        _, inputs = prep.approved_inputs(path, self.root)
        content = candidate.render(inputs, self.root)[candidate.FILES[0]]
        tampered = content.replace(prep.PRINCIPALS["shared"].encode(), prep.PRINCIPALS["app"].encode())
        with self.assertRaisesRegex(prep.Refusal, "binding subject"):
            prep.stage1_documents(tampered)

    def test_signed_public_recovery_contract_refuses_stale_incomplete_and_source_restores(self):
        now = prep.utcnow().replace(microsecond=0)
        expiry = prep.utc(now + timedelta(hours=4))
        end = now + timedelta(minutes=5)
        rh = {"sourceClusterUid": prep.CLUSTER_UID, "verificationResult": "pass", "expiresAt": expiry,
              "revision": 17, "keyCount": 3, "keyHash": "a" * 64, "canarySha256": "b" * 64}
        attestation = {
            "kind": "s414-stage1-current-recovery-point-v1", "scope": "access-bootstrap", "clusterUid": prep.CLUSTER_UID,
            "recoveryPointId": "synthetic-point", "verifiedAtUtc": prep.utc(now), "expiresAtUtc": expiry,
            "externalEtcdRecoveryPoint": {**rh, "kind": "external-etcd-recovery-point", "evidenceSha256": "c" * 64,
                "capturedAt": prep.utc(now - timedelta(hours=3)), "independentReadbackAt": prep.utc(now - timedelta(hours=2)),
                "snapshotIntegrityVerified": True, "independentReadbackVerified": True, "encrypted": True,
                "snapshotSha256": "d" * 64, "configurationSha256": "e" * 64, "ciphertextSha256": "f" * 64,
                "independentReadbackSha256": "f" * 64, "immutableOffNodeVersion": "version-1", "independentReadbackVersion": "version-1",
                "objectLockMode": "COMPLIANCE", "retainUntil": prep.utc(now + timedelta(days=31)),
                "sourceEtcdClusterId": "100", "sourceMemberId": "101"},
            "fencedRestore": {**rh, "kind": "external-etcd-isolated-restore", "evidenceSha256": "0" * 64,
                "recoveryPointSha256": "c" * 64, "startedAt": prep.utc(now - timedelta(hours=1)),
                "finishedAt": prep.utc(now - timedelta(minutes=50)), "capturedAt": prep.utc(now - timedelta(minutes=40)),
                "isolated": True, "sourceFenced": True, "memberHealthy": True, "cleanupVerified": True,
                "sourceAndTargetVisibleStateEqual": True, "nativeHashkvEqual": True, "targetIdentityKind": "external-etcd-cluster-id",
                "targetClusterUid": "102", "targetMemberId": "103"},
        }
        path = self.evidence / "proof.json"
        sig = self.evidence / "proof.json.sig"
        prep.write(sig, b"synthetic signature")

        def verify(proof):
            path.write_bytes(candidate.encoded(proof))
            prep.verify_recovery({"attestation": prep.repo_ref(path, self.root), "signature": prep.repo_ref(sig, self.root)},
                                 end, self.root, now=now)

        with mock.patch.object(prep, "verify_signature") as signature:
            verify(attestation)
            signature.assert_called_once_with(path.read_bytes(), sig.read_bytes(), prep.RECOVERY_NAMESPACE)
            for block, field, value, message in (
                ("externalEtcdRecoveryPoint", "capturedAt", prep.utc(now - timedelta(days=2)), "timing"),
                ("externalEtcdRecoveryPoint", "capturedAt", prep.utc(now), "timing"),
                ("externalEtcdRecoveryPoint", "revision", True, "revision"),
                ("externalEtcdRecoveryPoint", "snapshotSha256", "garbage", "digests"),
                ("externalEtcdRecoveryPoint", "independentReadbackVersion", "different", "immutable"),
                ("fencedRestore", "nativeHashkvEqual", False, "outcome"),
                ("fencedRestore", "recoveryPointSha256", "1" * 64, "provenance"),
                ("fencedRestore", "targetClusterUid", "100", "distinct"),
                ("fencedRestore", "targetMemberId", "101", "distinct"),
            ):
                with self.subTest(field=field):
                    bad = copy.deepcopy(attestation)
                    bad[block][field] = value
                    with self.assertRaisesRegex(prep.Refusal, message):
                        verify(bad)

    def test_stage1_create_and_dry_run_submit_same_bytes_stop_on_collision_and_bound_deadline(self):
        path = self.observe()
        _, inputs = prep.approved_inputs(path, self.root)
        manifest = candidate.render(inputs, self.root)[candidate.FILES[0]]
        end = prep.utcnow() + timedelta(seconds=2)
        client = mock.Mock()
        ops = prep.manifest_operations()
        prep.stage1_phase(client, ops["serverDryRun"], manifest, end, "synthetic dry-run")
        dry_run = client.run.call_args_list
        self.assertEqual(4, len(dry_run))
        self.assertEqual(manifest, b"".join(call.args[1] for call in dry_run))
        self.assertTrue(all(call.kwargs["end"] == end for call in dry_run))
        client.reset_mock()
        client.run.side_effect = [None, prep.Refusal("collision"), None]
        with self.assertRaisesRegex(prep.Refusal, "collision"):
            prep.stage1_phase(client, ops["createExactBytes"], manifest, end, "synthetic create")
        created = client.run.call_args_list
        self.assertEqual([call.args[1] for call in dry_run[:2]], [call.args[1] for call in created])
        self.assertTrue(all(call.args[0][0] == "create" and call.kwargs["end"] == end for call in created))
        native = object.__new__(self.real_client_class)
        native.config = b"synthetic local configuration"
        native.kubectl = Path("/bin/false")
        now = prep.utcnow()
        with mock.patch.object(prep, "utcnow", return_value=now), mock.patch.object(prep, "process") as process:
            native.invoke(["create"], end=now + timedelta(seconds=1.25))
            self.assertEqual(1.25, process.call_args.kwargs["timeout"])
            self.assertIn("--request-timeout=1250ms", process.call_args.args[0])
        with mock.patch.object(prep, "process") as process:
            with self.assertRaisesRegex(prep.Refusal, "window expired"):
                native.invoke(["create"], end=now - timedelta(seconds=1))
            process.assert_not_called()

    real_client_class = prep.NativeClient

    def test_stage1_mutation_uses_public_observer_data_and_readback_binds_tls_leaf(self):
        path = self.observe()
        directory = self.evidence / "stage1"
        doc = prep.prepare_stage1(path, directory, root=self.root)
        inputs = prep.object_json(path.read_bytes())
        receipt = prep.object_json(path.with_name("target-observation.json").read_bytes())
        manifest = (directory / "rendered-manifests" / candidate.FILES[0]).read_bytes()
        end = prep.utcnow() + timedelta(minutes=2)
        auth = {"authorization": {"sha256": "a" * 64}}
        certs = {"observer": {"username": prep.PRINCIPALS["observer"]}}
        with mock.patch.object(prep, "verify_authorization", return_value=(doc, inputs, {}, end, auth)), \
             mock.patch.object(prep, "validate_stage1", return_value=(manifest, certs)), \
             mock.patch.object(prep, "execution_target", return_value=receipt) as target, \
             mock.patch.object(prep, "observer_client") as observer, \
             mock.patch.object(prep, "stage1_phase", side_effect=prep.Refusal("synthetic dry-run stop")):
            with self.assertRaisesRegex(prep.Refusal, "synthetic dry-run stop"):
                prep.execute_stage1(directory, root=self.root)
            target.assert_called_once_with(doc, inputs, self.client, self.root, certs=certs)
            observer.assert_not_called()
            prep.write_json(directory / "stage1-apply.json", {"decisionSha256": "a" * 64, "planSha256": doc["planSha256"]})
            self.tls.return_value = {**receipt["before"]["tls"], "serverCertificateDerSha256": "0" * 64}
            with mock.patch.object(prep, "identity") as identity:
                with self.assertRaisesRegex(prep.Refusal, "serving certificate or IP SAN"):
                    prep.execute_stage1(directory, Path("observer.kubeconfig"), readback=True, root=self.root)
                identity.assert_not_called()
            observer.assert_called_once()

    def test_observer_checks_full_secret_and_workload_verb_matrices(self):
        client = mock.Mock()
        client.run.side_effect = [b'{"status":{"allowed":true}}'] * 3 + [b'{"status":{"allowed":false}}'] * 300
        results = prep.permission_readback(client, prep.utcnow() + timedelta(minutes=1))
        denials = {(check["principal"], attrs["namespace"], attrs["resource"], attrs["verb"])
                   for check in results if not check["allowed"] for attrs in [check["attributes"]]}
        for username in prep.PRINCIPALS.values():
            for namespace in (candidate.APP, candidate.DATA):
                self.assertTrue({(username, namespace, "secrets", verb) for verb in ("get", "list", "watch")} <= denials)
                for resource in ("pods", "deployments", "statefulsets", "daemonsets", "replicasets", "jobs", "cronjobs"):
                    self.assertTrue({(username, namespace, resource, verb) for verb in ("create", "update", "patch", "delete")} <= denials)

    @staticmethod
    def load_signer():
        path = prep.ROOT / ".agents/skills/hexalith-sign-decision/scripts/sign_decision.py"
        spec = importlib.util.spec_from_file_location("sign_decision", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module


class RetainedStageOneTests(unittest.TestCase):
    """Replay the December 13 public evidence at its recorded time, without a native client."""

    evidence = prep.ROOT / "_bmad-output/implementation-artifacts/evidence/epic-4/4-14"
    packet = evidence / "s414-stage1-access-bootstrap-20261213-r4"
    recovery = evidence / "s414-stage1-recovery-20261213"

    def setUp(self):
        self.enterContext(mock.patch.object(prep, "NativeClient", side_effect=AssertionError("offline only")))
        self.draft = prep.object_json((self.packet / "authorization.draft.json").read_bytes())
        self.target = self.draft["targetBinding"]
        self.observed = prep.parse_utc(self.target["observedAt"])
        self.expires = prep.parse_utc(self.target["expiresAt"])
        self.observation = prep.object_json(prep.verified_ref(self.target["identityEvidence"])[1])
        self.enterContext(mock.patch.object(prep, "utcnow", return_value=self.observed))

    def test_retained_plan_reproduces_only_within_the_observation_window(self):
        inputs_path, raw = prep.verified_ref(self.draft["artifacts"]["inputs"])
        _, inputs = prep.approved_inputs(inputs_path, now=self.observed)
        self.assertEqual(inputs["target"], self.target)
        self.assertEqual(self.draft["sourceRevision"], self.observation["sourceRevision"])
        plan = candidate.build_plan(inputs, raw, self.packet / "rendered-manifests", now=self.observed)
        self.assertEqual(candidate.encoded(plan), (self.packet / "plan.json").read_bytes())
        self.assertEqual(self.draft["planSha256"], plan["planSha256"])
        self.assertTrue(plan["assessment"]["offlineComplete"])
        self.assertFalse(plan["executable"])
        for item in (self.draft, plan, plan["assessment"]):
            self.assertIs(item["approvalGranted"], False)
            self.assertIs(item["liveAcceptance"], False)
        self.assertEqual(self.draft["status"], "unsigned-draft")
        self.assertIs(self.draft["authorizationGranted"], False)
        self.assertIsNone(self.draft["currentRecoveryPoint"])
        self.assertEqual(self.draft["operationalObserver"], self.observation["operationalIssuance"])
        with self.assertRaises(candidate.ERROR):
            prep.approved_inputs(inputs_path, now=self.expires)

    def test_signed_recovery_covers_the_target_but_expires_independently(self):
        reference = prep.object_json((self.packet / "current-recovery-point.ref.json").read_bytes())
        refused = prep.object_json((self.recovery / "target-refresh-refusal.json").read_bytes())
        self.assertEqual(reference, refused["currentRecoveryPoint"])
        # Exercise the exact offline checks on an in-memory copy. Leave the draft unsigned.
        artifacts = {key: prep.verified_ref(value) for key, value in self.draft["artifacts"].items()}
        inputs = prep.object_json(artifacts["inputs"][1])
        with mock.patch.object(candidate, "datetime", wraps=candidate.datetime) as clock:
            clock.now.return_value = self.observed
            with self.assertRaisesRegex(prep.Refusal, "currentRecoveryPoint requires"):
                prep.validate_stage1(self.draft, inputs, artifacts, self.expires, prep.ROOT)
            preview = {**self.draft, "currentRecoveryPoint": reference}
            manifest, certs = prep.validate_stage1(preview, inputs, artifacts, self.expires, prep.ROOT)
            self.assertEqual(prep.stage1_documents(manifest), self.draft["stage1Objects"])
            self.assertEqual(set(certs), {"shared", "env", "observer"})
            with self.assertRaisesRegex(prep.Refusal, "operational issuance binding"):
                prep.validate_stage1({**preview, "operationalObserver": refused["operationalIssuance"]},
                                     inputs, artifacts, self.expires, prep.ROOT)
        proof = prep.object_json(prep.verified_ref(reference["attestation"])[1])
        past_expiry = prep.parse_utc(proof["expiresAtUtc"]) + timedelta(seconds=1)
        with self.assertRaisesRegex(prep.Refusal, "timing"):
            prep.verify_recovery(reference, past_expiry, prep.ROOT, now=self.observed)

    def test_reissued_names_require_new_csr_identities_and_their_own_signed_decision(self):
        refused = prep.object_json((self.recovery / "target-refresh-refusal.json").read_bytes())
        self.assertIs(refused["targetObservationAccepted"], False)
        self.assertIs(refused["stage1Released"], False)
        def verified_issuance(reference):
            path, raw = prep.verified_ref(reference)
            receipt = prep.object_json(raw)
            when = prep.parse_utc(receipt["observedAtUtc"])
            *_, bindings = prep.verify_authorization(path.parent, prep.OP_CERTS, now=when)
            self.assertEqual(bindings, receipt["signedDecision"])
            return prep.issuance_receipt(reference, self.expires, prep.ROOT)

        previous = verified_issuance(refused["operationalIssuance"])
        current = verified_issuance(self.draft["operationalObserver"])
        for role in prep.ROLES:
            self.assertLessEqual(prep.parse_utc(previous[role]["notBeforeUtc"]), self.observed)
            self.assertGreater(prep.parse_utc(previous[role]["notAfterUtc"]), self.expires)
            self.assertEqual(previous[role]["username"], current[role]["username"])
            self.assertEqual(previous[role]["csrName"], current[role]["csrName"])
            self.assertNotEqual(previous[role]["csrUid"], current[role]["csrUid"])
            self.assertNotEqual(previous[role]["publicKeySpkiDerSha256"], current[role]["publicKeySpkiDerSha256"])
        inventory = self.observation["csrInventory"]
        prep.verify_issued_csrs(inventory, current, self.observed)
        for stale_inventory in ([], inventory):
            with self.assertRaisesRegex(prep.Refusal, "differs from issuance"):
                prep.verify_issued_csrs(stale_inventory, previous, self.observed)


if __name__ == "__main__":
    unittest.main()
