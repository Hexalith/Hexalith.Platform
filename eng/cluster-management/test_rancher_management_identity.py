import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_management_identity as identity


class ManagementIdentityTests(unittest.TestCase):
    def test_namespace_uid_must_be_valid_and_cannot_be_the_downstream_cluster(self):
        test_uid = "71d56df2-a34c-43bd-90fc-9fc8cff7abdd"
        doc = {"apiVersion": "v1", "kind": "Namespace",
               "metadata": {"name": "kube-system", "uid": test_uid}}
        self.assertEqual(identity.identify(json.dumps(doc)), test_uid)
        for bad in (identity.native.CLUSTER_UID, "00000000-0000-0000-0000-000000000000", "not-a-uid"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                doc["metadata"]["uid"] = bad
                identity.identify(json.dumps(doc))
        doc["metadata"].update(name="default", uid=test_uid)
        with self.assertRaisesRegex(ValueError, "bad-management-identity"):
            identity.identify(json.dumps(doc))

    def test_unsigned_approval_cannot_issue_a_request_or_claim_an_attempt_directory(self):
        with tempfile.TemporaryDirectory() as work:
            path = Path(work) / "s428-management-identity-fixture"
            path.mkdir(mode=0o700)
            (path / "approval.json").write_text("{}")
            (path / "approval.json").chmod(0o600)
            with patch.object(identity.native, "wire_get") as fetch:
                status = identity.main(["execute", "--request-dir", str(path),
                                        "--custody", "unused", "--kubeconfig", "unused", "--age", "unused"])
            self.assertEqual(status, 1)
            fetch.assert_not_called()
            self.assertFalse((path / "evidence").exists())
