"""Non-listening tests of the rehearsal's source, archive and CI boundaries."""
import copy
from pathlib import Path
import hashlib
import subprocess
import tempfile
import unittest
import zipfile

from owner_packages_lock import archive_path, content_hash, registry_lock
from rehearse_works_registry_packages import (ACTOR_TEST, BINDING, JOINED, REQUIRED, REVISIONS, STARTUP_CASES, WORKS, check_tests,
                                              export, package, selection, source_projects, validate_output)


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
            self.graph["libraries"][name + "/1.0.0"] = dict(
                type="package", path=name.lower() + "/1.0.0", sha512=content_hash(b"selected"))

    def test_uncommitted_or_unselected_owner_is_refused_before_export(self):
        root = self.work / "owner"
        subprocess.run(["git", "init", "-q", root], check=True)
        subprocess.run(["git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                        "commit", "--allow-empty", "-qm", "selected"], cwd=root, check=True)
        revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
        self.assertEqual(export(root, self.work / "clean", revision)["revision"], revision)
        with self.assertRaises(ValueError):
            export(root, self.work / "wrong", "0" * 40)
        (root / "untracked.cs").touch()
        with self.assertRaises(ValueError):
            export(root, self.work / "dirty", revision)

    def test_five_passing_startup_rows_cannot_replace_a_missing_case(self):
        rows = list(STARTUP_CASES)
        rows[-1] = rows[0]
        xml = self.work / "startup.xml"
        xml.write_text("<assembly>" + "".join(f'<test name="{name}" result="Pass"/>' for name in rows) + "</assembly>")
        with self.assertRaises(ValueError):
            check_tests(xml, STARTUP_CASES, names=True)

    def test_stale_restore_hash_or_path_refuses_even_with_correct_cached_archive(self):
        for field in ("path", "sha512"):
            graph = copy.deepcopy(self.graph)
            graph["libraries"][WORKS + "Server/1.0.0"][field] = "stale"
            with self.assertRaises(ValueError):
                registry_lock({"prebuild": self.graph, "launcher": graph}, self.work, self.inventory)

    def test_source_mode_requires_the_selected_owner_projects(self):
        names = ["Hexalith.EventStore.Gateway", "Hexalith.EventStore.Server"]
        graph = {"project": {"restore": {"projectPath": "/fixture/test.csproj"}}, "libraries": {
            name + "/1.0": dict(type="project", path=f"../es/src/{name}/{name}.csproj") for name in names}}
        self.assertEqual(set(source_projects(graph, Path("/es"))), set(names))
        for change in (dict(type="package"), dict(path="other.csproj")):
            altered = copy.deepcopy(graph)
            altered["libraries"][names[0] + "/1.0"].update(change)
            with self.assertRaises(ValueError):
                source_projects(altered, Path("/es"))

    def test_scoped_lock_contains_all_owners(self):
        locked = registry_lock({"test": self.graph}, self.work, self.inventory)
        self.assertEqual(set(REQUIRED), {row["id"] for row in locked["packages"]})
        with self.assertRaises(ValueError):
            registry_lock({"writer": self.graph}, self.work, self.inventory)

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
                        package=copy.deepcopy(mode), WorksRegistryStartupTests=list(STARTUP_CASES),
                        WorksRegistryBindingTests=[BINDING], prebuild=graph, launcher=graph, writer=graph)
        evidence.update(inputs={k: dict(revision=v, overlaySha256=hashlib.sha256(b"").hexdigest()) for k, v in REVISIONS.items()},
                        archives={name: dict(assemblySha256="match") for name in REQUIRED}, prebuildStartup=[ACTOR_TEST],
                        prebuildSelection=copy.deepcopy(mode["selection"]))
        selection(evidence)
        for key in ("tests", "root", "intents", "policy", "startup", "prebuild", "scope"):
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
            elif key == "prebuild":
                report["prebuildSelection"]["intents"]["0"] = "other"
            else:
                report["qualifying"] = True
            with self.assertRaises(ValueError):
                selection(report)
