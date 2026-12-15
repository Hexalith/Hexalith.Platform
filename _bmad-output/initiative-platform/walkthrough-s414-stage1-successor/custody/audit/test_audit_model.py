"""Public dummy data only. No signing, authentication, provider calls or file fixtures."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_model as model
from audit_model import candidate, digest, prep


def timestamp(seconds):
    return prep.utc(datetime(2026, 12, 15, tzinfo=timezone.utc) + timedelta(seconds=seconds))


def make_scope():
    roles = {role: {"principal": "fixture-" + role, "controlDomain": "domain-" + role,
                    "canEditBucketPolicy": role == "owner"} for role in model.ROLES}
    anchor = {"runId": "fixture-23", "policySha256": digest("dummy-policy")}
    return {"kind": "synthetic-s414-audit", **anchor, "anchor": anchor, "roles": roles,
            "project": "fixture-project", "bucket": "fixture-archive", "generation": 7,
            "retentionVersion": "fixture-retention", "signers": {"apply": "fake-a", "observer": "fake-b"},
            "workloads": {"apply": "fixture-a", "observer": "fixture-b"},
            "classes": {"primary": {"input.json": "inputs", "apply.json": "apply",
                                    "observer.json": "observer", "result.json": "validation"},
                        "seal": {"inventory.json": "inventory", "audit.json": "audit",
                                 "witness.json": "witness", "witness.sig": "witness"}},
            "intervals": {"primary": [timestamp(0), timestamp(30)], "seal": [timestamp(30), timestamp(60)]},
            "witnessAtUtc": timestamp(40), "decisionAtUtc": timestamp(65), "deadlineUtc": timestamp(70)}


def checkpoint(scope, phase, streams):
    start, end = scope["intervals"][phase]
    sources = {"requests": "requestSource", "operations": "registry", "policy": "policyMonitor"}
    pins = {name: {"source": scope["roles"][sources[name]]["principal"], "fromUtc": start,
                   "throughUtc": end, "receivedAtUtc": timestamp(32 if phase == "primary" else 61),
                   "count": len(rows), "sha256": digest(rows)} for name, rows in streams.items()}
    if phase == "seal":
        pins["policy"].update(throughUtc=timestamp(65), receivedAtUtc=timestamp(65))
    return pins


def fixture():
    scope = make_scope()
    files = {"primary": {p: candidate.encoded({"marker": p}) for p in scope["classes"]["primary"]}}
    versions, evidence, pins = {}, {}, {}
    for phase in ("primary", "seal"):
        if phase == "seal":
            common = {"anchor": scope["anchor"], "store": scope["bucket"], "readbackAtUtc": timestamp(30)}
            audit = candidate.encoded({**common, "kind": "s414-retention-audit-v1",
                                       "authority": "fixture-collector", "objectsSha256": digest(versions["primary"]),
                                       "signers": scope["signers"], "workloads": scope["workloads"]})
            inventory = candidate.encoded({**common, "kind": "s414-protected-inventory-v1",
                                           "retentionVersion": "fixture-retention", "objects": versions["primary"],
                                           "audit": {"path": "audit.json", "sha256": prep.sha(audit)}})
            files[phase] = {"audit.json": audit, "inventory.json": inventory,
                            "witness.json": b"dummy witness", "witness.sig": b"unsigned dummy marker"}
        start, end = scope["intervals"][phase]
        if phase == "seal":
            end = scope["decisionAtUtc"]
        policy = [{"seq": seq, "atUtc": at, "boundary": boundary, "policySha256": scope["policySha256"],
                   "scopeSha256": digest(scope), "generation": 7}
                  for seq, at, boundary in ((1, start, "open"), (2, end, "close"))]
        operations, requests = [], []
        versions[phase] = {}
        for i, (path, raw) in enumerate(files[phase].items()):
            version = f"{phase}-{i}"
            write = (2 if phase == "primary" else 34) + 4*i
            item = {"version": version, "readbackVersion": version, "sha256": prep.sha(raw),
                    "readbackSha256": prep.sha(raw), "bytes": len(raw), "mode": "COMPLIANCE", "encrypted": True,
                    "writtenAtUtc": timestamp(write), "retainUntilUtc": timestamp(write + 2592000)}
            versions[phase][path] = item
            category = scope["classes"][phase][path]
            key = f"s414/stage1/qualification/fixture-23/{category}/{prep.sha(path.encode())}/{prep.sha(raw)}"
            for j, action in enumerate(("PutObject", "GetObject", "GetObjectRetention")):
                reader = "witnessReader" if phase == "primary" else "sealReader"
                role = "intake" if j == 0 else reader
                request = {"seq": len(requests)+1, "txid": f"tx-{version}-{j}", "action": action,
                           "atUtc": timestamp(write+j), "status": 200, "project": "fixture-project",
                           "bucket": "fixture-archive", "key": key}
                requests.append(request)
                operations.append({**request, "actor": scope["roles"][role]["principal"],
                                   "path": path, "version": version, "versionRecordSha256": digest(item),
                                   "scopeSha256": digest(scope), "runId": "fixture-23"})
        evidence[phase] = {"policy": policy, "operations": operations, "requests": requests}
        pins[phase] = checkpoint(scope, phase, evidence[phase])
    return dict(scope=scope, scope_pin=digest(scope), files=files, versions=versions,
                evidence=evidence, checkpoints=pins)


class CorrelationTests(unittest.TestCase):
    def setUp(self):
        self.data = fixture()

    def reject(self, refresh=False):
        if refresh:
            for phase, rows in self.data["evidence"].items():
                self.data["checkpoints"][phase] = checkpoint(self.data["scope"], phase, rows)
        with self.assertRaises(prep.Refusal):
            model.rehearse(**self.data)

    def test_complete_stays_held(self):
        result = model.rehearse(**self.data)
        self.assertTrue(result["syntheticConsistency"])
        self.assertEqual(result["transactions"], 24)
        for flag in ("independentAuditCoverageVerified", "administratorSeparationVerified",
                     "storageChangesAuthorized", "issuanceAuthorized", "stage1Released"):
            self.assertIs(result[flag], False)

    def test_different_source_order_joins_by_transaction(self):
        rows = self.data["evidence"]["primary"]
        rows["requests"].reverse()
        for seq, row in enumerate(rows["requests"], 1):
            row["seq"] = seq
        self.data["checkpoints"]["primary"] = checkpoint(self.data["scope"], "primary", rows)
        self.assertEqual(model.rehearse(**self.data)["transactions"], 24)

    def test_pinned_input_cannot_change(self):
        self.data["scope"]["generation"] += 1
        self.reject()

    def test_administrator_and_worker_controls(self):
        for role, field, other in (("owner", "principal", "routineAdministrator"),
                                   ("owner", "controlDomain", "policyMonitor"),
                                   ("collector", "controlDomain", "intake"),
                                   ("observer", "principal", "apply"),
                                   ("collector", "controlDomain", "apply"),
                                   ("routineAdministrator", "canEditBucketPolicy", "owner")):
            with self.subTest(role=role, field=field), self.assertRaises(prep.Refusal):
                roles = make_scope()["roles"]
                roles[role][field] = roles[other][field]
                model.check_roles(roles)

    def test_unmatched_missing_and_truncated_streams(self):
        for phase in model.PHASES:
            for names in (("requests",), ("operations",), ("operations", "requests"), ("policy",)):
                with self.subTest(phase=phase, names=names):
                    self.data = fixture()
                    for name in names:
                        self.data["evidence"][phase][name].pop()
                    self.reject()
                    self.reject(refresh=True)

    def test_wrong_version_actor_run_digest_or_scope(self):
        for field in ("version", "actor", "runId", "scopeSha256", "versionRecordSha256", "path"):
            with self.subTest(field=field):
                self.data = fixture()
                self.data["evidence"]["seal"]["operations"][1][field] = "other"
                self.reject(refresh=True)

    def test_wrong_key_resource_outcome_timing_or_sequence(self):
        for field, value in (("bucket", "other"), ("project", "other"), ("key", "different"),
                             ("atUtc", timestamp(0)), ("status", 403), ("seq", True), ("seq", 9)):
            with self.subTest(field=field):
                self.data = fixture()
                for source in ("requests", "operations"):
                    self.data["evidence"]["primary"][source][1][field] = value
                self.reject(refresh=True)

    def test_duplicate_and_cross_phase_transaction(self):
        for phase in model.PHASES:
            self.data = fixture()
            for source in ("requests", "operations"):
                self.data["evidence"][phase][source][1]["txid"] = "tx-primary-0-0"
            self.reject(refresh=True)

    def test_transient_policy_change_despite_matching_endpoints(self):
        rows = self.data["evidence"]["primary"]["policy"]
        rows.insert(1, {"seq": 2, "boundary": "changed"})
        rows.insert(2, {"seq": 3, "boundary": "restored"})
        rows[-1]["seq"] = 4
        self.reject(refresh=True)

    def test_policy_generation_drift(self):
        self.data["evidence"]["seal"]["policy"][1]["generation"] += 1
        self.reject(refresh=True)

    def test_policy_monitor_must_cover_final_decision(self):
        self.data["evidence"]["seal"]["policy"][-1]["atUtc"] = timestamp(60)
        self.reject(refresh=True)

    def test_primary_coverage_must_arrive_before_audit_deposit(self):
        self.data["checkpoints"]["primary"]["requests"]["receivedAtUtc"] = timestamp(35)
        self.reject()

    def test_extra_request_is_not_silently_discarded(self):
        rows = self.data["evidence"]["primary"]["requests"]
        rows.append({**rows[0], "txid": "unregistered", "seq": len(rows) + 1})
        self.reject(refresh=True)

    def test_coverage_gap_late_or_substituted_source(self):
        for phase, field, value in (("primary", "throughUtc", timestamp(29)), ("seal", "fromUtc", timestamp(31)),
                                    ("primary", "receivedAtUtc", timestamp(41)), ("seal", "receivedAtUtc", timestamp(66)),
                                    ("seal", "source", "fixture-owner")):
            with self.subTest(phase=phase, field=field):
                self.data = fixture()
                self.data["checkpoints"][phase]["policy"][field] = value
                self.reject()

    def test_reject_weak_or_mutable_closing_record(self):
        for field, value in (("encrypted", False), ("mode", "GOVERNANCE"), ("readbackVersion", "latest"),
                             ("retainUntilUtc", timestamp(2592000 + 45))):
            with self.subTest(field=field):
                self.data = fixture()
                self.data["versions"]["seal"]["witness.sig"][field] = value
                self.reject()

    def test_audit_and_inventory_must_describe_primary_objects(self):
        self.data["versions"]["primary"]["input.json"]["version"] = "wrong"
        with self.assertRaises(prep.Refusal):
            model.check_primary_references(self.data["scope"], self.data["versions"]["primary"],
                                           self.data["files"]["seal"])


if __name__ == "__main__":
    unittest.main()
