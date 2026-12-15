"""Offline Story 4.14 evidence chain with throwaway OpenSSH receipt signers."""

import copy
from datetime import timedelta
import io
from pathlib import Path
import subprocess
import sys
import unittest
from unittest import mock

import candidate
import staging_stage1_prep as prep
import staging_stage1_receipt_trust as trust
import staging_stage1_successor as successor
import test_staging_stage1_successor as fixtures


class ReceiptTrustTests(unittest.TestCase):
    def at(self, seconds):
        return prep.utc(self.fixture.now + timedelta(seconds=seconds))

    def setUp(self):
        # Reuse the synthetic decision, issuance, target and fake native reads.
        # Only the three new role signatures use real, disposable OpenSSH keys.
        self.fixture = f = fixtures.Stage1SuccessorTests()
        self.addCleanup(f.doCleanups)
        f.setUp()
        self.root, self.write = f.root, f.write
        self.keys = self.root / "dummy-signers"
        self.keys.mkdir(mode=0o700)
        self.signers = {}
        self.run = subprocess.run
        for role, namespace in trust.NAMESPACES.items():
            path = self.keys / role
            self.keygen(["-q", "-t", "ed25519", "-N", "", "-f", str(path)])
            key = path.with_suffix(".pub").read_text().split()[1]
            self.signers[role] = {
                "namespace": namespace, "principal": "fixture-" + role, "publicKey": key,
                "fingerprint": trust.fingerprint(key), "validFromUtc": self.at(-60),
                "validUntilUtc": self.at(600), "revocationAuthority": "test-registry",
            }
        self.applied, self.readback = f.receipt_pair()

        def verify_only(argv, **kwargs):
            self.assertEqual(argv[:3], ["/usr/bin/ssh-keygen", "-Y", "verify"])
            return self.run(argv, **kwargs)

        # The receipt fixture blocks all subprocesses. Permit local verification only.
        self.enterContext(mock.patch.object(subprocess, "run", side_effect=verify_only))
        self.policy = {
            "kind": "s414-receipt-policy-v1", "version": "fixture-v1", "authority": "synthetic",
            "registry": "fixture-registry", "store": "fixture-store", "auditAuthority": "fixture-audit",
            "retentionVersion": "test-v1", "minimumRetentionSeconds": 3600, "retentionStartEvent": "writtenAtUtc",
            "signers": self.signers,
            "jobs": {role: {"serviceIdentity": role, "sourceRevision": "a" * 40,
                            **{k: prep.sha((role + k).encode()) for k in trust.JOB_PINS}} for role in trust.JOBS},
        }
        self.policy_ref = self.write("policy.json", self.policy)
        result = f.validate_readback(self.readback)
        self.anchor = {**{k: result[k] for k in trust.SHARED}, "runId": "fixture-001", "clusterUid": prep.CLUSTER_UID,
                       "policySha256": self.policy_ref["sha256"], "decisionSignatureSha256": f.signed["signature"]["sha256"]}
        self.record = {
            "kind": "s414-protected-run-v1", "registry": self.policy["registry"], "registeredAtUtc": self.at(-1),
            "anchor": self.anchor, "uniqueRun": True, "signerStatus": dict.fromkeys(trust.NAMESPACES, "active"),
            "statusCheckedAtUtc": self.at(19), "statusValidUntilUtc": self.at(60),
            "separation": {"applyControlsObserver": False, "applyControlsSigner": False, "workerControlsRetention": False},
            "packet": prep.repo_ref(f.folder / "packet.json", f.root), "decision": f.signed,
            "readback": prep.repo_ref(f.folder / "readback.json", f.root),
            "validation": self.write("validation.json", result), "validatedAtUtc": self.at(10),
            "workloads": {}, "statements": {},
        }
        f.clock.return_value = f.now + timedelta(seconds=20)
        self.build_jobs()
        self.build_archive()

    def keygen(self, args, data=None):
        return self.run(["/usr/bin/ssh-keygen", *args], input=data, capture_output=True, check=True,
                        timeout=10, env={"PATH": "/usr/bin:/bin", "HOME": str(self.keys)}).stdout

    def sign(self, role, details, second, *, signer=None, namespace=None):
        raw = candidate.encoded({"kind": "s414-evidence-statement-v1", "role": role, "anchor": self.anchor,
                                 "signedAtUtc": self.at(second), **details})
        sig = self.keygen(["-Y", "sign", "-f", str(self.keys / (signer or role)),
                           "-n", namespace or trust.NAMESPACES[role]], raw)
        self.record["statements"][role] = {"statement": self.write(role + "-statement.json", raw),
                                           "signature": self.write(role + ".sig", sig), "signedAtUtc": self.at(second)}

    def build_jobs(self):
        for role, receipt, second in (("apply", self.applied, 3), ("observer", self.readback, 9)):
            job = {"jobRunId": role + "-01", "startedAtUtc": receipt["startedAtUtc"],
                   "observedAtUtc": receipt["observedAtUtc"]}
            workload = self.write(role + "-workload.json", {
                "kind": "s414-protected-workload-v1", "anchor": self.anchor, "role": role,
                "authenticated": True, "pins": self.policy["jobs"][role], **job})
            self.record["workloads"][role] = workload
            details = {**job, "workloadSha256": workload["sha256"],
                       "applyReceiptSha256": self.readback["applyReceipt"]["sha256"]}
            if role == "apply":
                details.update(preDryRunSha256=receipt["preDryRun"]["sha256"],
                               preCreateSha256=receipt["preCreate"]["sha256"])
            else:
                first = self.record["statements"]["apply"]
                details.update(applyStatementSha256=first["statement"]["sha256"],
                               applySignatureSha256=first["signature"]["sha256"],
                               readbackSha256=self.record["readback"]["sha256"],
                               reviewsSha256=receipt["permissionReviews"]["sha256"],
                               observerFingerprint=receipt["before"]["selfSubjectReview"]["credentialPublicIdentitySha256"],
                               observerNotAfterUtc=receipt["observerNotAfterUtc"])
            self.sign(role, details, second)

    def version(self, raw, second):
        return {"sha256": prep.sha(raw), "readbackSha256": prep.sha(raw), "version": "v1", "readbackVersion": "v1",
                "bytes": len(raw), "mode": "COMPLIANCE", "encrypted": True, "writtenAtUtc": self.at(second),
                "retainUntilUtc": self.at(second + 3600)}

    def build_archive(self):
        record = self.record
        files = trust.evidence_files(self.policy_ref, record, successor.load_ref(record["packet"], self.root),
                                     self.applied, self.readback, self.root)
        early = [record["statements"]["apply"][k]["path"] for k in ("statement", "signature")]
        early.append(self.readback["applyReceipt"]["path"])
        self.inventory = {
            "kind": "s414-protected-inventory-v1", "anchor": self.anchor, "store": self.policy["store"],
            "retentionVersion": "test-v1", "readbackAtUtc": self.at(14),
            "objects": {name: self.version(raw, 3 if name in early else 12) for name, raw in files.items()},
        }
        self.seal()

    def seal(self):
        inventory = self.inventory
        audit = {"kind": "s414-retention-audit-v1", "authority": "fixture-audit", "anchor": self.anchor,
                 "store": "fixture-store", "readbackAtUtc": inventory["readbackAtUtc"],
                 "objectsSha256": prep.sha(candidate.encoded(inventory["objects"])),
                 "signers": {r: self.signers[r]["fingerprint"] for r in trust.JOBS},
                 "workloads": self.record["workloads"]}
        inventory["audit"] = self.write("audit.json", audit)
        ref = self.record["inventory"] = self.write("inventory.json", inventory)
        self.sign(trust.WITNESS, {"inventorySha256": ref["sha256"], "readbackAtUtc": inventory["readbackAtUtc"],
                                  "audit": inventory["audit"]}, 15)
        witness = self.record["statements"][trust.WITNESS]
        self.record["sealedVersions"] = {
            item["path"]: self.version((self.root / item["path"]).read_bytes(), 16)
            for item in (ref, inventory["audit"], witness["statement"], witness["signature"])}

    def validate(self):
        return trust.validate(self.policy_ref, self.write("record.json", self.record), root=self.root)

    def test_exact_duration_three_real_signatures_and_no_live_grant(self):
        result = self.validate()
        self.fixture.assert_held(result)
        self.assertIs(result["offlineValidationPassed"], True)
        self.assertIs(result["receiptProvenanceVerified"], False)
        self.assertIs(result["independentObserverCustody"], False)
        self.assertEqual(result["protectedVersionCount"], len(self.inventory["objects"]) + 4)
        self.fixture.native.assert_not_called()
        self.assertEqual(self.fixture.client.calls, [])

    def test_cli_with_external_pins_requires_all_five_rendered_manifests(self):
        record = self.write("record.json", self.record)
        args = ["--policy", self.policy_ref["path"], "--policy-sha256", self.policy_ref["sha256"],
                "--record", record["path"], "--record-sha256", record["sha256"]]
        with mock.patch.object(sys, "stdout", new_callable=io.StringIO) as out:
            self.assertEqual(trust.main(args, root=self.root), 0)
        report = prep.object_json(out.getvalue())
        self.fixture.assert_held(report)
        self.assertEqual(report["recordSha256"], record["sha256"])
        self.assertNotIn("publicKey", report)
        for name in candidate.FILES:
            self.assertIn("fixture/manifests/" + name, self.inventory["objects"])
        del self.inventory["objects"]["fixture/manifests/" + candidate.FILES[-1]]
        self.seal()
        with self.assertRaisesRegex(prep.Refusal, "incomplete"):
            self.validate()

    def test_pins_are_independent_and_modified_files_are_refused(self):
        record = self.write("record.json", self.record)
        for ref in (self.policy_ref, record, self.readback["applyReceipt"], self.readback["permissionReviews"],
                    self.record["statements"]["observer"]["statement"], self.inventory["audit"]):
            path = self.root / ref["path"]
            data = path.read_bytes()
            path.write_bytes(data + b"\n")
            with self.subTest(path=path.name), self.assertRaisesRegex(prep.Refusal, "digest mismatch"):
                trust.validate(self.policy_ref, record, root=self.root)
            path.write_bytes(data)
        # Replacing a receipt with its signed statement cannot satisfy the receipt reference.
        statement = self.record["statements"]["apply"]["statement"]
        self.write("apply.json", (self.root / statement["path"]).read_bytes())
        with self.assertRaisesRegex(prep.Refusal, "digest mismatch"):
            self.validate()

    def test_swapped_key_wrong_namespace_and_rebound_bytes(self):
        for overrides in ({"signer": "apply"}, {"namespace": trust.NAMESPACES["apply"]}):
            self.sign("observer", {}, 9, **overrides)
            with self.subTest(overrides=overrides), self.assertRaisesRegex(prep.Refusal, "signature verification"):
                self.validate()
        self.sign("observer", {}, 9)
        with self.assertRaisesRegex(prep.Refusal, "statement binding"):
            self.validate()
        item = self.record["statements"]["observer"]
        raw = (self.root / item["statement"]["path"]).read_bytes()
        item["statement"] = self.write("observer-statement.json", raw + b"\n")
        with self.assertRaisesRegex(prep.Refusal, "signature verification"):
            self.validate()

    def test_duplicate_keys_untrusted_signers_and_expired_policies(self):
        first = self.signers["apply"]
        for changes in ({"publicKey": first["publicKey"], "fingerprint": first["fingerprint"]},
                        {"publicKey": prep.PUBLIC_KEY, "fingerprint": trust.fingerprint(prep.PUBLIC_KEY)},
                        {"principal": first["principal"]}, {"principal": "*"}, {"principal": "x\ny"},
                        {"namespace": first["namespace"]}, {"fingerprint": "other"},
                        {"validUntilUtc": self.at(299)}, {"validFromUtc": self.at(1)}):
            with self.subTest(fields=list(changes)), mock.patch.dict(self.signers["observer"], changes):
                with self.assertRaises(prep.Refusal):
                    trust.check_policy(self.policy, self.fixture.now, self.fixture.now + timedelta(seconds=300))
        for duration in (0, -1, True, 0.1, "3600", None):
            with self.subTest(duration=duration), self.assertRaises(prep.Refusal):
                trust.check_policy({**self.policy, "minimumRetentionSeconds": duration},
                                   self.fixture.now, self.fixture.now + timedelta(seconds=300))

    def test_controller_replay_revocation_separation_and_timing(self):
        for obj, key, value in (
                (self.record, "uniqueRun", False), (self.record, "registeredAtUtc", self.at(1)),
                (self.record, "registry", "different"), (self.record, "statusValidUntilUtc", self.at(20)),
                (self.record, "statusCheckedAtUtc", self.at(14)), (self.record, "validatedAtUtc", self.at(8)),
                (self.record["signerStatus"], "observer", "revoked"),
                (self.record["signerStatus"], trust.WITNESS, "unknown"),
                (self.record["separation"], "applyControlsSigner", True),
                (self.record["separation"], "applyControlsObserver", True),
                (self.record["separation"], "workerControlsRetention", 0),
                (self.anchor, "runId", "another-run"), (self.anchor, "packetSha256", "0" * 64),
                (self.anchor, "decisionSignatureSha256", "1" * 64), (self.anchor, "clusterUid", "other"),
                (self.anchor, "policySha256", "2" * 64), (self.record, "untrustedSigner", "extra")):
            with self.subTest(key=key), mock.patch.dict(obj, {key: value}), self.assertRaises(prep.Refusal):
                self.validate()

    def test_changed_workload_trigger_and_runtime(self):
        ref = self.record["workloads"]["observer"]
        original = successor.load_ref(ref, self.root)
        for field in ("serviceIdentity", "sourceRevision", *trust.JOB_PINS):
            altered = copy.deepcopy(original)
            altered["pins"][field] = "changed"
            self.record["workloads"]["observer"] = self.write("other.json", altered)
            with self.subTest(field=field), self.assertRaisesRegex(prep.Refusal, "workload binding"):
                self.validate()

    def test_witness_cannot_approve_bad_versions_or_short_retention(self):
        entries = self.inventory["objects"]
        item = entries[self.record["validation"]["path"]]
        for field, value in (("retainUntilUtc", self.at(3611)), ("encrypted", 1), ("mode", "other"),
                             ("version", "latest"), ("readbackVersion", "different"), ("sha256", "0" * 64),
                             ("readbackSha256", "0" * 64), ("bytes", item["bytes"] + 1),
                             ("writtenAtUtc", self.at(9))):
            with self.subTest(field=field), mock.patch.dict(item, {field: value}):
                self.seal()
                with self.assertRaises(prep.Refusal):
                    self.validate()
        del entries[self.readback["permissionReviews"]["path"]]
        self.seal()
        with self.assertRaisesRegex(prep.Refusal, "incomplete"):
            self.validate()

    def test_late_apply_deposit_and_incomplete_witness_seal(self):
        item = self.inventory["objects"][self.readback["applyReceipt"]["path"]]
        with mock.patch.dict(item, {"writtenAtUtc": self.at(5), "retainUntilUtc": self.at(3605)}):
            self.seal()
            with self.assertRaisesRegex(prep.Refusal, "out of sequence"):
                self.validate()
        self.seal()
        del self.record["sealedVersions"][self.record["statements"][trust.WITNESS]["signature"]["path"]]
        with self.assertRaisesRegex(prep.Refusal, "incomplete"):
            self.validate()

    def test_cli_refusal_does_not_echo_input(self):
        with mock.patch.object(sys, "stderr", new_callable=io.StringIO) as err, \
                mock.patch.object(sys, "stdout", new_callable=io.StringIO) as out:
            code = trust.main(["--policy", "INPUT_SENTINEL", "--policy-sha256", "x",
                               "--record", "not-present", "--record-sha256", "y"])
        self.assertEqual((code, out.getvalue()), (2, ""))
        self.assertNotIn("INPUT_SENTINEL", err.getvalue())


if __name__ == "__main__":
    unittest.main()
