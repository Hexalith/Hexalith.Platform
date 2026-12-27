"""Mutation cases for the design, independent of any GitHub decision."""
import copy
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

import probe
import replay as r


class ReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan = r.read_plan()
        cls.module, cls.snapshots, cls.provenance, cls.catalog, _ = r.source_inputs(cls.plan)
        cls.services = r.processes(cls.plan, cls.module)

    def setUp(self):
        self.input = copy.deepcopy(self.plan)

    def graph(self):
        r.candidate_graph(self.input, self.services, self.catalog)

    def test_repeat_and_stop(self):
        first = r.select(self.plan)
        self.assertEqual(first["selected"], "memories")
        self.assertEqual(first["status"], "implementation-only")
        self.assertEqual(len(first["owners"]), 18)
        self.assertEqual(r.encode(first), r.encode(r.select(self.plan)))
        blocked = r.select(self.plan, ["memories"])
        self.assertEqual(blocked["status"], "blocked")
        self.assertIsNone(blocked["selected"])

    def test_exclude_before_ranking(self):
        del self.input["candidate"]
        for owner in ("parties", "projects", "eventstore", "EventStore"):
            with self.subTest(owner=owner), self.assertRaisesRegex(ValueError, owner + " excluded"):
                self.input["candidateRoot"]["module"] = owner
                r.select(self.input)

    def test_platform_and_direct_references(self):
        for name in ("Platform", "Builds", "McpCli", "EventStore", "Tenants", "Platform/references/Memories"):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, name):
                plan = copy.deepcopy(self.plan)
                plan["ownerDirect"][name] = "0"*40
                r.source_inputs(plan)
        self.input["platformDirect"]["Memories"] = self.plan["memories"]
        with self.assertRaisesRegex(ValueError, "Platform pin Memories"):
            r.source_inputs(self.input)

    def test_tool_is_not_builds_main(self):
        self.input["tool"]["version"] = "6.25.1"
        with self.assertRaisesRegex(ValueError, r.TOOL):
            r.tool_identity(self.input)

    def test_selection_and_replay_bind_raw_active_bytes(self):
        active = r.suite(self.plan, self.module)
        proof = self.plan["proposalSha256"]
        self.assertEqual(r.digest(active), proof)
        r.check_closure(self.snapshots, self.snapshots, None)
        proposed = dict(self.snapshots, memories=active)
        r.check_closure(self.snapshots, proposed, proof)
        with self.assertRaisesRegex(ValueError, "memories"):
            r.check_closure(self.snapshots, proposed, None)
        with self.assertRaisesRegex(ValueError, "memories"):
            r.check_closure(self.snapshots, self.snapshots, proof)
        for owner in proposed:
            with self.subTest(owner=owner), self.assertRaisesRegex(ValueError, owner):
                r.check_closure(self.snapshots, {**proposed, owner: proposed[owner]+b" "}, proof)

    def test_source_alias_and_budgets(self):
        for key, value in [("entry", self.module["tests"][0]["entry"]), ("name", "functional-retention"),
                           ("executor", "python3"), ("mode", "source"), ("reportFormat", "xml"),
                           ("executionTimeoutSeconds", 0), ("executionTimeoutSeconds", 300.0),
                           ("stopTimeoutSeconds", -1), ("stopTimeoutSeconds", True)]:
            with self.subTest(key=key, value=value), self.assertRaisesRegex(ValueError, "platform-candidate"):
                self.input["profile"] = {**self.plan["profile"], key: value}
                r.suite(self.input, self.module)

    def test_require_the_service_challenge_on_an_authenticated_transport(self):
        for field, value in [("endpoint", "http"), ("refusalChallenge", ""),
                             ("credentialSchema", "none"), ("caseQuery", "create"),
                             ("invocationPrefix", "/"), ("keepTransportOnRefusal", False)]:
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "configuration"):
                self.input["configuration"] = {**self.plan["configuration"], field: value}
                r.suite(self.input, self.module)

    def test_nonempty_distinct_ids(self):
        first, second = self.plan["requiredTestIds"]
        for ids in ([], [first], [first, first], [first, "replacement"], [second, first]):
            with self.subTest(ids=ids), self.assertRaisesRegex(ValueError, "requiredTestIds"):
                self.input["requiredTestIds"] = ids
                r.suite(self.input, self.module)

    def test_native_report_must_join_each_result_to_its_entry_and_execution(self):
        body = Path("release") / (r.TEST + ".dll")
        report = ET.Element("TestRun")
        definitions = ET.SubElement(report, "TestDefinitions")
        results = ET.SubElement(report, "Results")
        for i, identifier in enumerate(self.plan["requiredTestIds"]):
            name, method = identifier.rsplit(".", 1)
            unit = ET.SubElement(definitions, "UnitTest", id=str(i))
            ET.SubElement(unit, "TestMethod", className=name, name=method, codeBase=str(body))
            ET.SubElement(unit, "Execution", id=f"run{i}")
            result = ET.SubElement(results, "UnitTestResult", testName=identifier, testId=str(i),
                                   executionId=f"run{i}", outcome="Failed")
            error = ET.SubElement(ET.SubElement(result, "Output"), "ErrorInfo")
            ET.SubElement(error, "Message").text = "offline probe - no environment"
        for key, value in [("testId", "0"), ("executionId", "run0"), ("testName", "wrong"), ("outcome", "Passed")]:
            changed = copy.deepcopy(report)
            changed.find("Results")[1].set(key, value)
            with self.subTest(key=key), self.assertRaises(ValueError):
                probe.check_report(changed, r.IDS, body)
        with self.assertRaises(ValueError):
            probe.check_report(report, r.IDS, Path("other.dll"))
        results.remove(results[1])
        with self.assertRaisesRegex(ValueError, "missing native IDs"):
            probe.check_report(report, r.IDS, body)

    def test_missing_projects(self):
        for row in self.plan["candidate"]:
            with self.subTest(name=row["id"]), self.assertRaisesRegex(ValueError, row["id"]):
                self.input["candidate"] = [p for p in self.plan["candidate"] if p != row]
                self.graph()

    def test_every_consumer_cell(self):
        for row in self.input["candidate"]:
            for key in list(row["loads"]):
                row["loads"].remove(key)
                with self.subTest(name=row["id"], key=key), self.assertRaisesRegex(ValueError, row["id"]):
                    self.graph()
                row["loads"].append(key)

    def test_private_feed_and_order(self):
        access = r.MEM + "AccessTelemetry.Contracts"
        r.index(self.input["candidate"])[access]["proof"] = "project"
        with self.assertRaisesRegex(ValueError, access):
            self.graph()
        rows = self.input["candidate"] = copy.deepcopy(self.plan["candidate"])
        rows[4], rows[5] = rows[5], rows[4]
        with self.assertRaisesRegex(ValueError, "EventStoreExtensions dependency Hexalith.Memories.EventStore"):
            self.graph()

    def test_service_cannot_replace_the_final_measured_test(self):
        rows = self.input["candidate"]
        rows[-1], rows[-2] = rows[-2], rows[-1]
        with self.assertRaisesRegex(ValueError, r.TEST):
            self.graph()

    def test_release_and_image_substitution(self):
        for field in ("version", "commit", "archiveSha512", "assemblySha256", "packages", "kind", "loads"):
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "Hexalith.EventStore.Contracts"):
                plan = copy.deepcopy(self.plan)
                r.index(plan["released"])["Hexalith.EventStore.Contracts"][field] = "changed"
                r.releases(plan, self.provenance, self.catalog)
        self.input["images"][0]["digest"] = "sha256:" + "0"*64
        with self.assertRaisesRegex(ValueError, "Tenants images"):
            r.releases(self.input, self.provenance, self.catalog)

    def test_operator_task_must_match_the_released_owner(self):
        self.input["startupTask"]["sha256"] = "0"*64
        with self.assertRaisesRegex(ValueError, "create-synthetic-tenant"):
            r.releases(self.input, self.provenance, self.catalog)

    def test_no_frozen_or_dummy_client(self):
        for client in ("Hexalith.Memories.Cli", "Hexalith.Memories.Mcp", "Hexalith.EventStore.Admin.Cli",
                       "Hexalith.EventStore.Admin.Mcp", "dotnet restore", "Manifest", "Assembly.Load"):
            with self.subTest(client=client), self.assertRaisesRegex(ValueError, "client"):
                self.input["processes"]["client"]["entry"] = client
                r.processes(self.input, self.module)
            with self.assertRaisesRegex(ValueError, "McpCli"):
                self.input["configuration"]["client"] = [client]
                r.suite(self.input, self.module)
        self.input["configuration"] = dict(self.plan["configuration"], agentEligibilityChange=True)
        with self.assertRaisesRegex(ValueError, "McpCli"):
            r.suite(self.input, self.module)


if __name__ == "__main__":
    unittest.main()
