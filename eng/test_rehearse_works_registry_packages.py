"""Non-listening tests of the rehearsal's source, archive and CI boundaries."""
import copy
from pathlib import Path
import tempfile
import unittest
import zipfile

from owner_packages_lock import archive_path, content_hash, registry_lock
from rehearse_works_registry_packages import JOINED, REQUIRED, WORKS, check_tests, package, selection, validate_output


class RegistryRehearsalTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.inventory = {}
        self.graph = {"libraries": {}}
        for name in REQUIRED:
            path = archive_path(self.work, name, "1.0.0")
            path.parent.mkdir(parents=True)
            path.write_bytes(b"selected")
            self.inventory[name] = dict(version="1.0.0", contentHash=content_hash(b"selected"))
            self.graph["libraries"][name + "/1.0.0"] = dict(type="package", path=name.lower() + "/1.0.0")

    def test_scoped_lock_contains_all_owners(self):
        locked = registry_lock({"test": self.graph}, self.work, self.inventory)
        self.assertEqual(set(REQUIRED), {row["id"] for row in locked["packages"]})

    def test_wrong_version_missing_api_package_or_source_fallback_refuses(self):
        for name in REQUIRED:
            for mutation in ("source", "missing", "old"):
                with self.subTest(name=name, mutation=mutation):
                    graph = copy.deepcopy(self.graph)
                    row = graph["libraries"].pop(name + "/1.0.0")
                    if mutation == "source":
                        graph["libraries"][name + "/1.0.0"] = dict(row, type="project")
                    if mutation == "old":
                        graph["libraries"][name + "/0.1.0"] = row
                    with self.assertRaises(ValueError):
                        registry_lock({"package": graph}, self.work, self.inventory)

    def test_restore_substitution_and_wrong_writer_refuse(self):
        name = WORKS + "Server"
        archive_path(self.work, name, "1.0.0").write_bytes(b"substitution")
        with self.assertRaises(ValueError):
            registry_lock({"test": self.graph}, self.work, self.inventory)
        (self.work / (name + ".dll")).write_bytes(b"writer")
        with self.assertRaises(ValueError):
            validate_output(self.work, {name: {"assemblySha256": "actor"}}, [name])

    def test_wrong_producer_or_revision_refuses_even_when_id_matches(self):
        name = WORKS + "Server"
        path = self.work / "owner.nupkg"
        for producer, revision in (("Works", "a"), ("Other", "a"), ("Works", "b")):
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("a.nuspec", f'<package><metadata><id>{name}</id><version>1.0.0</version>'
                                 f'<repository url="https://github.com/Hexalith/Hexalith.{producer}" commit="{revision}" />'
                                 '</metadata></package>')
                archive.writestr("lib/net11.0/" + name + ".dll", b"body")
            if producer == "Works" and revision == "a":
                self.assertEqual(package(path, name, "1.0.0", "a")["version"], "1.0.0")
            else:
                with self.assertRaises(ValueError):
                    package(path, name, "1.0.0", "a")

    def test_missing_skipped_or_duplicate_joined_cases_refuse(self):
        xml = self.work / "result.xml"
        for rows in ([], [("join", "Skip")], [("join", "Pass")] * 2, [("other", "Pass")]):
            xml.write_text("<assembly>" + "".join(f'<test method="{m}" result="{r}"/>' for m, r in rows) + "</assembly>")
            with self.assertRaises(ValueError):
                check_tests(xml, ["join"])

    def test_ci_requires_both_selections_and_all_intents(self):
        mode = dict(tests=sorted(JOINED), selection=dict(root="root", intents={str(i): str(i) for i in range(20)}))
        graph = dict.fromkeys(REQUIRED, "match")
        evidence = dict(qualifying=False, writerClearance="withheld", catalogDigest="root", source=mode,
                        package=copy.deepcopy(mode), WorksRegistryStartupTests=["test"] * 5,
                        WorksRegistryBindingTests=["join"], prebuild=graph, launcher=graph, writer=graph)
        selection(evidence)
        for key in ("tests", "root", "intents", "policy", "startup", "scope"):
            report = copy.deepcopy(evidence)
            selected = report["package"]["selection"]
            if key == "tests":
                report["package"]["tests"].pop()
            elif key == "root":
                selected["root"] = "stale"
            elif key == "intents":
                selected["intents"].pop("0")
            elif key == "policy":
                selected["intents"]["0"] = "other"
            elif key == "startup":
                report["WorksRegistryStartupTests"].pop()
            else:
                report["qualifying"] = True
            with self.assertRaises(ValueError):
                selection(report)
