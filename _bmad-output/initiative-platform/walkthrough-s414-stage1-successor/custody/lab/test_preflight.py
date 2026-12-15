"""Offline negative cases for the lab preflight. No Docker or credential access."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import preflight as check


class PreflightTests(unittest.TestCase):
    def setUp(self):
        self.raw = check.TEMPLATE.read_bytes()
        self.expected = {"lab-retired-" + name: {"id": "X509SHA256=" + sha256(name.encode()).hexdigest()}
                         for name in ("shared", "env", "app", "observer")}
        self.reviewed = json.dumps(json.loads(self.raw)).replace(
            "{{LAB_USERS}}", json.dumps(list(self.expected)).replace('"', '\\"')).replace(
            "{{LAB_IDS}}", json.dumps([x["id"] for x in self.expected.values()]).replace('"', '\\"')).encode()
        self.results = json.loads((check.HERE / "rehearsal-result.json").read_bytes())["phases"]["recovered"]
        self.control = self.results["control"]
        self.calls = ["ready"] + [name for name in check.lab.USERS if name.startswith("old-")] * 2

    def validate(self, matrix=None, calls=None, control=None, uid=None):
        check.check_outcome(self.results["matrix"] if matrix is None else matrix,
                            self.calls if calls is None else calls,
                            self.control if control is None else control,
                            self.control["bindingUid"] if uid is None else uid)

    def test_exact_template_and_results(self):
        self.assertEqual(check.render(self.raw, self.expected, self.reviewed), self.reviewed)
        self.validate()

    def test_rejects_bad_json_and_duplicate_fields(self):
        for raw in (b"{", self.raw.replace(b'"type": "Webhook"', b'"type": "Node", "type": "Webhook"')):
            with self.assertRaises((ValueError, RuntimeError)):
                check.render(raw, self.expected, self.reviewed)

    def test_rejects_policy_drift(self):
        for old, new in ((b'"Deny"', b'"NoOpinion"'), (b'/lab/hook.json', b'/lab/other.json'),
                         (b'"cacheAuthorizedRequests": false', b'"cacheAuthorizedRequests": true'),
                         (b'{{LAB_IDS}}', b'[]'), (b'{{LAB_USERS}}', b'[]'), (b'Webhook', b'Unknown')):
            with self.subTest(old=old), self.assertRaises(RuntimeError):
                check.render(self.raw.replace(old, new), self.expected, self.reviewed)
        doc = json.loads(self.raw)
        doc["authorizers"].reverse()
        with self.assertRaises((KeyError, RuntimeError)):
            check.render(json.dumps(doc).encode(), self.expected, self.reviewed)

    def test_rejects_omitted_retired_identity_and_wrong_fingerprint(self):
        altered = copy.deepcopy(self.expected)
        altered["lab-retired-app"]["id"] = "X509SHA256=" + "0" * 64
        with self.assertRaises(RuntimeError):
            check.render(self.raw, altered, self.reviewed)
        del altered["lab-retired-app"]
        with self.assertRaises(RuntimeError):
            check.render(self.raw, altered, self.reviewed)

    def test_refuses_missing_identity_and_false_controls(self):
        matrix = self.results["matrix"]
        for name in matrix:
            partial = dict(matrix)
            partial.pop(name)
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                self.validate(matrix=partial)
            for status in (500, 403 if not name.startswith("old-") else 200):
                altered = copy.deepcopy(matrix)
                altered[name]["readControl"] = status
                with self.subTest(name=name, status=status), self.assertRaises(RuntimeError):
                    self.validate(matrix=altered)

    def test_requires_exact_callback_inventory_and_independent_admin(self):
        for calls in (self.calls[:-1], self.calls + ["old-shared"], ["unexpected"] + self.calls[1:]):
            with self.assertRaises(RuntimeError):
                self.validate(calls=calls)
        with self.assertRaises(RuntimeError):
            self.validate(control={**self.control, "bootstrapGroupAbsent": False})
        with self.assertRaises(RuntimeError):
            self.validate(uid="different")

    def test_changed_or_redirected_files_fail(self):
        with tempfile.TemporaryDirectory() as tmp:
            file = Path(tmp) / "policy"
            file.write_bytes(self.raw)
            bound = {file: sha256(self.raw).hexdigest()}
            check.verify_files(bound)
            file.write_bytes(self.raw + b" ")
            with self.assertRaises(RuntimeError):
                check.verify_files(bound)
            file.unlink()
            file.symlink_to(check.TEMPLATE)
            with self.assertRaises(RuntimeError):
                check.verify_files(bound)


if __name__ == "__main__":
    unittest.main()
