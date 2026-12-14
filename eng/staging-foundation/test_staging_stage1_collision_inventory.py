"""Verify the successor collision inventory without a cluster connection."""

from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta, timezone
import io
import json
import subprocess
import unittest
from unittest import mock
from urllib.parse import parse_qs, urlsplit

import candidate
import staging_stage1_collision_inventory as inventory
import staging_stage1_prep as prep


EXPECTED_COLLECTIONS = {
    "ClusterRole": ("/apis/rbac.authorization.k8s.io/v1/clusterroles", "staging-shared-deploy", "staging-verification-observer"),
    "ClusterRoleBinding": ("/apis/rbac.authorization.k8s.io/v1/clusterrolebindings", "staging-shared-deploy", "staging-verification-observer"),
    "Namespace": ("/api/v1/namespaces", "hexalith-staging", "hexalith-staging-data"),
    "StorageClass": ("/apis/storage.k8s.io/v1/storageclasses", "hexalith-staging"),
    "PriorityClass": ("/apis/scheduling.k8s.io/v1/priorityclasses", "hexalith-staging"),
    "ValidatingAdmissionPolicy": ("/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicies",
                                  "staging-owned-objects", "staging-pod", "staging-pv", "staging-pvc"),
    "ValidatingAdmissionPolicyBinding": ("/apis/admissionregistration.k8s.io/v1/validatingadmissionpolicybindings",
                                         "staging-owned-objects", "staging-pod", "staging-pv", "staging-pvc"),
}
COLLISION_KEY = "ValidatingAdmissionPolicy/staging-pvc"


class CollisionNativeClient(prep.NativeClient):
    """Keep actual native GET response handling and substitute the wire replies."""

    def __init__(self):
        self.requests = []
        self.actor_reads = 0
        self.context = "local-test"
        self.ca = b"private fixture CA"
        self.overrides = {}
        self.uid = prep.CLUSTER_UID

    def invoke(self, args, data=None, *, end=None):
        assert args[:2] == ["get", "--raw"] and data is None and end is None
        path = args[2]
        self.requests.append(path)
        if path == "/api/v1/namespaces/kube-system":
            payload = {"metadata": {"name": "kube-system", "uid": self.uid, "ignored": "RESPONSE_SENTINEL"}}
        elif path == "/version":
            payload = {"gitVersion": "v1.36.7"}
        else:
            target = urlsplit(path)
            for kind, (collection, *names) in EXPECTED_COLLECTIONS.items():
                if target.path != collection:
                    continue
                selector = parse_qs(target.query)
                self.assert_query(selector, names)
                name = selector["fieldSelector"][0].removeprefix("metadata.name=")
                payload = self.overrides.get(f"{kind}/{name}", {
                    "apiVersion": collection.split("/", 2)[2].rsplit("/", 1)[0],
                    "kind": f"{kind}List", "metadata": {"resourceVersion": "17342"}, "items": [],
                    "ignored": "RESPONSE_SENTINEL",
                })
                break
            else:
                raise AssertionError(f"unexpected collection {target.path}")
        if isinstance(payload, subprocess.CompletedProcess):
            return payload
        return subprocess.CompletedProcess(args, 0, stdout=candidate.encoded(payload), stderr=b"")

    @staticmethod
    def assert_query(selector, names):
        assert set(selector) == {"fieldSelector", "limit"} and selector["limit"] == ["1"]
        assert selector["fieldSelector"] in [[f"metadata.name={name}"] for name in names]

    def whoami(self):
        self.actor_reads += 1
        return {"username": prep.ADMIN, "groups": prep.GROUPS, "credentialPublicIdentitySha256": "a" * 64}


class CollisionInventoryTests(unittest.TestCase):
    def setUp(self):
        self.client = CollisionNativeClient()
        self.native = self.enterContext(mock.patch.object(prep, "NativeClient", return_value=self.client))
        self.tls = self.enterContext(mock.patch.object(prep, "target_tls", return_value={
            "ipSans": [prep.SERVER_IP], "tlsVersion": "TLSv1.3", "serverCertificateDerSha256": "b" * 64,
        }))
        self.enterContext(mock.patch.object(prep, "process", side_effect=AssertionError("offline only")))
        self.now = datetime(2026, 12, 14, 12, 0, tzinfo=timezone.utc)
        self.clock = self.enterContext(mock.patch.object(prep, "utcnow", return_value=self.now))

    def run_cli(self, command):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = inventory.main([command])
        return result, stdout.getvalue(), stderr.getvalue()

    def assert_held(self, receipt):
        self.assertIs(receipt["approvalGranted"], False)
        self.assertIs(receipt["liveAcceptance"], False)
        self.assertIs(receipt["stage1Released"], False)
        self.assertEqual(receipt["applicationDeploymentAuthority"], "withheld")

    def test_scope_and_observe_use_all_sixteen_exact_name_filters(self):
        status, stdout, stderr = self.run_cli("scope")
        self.assertEqual((status, stderr), (0, ""))
        self.native.assert_not_called()
        scope = json.loads(stdout)
        self.assert_held(scope)
        expected = {f"{kind}/{name}" for kind, (_, *names) in EXPECTED_COLLECTIONS.items() for name in names}
        self.assertEqual(len(expected), 16)
        self.assertEqual(set(scope["collisionGets"]), expected)

        finished = self.now + timedelta(minutes=7)
        self.clock.side_effect = [self.now, finished]
        status, stdout, stderr = self.run_cli("observe")
        self.assertEqual((status, stderr), (0, ""))
        self.native.assert_called_once_with(prep.ADMIN_CONFIG)
        self.assertEqual(self.tls.call_count, 2)
        self.assertEqual(self.client.actor_reads, 2)
        self.assertEqual(self.client.requests[:2], ["/api/v1/namespaces/kube-system", "/version"])
        self.assertCountEqual(self.client.requests[2:-1], [request["path"] for request in scope["collisionGets"].values()])
        self.assertEqual(self.client.requests[-1], "/api/v1/namespaces/kube-system")
        self.assertNotIn("RESPONSE_SENTINEL", stdout)
        receipt = json.loads(stdout)
        self.assert_held(receipt)
        self.assertIs(receipt["secretsQueried"], False)
        self.assertIs(receipt["clusterMutationPerformed"], False)
        self.assertEqual(receipt["before"], receipt["after"])
        self.assertEqual(receipt["startedAtUtc"], prep.utc(self.now))
        self.assertEqual(receipt["observedAtUtc"], prep.utc(finished))
        self.assertEqual(receipt["expiresAtUtc"], prep.utc(self.now + prep.FRESHNESS))
        self.assertEqual(receipt["collisions"], {key: {**request, "resourceVersion": "17342", "present": False}
                                                 for key, request in scope["collisionGets"].items()})
        for ref in receipt["sources"].values():
            prep.verified_ref(ref)
        with self.assertRaisesRegex(prep.Refusal, "target observation identity mismatch"):
            prep.target_fields(receipt)

    def test_api_errors_never_establish_absence(self):
        for message in (
            b"Error from server (NotFound): the server could not find the requested resource",
            b'Error from server (NotFound): validatingadmissionpolicies.admissionregistration.k8s.io "staging-pvc" not found',
            b"Error from server (Forbidden): RESPONSE_SENTINEL",
        ):
            with self.subTest(message=message):
                self.client.overrides[COLLISION_KEY] = subprocess.CompletedProcess([], 1, stdout=b"", stderr=message)
                status, stdout, stderr = self.run_cli("observe")
                self.assertEqual((status, stdout), (2, ""))
                self.assertIn("Kubernetes read failed", stderr)
                self.assertNotIn("RESPONSE_SENTINEL", stderr)

    def test_positive_collision_and_unverifiable_lists_refuse_without_receipt(self):
        valid = {"apiVersion": "admissionregistration.k8s.io/v1", "kind": "ValidatingAdmissionPolicyList",
                 "metadata": {"resourceVersion": "17342"}, "items": []}
        cases = {
            "collision": {**valid, "items": [{"metadata": {"name": "staging-pvc"}}]},
            "unexpected type": {**valid, "kind": "ValidatingAdmissionPolicyBindingList"},
            "unexpected version": {**valid, "apiVersion": "v1"},
            "continuation": {**valid, "metadata": {"resourceVersion": "17342", "continue": "page-2"}},
            "remaining items": {**valid, "metadata": {"resourceVersion": "17342", "remainingItemCount": 1}},
            "malformed item count": {**valid, "metadata": {"resourceVersion": "17342", "remainingItemCount": False}},
            "missing revision": {**valid, "metadata": {}},
            "invalid items": {**valid, "items": None},
        }
        for label, payload in cases.items():
            with self.subTest(label=label):
                self.client.overrides[COLLISION_KEY] = payload
                status, stdout, stderr = self.run_cli("observe")
                self.assertEqual((status, stdout), (2, ""))
                self.assertIn(COLLISION_KEY, stderr)
                if label == "collision":
                    self.assertIn("possible staging object collision", stderr)

    def test_identity_change_and_expired_collection_refuse_without_receipt(self):
        changed_tls = {"ipSans": [prep.SERVER_IP], "tlsVersion": "TLSv1.3", "serverCertificateDerSha256": "c" * 64}
        self.tls.side_effect = [self.tls.return_value, changed_tls]
        status, stdout, stderr = self.run_cli("observe")
        self.assertEqual((status, stdout), (2, ""))
        self.assertIn("native target or actor changed", stderr)

        self.tls.side_effect = None
        self.clock.side_effect = [self.now, self.now + prep.FRESHNESS]
        status, stdout, stderr = self.run_cli("observe")
        self.assertEqual((status, stdout), (2, ""))
        self.assertIn("collision observation timing invalid", stderr)


if __name__ == "__main__":
    unittest.main()
