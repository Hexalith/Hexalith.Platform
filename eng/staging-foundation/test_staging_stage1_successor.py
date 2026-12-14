"""Successor packet behavior using public fixtures and fake native reads."""

import copy
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
import io
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock
from uuid import uuid4

import candidate
import staging_stage1_collision_inventory as inventory
import staging_stage1_prep as prep
import staging_stage1_successor as successor
from test_staging_stage1_prep import FakeNativeClient, repo_refs


class SuccessorNativeClient(FakeNativeClient):
    raw_get = prep.NativeClient.get

    def __init__(self):
        super().__init__()
        self.collision_revision = "100"
        self.responses = {}
        self.actor_count = 0

    def whoami(self):
        self.actor_count += 1
        return super().whoami()

    def get(self, endpoint, *, optional=False):
        if endpoint in self.responses:
            self.calls.append(endpoint)
            result = self.responses[endpoint]
            if isinstance(result, Exception):
                raise result
            if isinstance(result, subprocess.CompletedProcess):
                with mock.patch.object(self, "invoke", create=True, return_value=result):
                    return self.raw_get(endpoint, optional=optional)
            return result
        request = next((item for item in inventory.collision_requests().values() if item["path"] == endpoint), None)
        if request:
            self.calls.append(endpoint)
            return {"apiVersion": request["apiVersion"], "kind": request["kind"], "items": [],
                    "metadata": {"resourceVersion": self.collision_revision}, "secret": "RESPONSE_SENTINEL"}
        value = super().get(endpoint, optional=optional)
        list_type = successor.CompleteLists.LIST_TYPES.get(endpoint)
        if list_type:
            value.update({"apiVersion": list_type[0], "kind": list_type[1], "metadata": {"resourceVersion": "301"}})
        return value


class Stage1SuccessorTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.folder = self.root / "fixture"
        self.folder.mkdir()
        self.now = datetime(2026, 12, 14, 12, tzinfo=timezone.utc)
        self.clock = self.enterContext(mock.patch.object(prep, "utcnow", return_value=self.now))
        self.enterContext(mock.patch.object(prep, "revision", return_value="a" * 40))
        self.tls = self.enterContext(mock.patch.object(prep, "target_tls", return_value={
            "ipSans": [prep.SERVER_IP], "tlsVersion": "TLSv1.3", "serverCertificateDerSha256": "b" * 64,
        }))
        self.enterContext(mock.patch.object(prep, "verify_signature", side_effect=self.verify_fixture_signature))

        checkpoint = prep.object_json((prep.ROOT / prep.CHECKPOINT).read_bytes())
        sources = {prep.CHECKPOINT, prep.TOOL, *candidate.OFF_HOST_DESIGN, "eng/staging-secrets/source-evidence.json",
                   *repo_refs(checkpoint), *(ref["path"] for ref in (*successor.EARLIER_ISSUANCES,
                       *successor.EARLIER_AUTHORIZATIONS, successor.RETIRED_ISSUANCE)),
                   *("eng/staging-foundation/" + name for name in (*candidate.SOURCE_PINS, "gates.assessed.json",
                        "unblocking.assessed.json", "candidate.py", "candidate_probe.py", "preflight.py", "cni_probe.py",
                        "staging_stage1_successor.py", "staging_stage1_collision_inventory.py"))}
        for source in sources:
            path = self.root / source
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(prep.ROOT / source, path)
        _, self.qualification = successor.load_checkpoint(self.root)
        baseline = self.qualification["expectedInheritedRbacBaselineVerified"]
        self.client = SuccessorNativeClient()
        self.client.group_bindings = baseline["systemAuthenticatedClusterRoleBindings"]
        for label, endpoint in (("passthroughBinding", f"{prep.RBAC_API}/clusterrolebindings/calico-tiered-policy-passthrough"),
                                ("passthroughRole", f"{prep.RBAC_API}/clusterroles/calico-tiered-policy-passthrough"),
                                ("aggregateAPIService", "/apis/apiregistration.k8s.io/v1/apiservices/v3.projectcalico.org")):
            self.client.pins[endpoint] = baseline["calicoPins"][label]
        self.native = self.enterContext(mock.patch.object(prep, "NativeClient", return_value=self.client))
        self.issuance, self.certs = self.make_issuance(checkpoint)
        self.disposition = self.make_disposition()
        self.csrs = [{"name": cert["csrName"], "uid": cert["csrUid"], "resourceVersion": "201", "principal": cert["username"],
                      "conditions": ["Approved"], "certificateNotAfterUtc": cert["notAfterUtc"],
                      "certificateNotBeforeUtc": cert["notBeforeUtc"], "certificateDerSha256": cert["credentialPublicIdentitySha256"],
                      **{key: cert[key] for key in successor.CERTIFICATE_DIGESTS[1:]}} for cert in self.certs.values()]
        live_csrs = [{"metadata": {"name": cert["csrName"], "uid": cert["csrUid"], "resourceVersion": "201"},
                      "spec": {"username": prep.ADMIN, "groups": prep.GROUPS, "request": prep.b64(self.pem[role]),
                               "signerName": prep.SIGNER_NAME, "usages": ["client auth"], "expirationSeconds": prep.EXPIRATION_SECONDS},
                      "status": {"conditions": [{"type": "Approved", "status": "True"}],
                                 "certificate": prep.b64(self.pem[role])}}
                     for role, cert in self.certs.items()]
        self.client.responses[prep.CSR_RESOURCE] = {
            "apiVersion": "certificates.k8s.io/v1", "kind": "CertificateSigningRequestList",
            "metadata": {"resourceVersion": "301"}, "items": live_csrs,
        }
        pem_roles = {pem: role for role, pem in self.pem.items()}
        self.enterContext(mock.patch.object(prep, "cert_subject",
                                            side_effect=lambda raw, *_: "subject=CN=" + prep.PRINCIPALS[pem_roles[raw]]))
        self.enterContext(mock.patch.object(prep, "cert_dates", side_effect=lambda raw: tuple(
            prep.parse_utc(self.certs[pem_roles[raw]][key]) for key in ("notBeforeUtc", "notAfterUtc")
        )))
        self.enterContext(mock.patch.object(prep, "cert_sha",
                                            side_effect=lambda raw: self.certs[pem_roles[raw]]["credentialPublicIdentitySha256"]))
        self.enterContext(mock.patch.object(prep, "openssl", side_effect=lambda _, raw: raw))
        self.enterContext(mock.patch.object(prep, "public_spki", side_effect=lambda raw: b"SPKI:" + raw))
        self.recovery = self.make_recovery()

    def write(self, name, value):
        path = self.folder / name
        path.write_bytes(candidate.encoded(value) if isinstance(value, dict) else value)
        return prep.repo_ref(path, self.root)

    @staticmethod
    def verify_fixture_signature(raw, signature, namespace):
        prep.require(signature == (namespace + ":" + prep.sha(raw)).encode(), "fixture signature mismatch")

    def sign_fixture(self, directory, name, value, namespace):
        auth = self.write(f"{directory}{name}.json", value)
        sig = self.write(f"{directory}{name}.json.sig", (namespace + ":" + auth["sha256"]).encode())
        return auth, sig

    def make_issuance(self, checkpoint):
        (self.folder / "issuance").mkdir()
        source = prep.ROOT / successor.EVIDENCE_DIRECTORY / "s414-stage1-prep-20261213-op-reissue-r4/target-observation.json"
        previous = prep.object_json(source.read_bytes())
        issued_at = self.now - timedelta(minutes=2)
        previous.update({"startedAtUtc": prep.utc(issued_at - timedelta(seconds=12)),
                         "observedAtUtc": prep.utc(issued_at - timedelta(seconds=10)), "sourceRevision": "a" * 40})
        previous["csrInventory"] = []
        previous.pop("operationalIssuance", None)
        ref = self.write("issuance/target.json", previous)
        target = {**prep.target_fields(previous, self.root), "identityEvidence": ref}
        inputs = self.write("issuance/inputs.json", {**checkpoint, "target": target})
        directory = self.folder / "issuance"
        self.write("issuance/allowed-signers", prep.signers_bytes(prep.OP_CERTS))
        original = prep.ROOT / successor.EARLIER_ISSUANCES[1]["path"]
        historical = prep.object_json(original.read_bytes())
        decision_path = prep.ROOT / historical["signedDecision"]["authorization"]["path"]
        decision = prep.object_json(decision_path.read_bytes())
        certs = copy.deepcopy(historical["certificates"])
        self.pem = {}
        for role, cert in certs.items():
            pem = self.pem[role] = f"synthetic {role} CSR".encode()
            cert.update({"csrUid": str(uuid4()), "credentialPublicIdentitySha256": prep.sha(role.encode()),
                         "csrPemSha256": prep.sha(pem),
                         "requestJsonSha256": prep.sha(candidate.encoded(prep.request_document(role, pem))),
                         "publicKeySpkiDerSha256": prep.sha(b"SPKI:" + pem),
                         "notBeforeUtc": prep.utc(issued_at - timedelta(seconds=301)),
                         "notAfterUtc": prep.utc(issued_at + timedelta(seconds=prep.EXPIRATION_SECONDS - 1))})
            decision["requests"][role].update({key: cert[key] for key in successor.CERTIFICATE_DIGESTS[1:]})
        decision.update({"targetBinding": target, "prerequisiteEvidence": {"targetObservation": ref},
                         "artifacts": {"executor": prep.repo_ref(self.root / prep.TOOL, self.root), "inputs": inputs},
                         "sourceRevision": previous["sourceRevision"],
                         "windowStartUtc": target["observedAt"], "windowEndUtc": prep.utc(self.now),
                         "administratorSignatory": prep.signatory(prep.OP_CERTS, directory, self.root)})
        auth, sig = self.sign_fixture("issuance/", "authorization", decision, prep.NAMESPACES[prep.OP_CERTS])
        historical.update({"observedAtUtc": prep.utc(issued_at), "certificates": certs,
                           "signedDecision": {"authorization": auth, "signature": sig}})
        return self.write("issuance/issuance-readback.json", historical), certs

    def make_disposition(self):
        items = []
        for fingerprint, (username, expiry) in successor.prior_credentials(self.qualification, self.certs, self.root).items():
            fence = None
            if prep.parse_utc(expiry) > self.now:
                fence = self.write(f"fence-{fingerprint[:8]}.json", {
                    "clusterUid": prep.CLUSTER_UID, "username": username, "credentialPublicIdentitySha256": fingerprint,
                    "effectiveFenceVerified": True, "verifiedAtUtc": prep.utc(self.now - timedelta(hours=1)),
                    "expiresAtUtc": prep.utc(self.now + timedelta(hours=1)),
                })
            items.append({"credentialPublicIdentitySha256": fingerprint, "username": username, "notAfterUtc": expiry,
                          "disposition": "fenced" if fence else "expired", "fenceEvidence": fence})
        self.assertEqual(len(items), 14)
        return self.write("prior-custody.json", {"kind": "s414-stage1-prior-credential-disposition-v1", "clusterUid": prep.CLUSTER_UID,
                          "operationalIssuance": self.issuance, "inventoryComplete": True, "custodyVerified": True,
                          "independentObserverCustody": True, "verifiedAtUtc": prep.utc(self.now - timedelta(minutes=1)),
                          "expiresAtUtc": prep.utc(self.now + timedelta(hours=1)), "credentials": items})

    def make_recovery(self):
        base = prep.ROOT / successor.EVIDENCE_DIRECTORY / "s414-stage1-recovery-20261213/current-recovery-point.json"
        proof = prep.object_json(base.read_bytes())
        attestation, signature = self.sign_fixture("", "recovery", proof, prep.RECOVERY_NAMESPACE)
        return {"attestation": attestation, "signature": signature}

    def observe(self):
        return successor.observe_target(self.issuance, self.disposition, root=self.root)

    def packet(self):
        observation = self.observe()
        target = self.write("target.json", observation)
        inputs = successor.render_inputs(target, self.now, self.root)
        raw = candidate.encoded(inputs)
        inputs_ref = self.write("inputs.json", raw)
        directory = self.folder / "manifests"
        directory.mkdir()
        for filename, content in candidate.render(inputs, self.root, self.now).items():
            self.write("manifests/" + filename, content)
        plan = candidate.build_plan(inputs, raw, directory, self.root, self.now)
        packet = prep.object_json((prep.ROOT / "eng/staging-foundation/stage1-successor.template.json").read_bytes())
        packet.update({"windowStartUtc": prep.utc(self.now), "windowEndUtc": prep.utc(self.now + timedelta(minutes=5)),
                       "planSha256": plan["planSha256"], "evidence": {"targetObservation": target,
                           "operationalIssuance": self.issuance, "earlierCredentialDisposition": self.disposition,
                           "currentRecoveryPoint": self.recovery, "renderInputs": inputs_ref, "plan": self.write("plan.json", plan),
                           "accessBootstrapManifest": prep.repo_ref(directory / candidate.FILES[0], self.root)}})
        self.write("packet.json", packet)
        self.native.reset_mock()
        self.client.calls.clear()
        return packet, observation

    def decision(self, packet, **overrides):
        template = prep.ROOT / "eng/staging-foundation/stage1-successor-decision.template.json"
        decision = {**prep.object_json(template.read_bytes()), "authorizationGranted": True,
                    "packetSha256": prep.sha(candidate.encoded(packet)), "windowStartUtc": packet["windowStartUtc"],
                    "windowEndUtc": packet["windowEndUtc"], **overrides}
        attestation, signature = self.sign_fixture("", "stage1-decision", decision, successor.DECISION_NAMESPACE)
        return {"attestation": attestation, "signature": signature}

    def pre_submit(self, decision):
        return successor.pre_submit(self.folder / "packet.json", decision, root=self.root, client_factory=self.native)

    def cli(self, op, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with mock.patch.object(successor, "ROOT", self.root), redirect_stdout(stdout), redirect_stderr(stderr):
            code = successor.main([op, *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def assert_held(self, receipt):
        for key, value in successor.FLAGS.items():
            self.assertEqual(receipt[key], value, key)

    def test_full_observation_offline_packet_and_pre_submission_at_new_resource_versions(self):
        gateway = "/apis/apiextensions.k8s.io/v1/customresourcedefinitions/" + prep.GATEWAY_CRDS[0]
        gateway_meta = {"name": prep.GATEWAY_CRDS[0], "uid": str(uuid4()), "resourceVersion": "301"}
        self.client.responses[gateway] = {"metadata": gateway_meta}
        packet, observation = self.packet()
        self.assert_held(observation)
        self.assertEqual(self.client.actor_count, 2)
        self.assertNotIn("RESPONSE_SENTINEL", repr(observation))
        self.assertEqual(prep.utc(self.now + prep.FRESHNESS), observation["expiresAtUtc"])
        self.assertEqual(len(observation["collisions"]), 16)
        self.assertEqual(observation["csrInventory"], sorted(self.csrs, key=lambda item: item["name"]))
        status, stdout, stderr = self.cli("validate", "--packet", str(self.folder / "packet.json"))
        self.assertEqual((status, stderr), (0, ""))
        self.assert_held(candidate.decode_json(stdout))
        self.native.assert_not_called()
        self.client.collision_revision = "200"
        gateway_meta["resourceVersion"] = "302"
        controller, uid = next(iter(prep.CONTROLLERS.items()))
        self.client.responses[f"/api/v1/namespaces/kube-system/serviceaccounts/{controller}"] = {
            "metadata": {"name": controller, "uid": uid, "resourceVersion": "401"},
        }
        report = self.pre_submit(self.decision(packet))
        self.assert_held(report)
        self.assertIs(report["preSubmissionChecksPassed"], True)
        self.assertEqual({item["resourceVersion"] for item in report["collisions"].values()}, {"200"})
        expected = [entry["path"] for entry in inventory.collision_requests().values()]
        self.assertEqual(self.client.calls[-17:], [*expected, "/api/v1/namespaces/kube-system"])
        self.assertEqual(self.client.calls[0], "/api/v1/namespaces/kube-system")
        self.assertEqual(self.client.actor_count, 4)

    def test_observer_and_pre_submission_refuse_bad_native_lists(self):
        packet, _ = self.packet()
        decision = self.decision(packet)
        key = "ValidatingAdmissionPolicy/staging-pvc"
        request = inventory.collision_requests()[key]
        valid = {"apiVersion": request["apiVersion"], "kind": request["kind"], "items": [], "metadata": {"resourceVersion": "321"}}
        cases = {
            "unavailable route": subprocess.CompletedProcess([], 1, b"", b"Error from server (NotFound): no such resource"),
            "forbidden route": subprocess.CompletedProcess([], 1, b"", b"Error from server (Forbidden): forbidden request"),
            "wrong kind": {**valid, "kind": "Status"},
            "pagination": {**valid, "metadata": {"resourceVersion": "321", "continue": "page2"}},
            "malformed": {**valid, "items": None},
            "collision": {**valid, "items": [{"metadata": {"name": "staging-pvc"}}]},
        }
        for label, response in cases.items():
            with self.subTest(label=label):
                self.client.responses[request["path"]] = response
                refusal = "Kubernetes read failed" if isinstance(response, subprocess.CompletedProcess) else key
                with self.assertRaisesRegex(prep.Refusal, refusal):
                    self.observe()
                with self.assertRaisesRegex(prep.Refusal, refusal):
                    self.pre_submit(decision)

    def test_local_failures_stop_before_native_client(self):
        packet, observation = self.packet()
        decision = self.decision(packet)
        cases = {}
        for label, edits in (
                ("legacy", {"kind": "s414-stage1-target-observation-v1"}),
                ("supplemental", {"kind": "s414-stage1-collision-observation-v1"}),
                ("stale", {"expiresAtUtc": prep.utc(self.now - timedelta(seconds=1))}),
                ("missing names", {"collisions": {}}),
                ("malformed absence", {"collisions": {key: {**value, "present": 0} for key, value in observation["collisions"].items()}}),
                ("source drift", {"sources": {}}),
        ):
            cases[label] = {"targetObservation": self.write(label + ".json", {**observation, **edits})}
        cases["missing recovery"] = {"currentRecoveryPoint": None}
        cases["missing issuance"] = {"operationalIssuance": None}
        cases["missing prior custody"] = {"earlierCredentialDisposition": None}
        cases["wrong plan bytes"] = {"plan": self.write("altered-plan.json", b"{}")}
        key = "ValidatingAdmissionPolicy/staging-pvc"
        for label, wrong_path in (
            ("wrong route", observation["collisions"][key]["path"].replace("validatingadmissionpolicies", "validatingadmissionpolicys")),
            ("wrong selector", observation["collisions"][key]["path"].replace("staging-pvc", "staging-pod")),
        ):
            collisions = copy.deepcopy(observation["collisions"])
            collisions[key]["path"] = wrong_path
            cases[label] = {"targetObservation": self.write(label + ".json", {**observation, "collisions": collisions})}
        for label, edits in cases.items():
            with self.subTest(label=label):
                self.write("packet.json", {**packet, "evidence": {**packet["evidence"], **edits}})
                status, stdout, stderr = self.cli("validate", "--packet", str(self.folder / "packet.json"))
                self.assertEqual((status, stdout), (2, ""))
                if label in {"wrong route", "wrong selector"}:
                    self.assertIn("wrong typed collision request or absence evidence: " + key, stderr)
                with self.assertRaises(prep.Refusal):
                    self.pre_submit(decision)
                self.native.assert_not_called()

    def test_stale_recovery_and_mismatched_csr_block(self):
        packet, observation = self.packet()
        proof = successor.load_ref(self.recovery["attestation"], self.root)
        proof["expiresAtUtc"] = prep.utc(self.now + timedelta(minutes=1))
        attestation, signature = self.sign_fixture("", "stale-recovery", proof, prep.RECOVERY_NAMESPACE)
        stale = {**packet, "evidence": {**packet["evidence"], "currentRecoveryPoint": {"attestation": attestation, "signature": signature}}}
        self.write("packet.json", stale)
        with self.assertRaisesRegex(prep.Refusal, "stale"):
            self.pre_submit(self.decision(stale))
        self.native.assert_not_called()

        observation["csrInventory"][0]["uid"] = str(uuid4())
        target = self.write("wrong-csr.json", observation)
        mismatch = {**packet, "evidence": {**packet["evidence"], "targetObservation": target}}
        self.write("packet.json", mismatch)
        with self.assertRaisesRegex(prep.Refusal, "differs from issuance"):
            self.pre_submit(self.decision(mismatch))
        self.native.assert_not_called()

    def test_pre_submission_refuses_identity_drift_and_deadline_crossing(self):
        packet, _ = self.packet()
        decision = self.decision(packet)
        changed = {**self.tls.return_value, "serverCertificateDerSha256": "c" * 64}
        self.tls.side_effect = [self.tls.return_value, changed]
        with self.assertRaisesRegex(prep.Refusal, "target, actor or window changed"):
            self.pre_submit(decision)
        self.tls.side_effect = None
        self.clock.side_effect = [self.now] * 4 + [prep.parse_utc(packet["windowEndUtc"])]
        with self.assertRaisesRegex(prep.Refusal, "target, actor or window changed"):
            self.pre_submit(decision)

    def test_deadline_transport_refuses_to_launch_after_window_closes(self):
        client = successor.DeadlineNativeClient.__new__(successor.DeadlineNativeClient)
        client.deadline = self.now
        client.config = b"fixture"
        client.kubectl = prep.KUBECTL
        with mock.patch.object(prep, "process") as process:
            with self.assertRaisesRegex(prep.Refusal, "authorization window expired"):
                client.get("/version")
        process.assert_not_called()

    def test_missing_supporting_rbac_page_and_live_inventory_drift_block(self):
        packet, _ = self.packet()
        decision = self.decision(packet)
        bindings = f"{prep.RBAC_API}/rolebindings"
        self.client.responses[bindings] = {
            "apiVersion": successor.RBAC_VERSION, "kind": "RoleBindingList", "items": [],
            "metadata": {"resourceVersion": "301", "remainingItemCount": 1},
        }
        with self.assertRaisesRegex(prep.Refusal, "incomplete supporting Kubernetes list"):
            self.observe()
        with self.assertRaisesRegex(prep.Refusal, "incomplete supporting Kubernetes list"):
            self.pre_submit(decision)
        del self.client.responses[bindings]
        csr = self.client.responses[prep.CSR_RESOURCE]["items"][0]
        with mock.patch.dict(csr["metadata"], uid=str(uuid4())):
            with self.assertRaisesRegex(prep.Refusal, "differs from issuance"):
                self.pre_submit(decision)
        controller = next(iter(prep.CONTROLLERS))
        endpoint = f"/api/v1/namespaces/kube-system/serviceaccounts/{controller}"
        self.client.responses[endpoint] = {"metadata": {"name": controller, "uid": str(uuid4()), "resourceVersion": "400"}}
        with self.assertRaisesRegex(prep.Refusal, "Gateway or storage controller drift"):
            self.pre_submit(decision)
        del self.client.responses[endpoint]
        gateway = prep.GATEWAY_CRDS[0]
        self.client.responses[f"/apis/apiextensions.k8s.io/v1/customresourcedefinitions/{gateway}"] = {
            "metadata": {"name": gateway, "uid": str(uuid4()), "resourceVersion": "600"},
        }
        with self.assertRaisesRegex(prep.Refusal, "Gateway or storage controller drift"):
            self.pre_submit(decision)

    def test_valid_packet_refuses_invalid_signature_and_different_signed_decision_before_native(self):
        packet, _ = self.packet()
        decision = self.decision(packet)
        with self.assertRaisesRegex(prep.Refusal, "signature mismatch"):
            self.pre_submit({**decision, "signature": self.write("invalid.sig", b"fixture invalid signature")})
        with self.assertRaisesRegex(prep.Refusal, "decision differs from the checked packet"):
            self.pre_submit(self.decision(packet, packetSha256="0" * 64))
        self.native.assert_not_called()

    def test_observation_expiry_is_bounded_by_collection_start(self):
        finished = self.now + timedelta(minutes=3)
        valid_tls = self.tls.return_value

        def finish_after_second_identity(_):
            if self.client.actor_count == 2:
                self.clock.return_value = finished
            return valid_tls

        self.tls.side_effect = finish_after_second_identity
        observation = self.observe()
        self.assertEqual(prep.utc(self.now), observation["startedAtUtc"])
        self.assertEqual(prep.utc(finished), observation["observedAtUtc"])
        self.assertEqual(prep.utc(self.now + prep.FRESHNESS), observation["expiresAtUtc"])

    def test_manifest_buffer_cannot_differ_from_reconstructed_plan(self):
        packet, _ = self.packet()
        manifest_path = self.root / packet["evidence"]["accessBootstrapManifest"]["path"]
        manifest = manifest_path.read_bytes()
        manifest_path.write_bytes(manifest + b"\n")
        packet["evidence"]["accessBootstrapManifest"] = prep.repo_ref(manifest_path, self.root)
        self.write("packet.json", packet)
        reconstruct = candidate.build_plan

        def replace_then_reconstruct(*args, **kwargs):
            manifest_path.write_bytes(manifest)
            return reconstruct(*args, **kwargs)

        with mock.patch.object(candidate, "build_plan", side_effect=replace_then_reconstruct):
            with self.assertRaisesRegex(prep.Refusal, "held access-bootstrap manifest differs"):
                self.pre_submit(self.decision(packet))
        self.native.assert_not_called()

    def test_prior_credentials_and_issuance_window_block_before_native(self):
        disposition = successor.load_ref(self.disposition, self.root)
        disposition["credentials"].pop()
        self.disposition = self.write("incomplete-custody.json", disposition)
        with self.assertRaisesRegex(prep.Refusal, "omits or changes known earlier"):
            self.observe()
        self.native.assert_not_called()
        with self.assertRaisesRegex(prep.Refusal, "expiry"):
            successor.verify_issuance(self.issuance, self.now, self.now + timedelta(hours=4), self.root)
        self.native.assert_not_called()

    def test_issuance_rejects_extra_certificate_fields_and_reuse_of_retained_metadata(self):
        issued = successor.load_ref(self.issuance, self.root)
        issued["certificates"]["shared"]["privateField"] = "SENTINEL"
        ref = self.write("issuance/extra-field.json", issued)
        with self.assertRaisesRegex(prep.Refusal, "unexpected public fields"):
            successor.verify_issuance(ref, self.now, self.now + timedelta(minutes=5), self.root)

        retired = successor.load_ref(successor.RETIRED_ISSUANCE, self.root)["existingCsrs"][0]
        requests = [successor.load_ref(ref, self.root)["requests"][0] for ref in successor.EARLIER_AUTHORIZATIONS]
        for field, value in (
            ("csrUid", retired["uid"]),
            ("csrUid", self.qualification["issuedIdentities"][0]["csrUid"]),
            *(("publicKeySpkiDerSha256", request["publicKeySpkiDerSha256"]) for request in requests),
        ):
            with self.subTest(field=field, retained=value), mock.patch.dict(self.certs["shared"], {field: value}):
                with self.assertRaisesRegex(prep.Refusal, "reuses an earlier CSR UID or public key"):
                    successor.prior_credentials(self.qualification, self.certs, self.root)
        self.native.assert_not_called()

    def test_each_cut_requires_disposition_for_every_visible_issued_csr_even_if_expired(self):
        packet, _ = self.packet()
        decision = self.decision(packet)
        fingerprint = "d" * 64
        expiry = prep.utc(self.now - timedelta(seconds=30))
        expired = {"name": "earlier-staging-observer", "uid": str(uuid4()), "resourceVersion": "300",
                   "principal": prep.PRINCIPALS["observer"], "conditions": ["Approved"],
                   "certificateDerSha256": fingerprint, "certificateNotAfterUtc": expiry}
        with mock.patch.object(prep, "csr_inventory", return_value=[*self.csrs, expired]):
            with self.assertRaisesRegex(prep.Refusal, "missing disposition for an earlier staging certificate"):
                self.observe()
            with self.assertRaisesRegex(prep.Refusal, "missing disposition for an earlier staging certificate"):
                self.pre_submit(decision)
        disposition = successor.load_ref(self.disposition, self.root)
        disposition["credentials"].append({"credentialPublicIdentitySha256": fingerprint, "username": expired["principal"],
                                           "notAfterUtc": expiry, "disposition": "expired", "fenceEvidence": None})
        self.disposition = self.write("premature-expiry.json", disposition)
        self.native.reset_mock()
        with self.assertRaisesRegex(prep.Refusal, "earlier certificate expiry is unproven"):
            self.observe()
        self.native.assert_not_called()


if __name__ == "__main__":
    unittest.main()
