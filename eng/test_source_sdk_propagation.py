"""Evaluate the real MSBuild source SDK contract without compiling or granting runtime authority."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import itertools
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET

from current_catalog_view import PLATFORM_CONSUMERS

ROOT = Path(__file__).resolve().parents[1]
OPTIONS = None
# The guard admits the catalog's default source SDK by version range: the oldest default the old fixed list held (4.1.0) and every later one.
SOURCE_SDK_FLOOR = "4.1.0"


def parsed(version):
    """MSBuild's version-function reading: optional leading v, one to four numeric parts, any -/+ suffix ignored."""
    text = version[1:] if version.startswith(("v", "V")) else version
    parts = re.split(r"[-+]", text, maxsplit=1)[0].split(".")
    if not 1 <= len(parts) <= 4 or not all(part.isascii() and part.isdigit() for part in parts):
        return None
    return tuple(int(part) for part in parts) + (0,) * (4 - len(parts))


def supported_source_sdk(version):
    value = parsed(version)
    return value is not None and value >= parsed(SOURCE_SDK_FLOOR)


class SourceSdkPropagationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="platform-source-sdk-metadata-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.fixture = Path(cls.temporary.name) / "Hexalith.Platform.Composition.csproj"
        if cls.fixture.stem not in PLATFORM_CONSUMERS or not (ROOT / "src" / cls.fixture.stem / cls.fixture.name).is_file():
            raise AssertionError("Metadata parents must use the exact existing Composition consumer context.")
        cls.explicit = "ControlContext=keep;hexalithEventStoreVersion=4.1.0"
        project = ET.Element("Project", Sdk="Microsoft.NET.Sdk")
        group = ET.SubElement(project, "ItemGroup")
        for name in ["DomainService", "Contracts"]:
            item = ET.SubElement(group, "ProjectReference", Include=str(
                ROOT / "references/Hexalith.EventStore/src" / ("Hexalith.EventStore." + name)
                / ("Hexalith.EventStore." + name + ".csproj")))
            if name == "Contracts":
                ET.SubElement(item, "AdditionalProperties").text = cls.explicit
        cls.fixture.write_bytes(ET.tostring(project, encoding="utf-8"))
        cls.evaluations = []
        cls.eval_lock = threading.Lock()
        cls.dir_counter = itertools.count()
        cls.msbuild_env = {**os.environ, "DOTNET_CLI_USE_MSBUILD_SERVER": "0", "DOTNET_NOLOGO": "1"}
        cls.default_sdk = cls.invoke(cls.fixture, ["-p:UseHexalithProjectReferences=true"])["Properties"]["HexalithEventStoreVersion"]
        # Source consumers follow the owning catalog's current SDK; package cohort qualification
        # stays separate and cannot be inferred from this metadata-only source check.
        if not supported_source_sdk(cls.default_sdk):
            raise AssertionError("The focused controls require a parseable source SDK of at least " + SOURCE_SDK_FLOOR
                                 + ", not " + repr(cls.default_sdk) + ".")

    @classmethod
    def invoke(cls, project, properties, target=None, configuration="Release"):
        args = ["dotnet", "msbuild", str(project), "-nologo", "-p:Configuration=" + configuration,
                "-p:DirectoryBuildPropsPath=" + str(ROOT / "Directory.Build.props"),
                "-p:DirectoryBuildTargetsPath=" + str(ROOT / "Directory.Build.targets"),
                "-p:DirectoryPackagesPropsPath=" + str(ROOT / "Directory.Packages.props"),
                *properties, "-getProperty:HexalithEventStoreVersion,RestoreUseStaticGraphEvaluation,BuildsToolingAssemblyPath",
                "-getItem:ProjectReference,Reference"]
        if OPTIONS.artifacts:
            args.append("-p:ArtifactsPath=" + str(OPTIONS.artifacts.resolve()))
        if OPTIONS.published_tool_root:
            args.append("-p:HexalithBuildsPublishedToolRoot=" + str(OPTIONS.published_tool_root.resolve()))
        if target:
            args.append("-target:" + target)
        result = subprocess.run(args, cwd=ROOT, env=cls.msbuild_env, capture_output=True, text=True, timeout=120)
        with cls.eval_lock:
            index = len(cls.evaluations)
            cls.evaluations.append({"command": args, "exitCode": result.returncode})
        prefix = OPTIONS.evidence / ("evaluation-" + str(index))
        prefix.with_suffix(".stdout").write_text(result.stdout)
        prefix.with_suffix(".stderr").write_text(result.stderr)
        if result.returncode:
            raise AssertionError("Actual MSBuild metadata evaluation failed: " + result.stdout + result.stderr)
        return json.loads(result.stdout)

    def selection(self, properties):
        document = self.invoke(self.fixture, properties)
        entries = {item["Filename"]: item for item in document["Items"]["ProjectReference"]}
        return document, entries["Hexalith.EventStore.DomainService"].get("AdditionalProperties", "")

    def test_default_source_uses_the_recorded_catalog_selection(self):
        document, metadata = self.selection(["-p:UseHexalithProjectReferences=true"])
        self.assertEqual(self.default_sdk, document["Properties"]["HexalithEventStoreVersion"])
        self.assertEqual(";HexalithEventStoreVersion=" + self.default_sdk + ";UseHexalithProjectReferences=true", metadata)

    def test_default_source_sdk_guard_is_a_version_range_rule(self):
        for version in ["4.1.0", "5.3.1", "v5.3.1", "5.4.0-preview.1", "6.0.0"]:
            with self.subTest(version=version):
                self.assertTrue(supported_source_sdk(version))
        for version in ["4.0.4", "3.132.2", "", "invalid-version", "5.3.1.0.0", "5.x"]:
            with self.subTest(version=version):
                self.assertFalse(supported_source_sdk(version))

    def test_explicit_historical_global_selection_is_preserved(self):
        document, metadata = self.selection(["-p:UseHexalithProjectReferences=true", "-p:HexalithEventStoreVersion=4.0.4"])
        self.assertEqual("4.0.4", document["Properties"]["HexalithEventStoreVersion"])
        self.assertEqual(";HexalithEventStoreVersion=4.0.4;UseHexalithProjectReferences=true", metadata)

    def test_explicit_case_insensitive_edge_and_unrelated_metadata_are_preserved(self):
        document, _ = self.selection(["-p:UseHexalithProjectReferences=true"])
        contracts = next(item for item in document["Items"]["ProjectReference"] if item["Filename"] == "Hexalith.EventStore.Contracts")
        self.assertEqual(self.explicit + ";UseHexalithProjectReferences=true", contracts["AdditionalProperties"])

    def removal_edge(self, removal, assignment=""):
        project = ET.parse(self.fixture)
        edge = project.getroot().find("ItemGroup/ProjectReference")
        edge.set("GlobalPropertiesToRemove", removal)
        if assignment:
            ET.SubElement(edge, "AdditionalProperties").text = assignment
        path = Path(self.temporary.name) / ("removed-edge-" + str(next(self.dir_counter))) / self.fixture.name
        path.parent.mkdir()
        project.write(path, encoding="utf-8")
        result = self.invoke(path, ["-p:UseHexalithProjectReferences=true"])
        return next(item for item in result["Items"]["ProjectReference"]
                    if item["Filename"] == "Hexalith.EventStore.DomainService")

    def test_removed_sdk_property_is_not_reintroduced_case_insensitively(self):
        for removal in ["HexalithEventStoreVersion", "Other; hexalithEVENTSTOREversion ;Keep"]:
            with self.subTest(removal=removal):
                edge = self.removal_edge(removal)
                self.assertEqual(";UseHexalithProjectReferences=true", edge["AdditionalProperties"])
                self.assertEqual(removal, edge["GlobalPropertiesToRemove"])
        edge = self.removal_edge("HexalithEventStoreVersionFuture")
        self.assertIn("HexalithEventStoreVersion=" + self.default_sdk, edge["AdditionalProperties"])

    def test_explicit_sdk_assignment_on_a_removed_edge_keeps_its_precedence(self):
        assignment = "ControlContext=keep;hexalithEventStoreVersion=4.1.0"
        edge = self.removal_edge("HexalithEventStoreVersion", assignment)
        self.assertEqual(assignment + ";UseHexalithProjectReferences=true", edge["AdditionalProperties"])

    def test_real_direct_and_sdk_promoted_tooling_edges_retain_the_neutral_catalog(self):
        composition = ROOT / "src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj"
        tests = ROOT / "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj"
        published = OPTIONS.published_tool_root
        for properties in [[], ["-p:UseHexalithProjectReferences=true"]]:
            for project, target in [(composition, None), (tests, "IncludeTransitiveProjectReferences")]:
                with self.subTest(project=project, properties=properties, binding="published" if published else "project"):
                    result = self.invoke(project, properties, target, configuration="Debug")
                    edges = [item for item in result["Items"]["ProjectReference"]
                             if item["Filename"] == "Hexalith.Builds.Tooling"]
                    references = [item for item in result["Items"]["Reference"]
                                  if item["Identity"] == "Hexalith.Builds.Tooling"]
                    if published:
                        expected = (published / "Hexalith.Builds.Tooling.dll").resolve()
                        self.assertTrue(expected.is_file())
                        self.assertEqual([], edges)
                        self.assertEqual(1, len(references))
                        self.assertEqual(expected, Path(result["Properties"]["BuildsToolingAssemblyPath"]).resolve())
                        self.assertEqual(expected, Path(references[0]["HintPath"]).resolve())
                        continue
                    self.assertEqual("", result["Properties"]["BuildsToolingAssemblyPath"])
                    self.assertEqual([], references)
                    self.assertEqual(1, len(edges))
                    self.assertRegex(edges[0].get("GlobalPropertiesToRemove", ""),
                                     r"(?i)(?:^|;)\s*HexalithEventStoreVersion\s*(?:;|$)")
                    self.assertNotRegex(edges[0].get("AdditionalProperties", ""),
                                        r"(?i)(?:^|;)\s*HexalithEventStoreVersion\s*=")

    def test_mapped_direct_and_sdk_promoted_tooling_edges_keep_producer_authority(self):
        # These signals test metadata selection only; the separate real producer
        # mapping/native catalog run authenticates the complete source graph.
        signals = ["-p:HexalithSourceMappingMode=source", "-p:HexalithSourceMappingHash=" + "a" * 64,
                   "-p:HEXALITH_SOURCE_MAPPING_HASH=" + "b" * 64,
                   "-p:HEXALITH_SOURCE_MAPPING_PATH=" + str(Path(self.temporary.name) / "metadata-only.json")]
        composition = ROOT / "src/Hexalith.Platform.Composition/Hexalith.Platform.Composition.csproj"
        tests = ROOT / "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj"
        for signal in signals:
            for project, target in [(composition, None), (tests, "IncludeTransitiveProjectReferences")]:
                with self.subTest(signal=signal, project=project):
                    result = self.invoke(project, ["-p:UseHexalithProjectReferences=true", signal], target, configuration="Debug")
                    edges = [item for item in result["Items"]["ProjectReference"] if item["Filename"] == "Hexalith.Builds.Tooling"]
                    if OPTIONS.published_tool_root:
                        self.assertEqual([], edges)
                        continue
                    self.assertEqual(1, len(edges))
                    self.assertNotRegex(edges[0].get("GlobalPropertiesToRemove", ""),
                                        r"(?i)(?:^|;)\s*HexalithEventStoreVersion\s*(?:;|$)")
                    self.assertNotRegex(edges[0].get("AdditionalProperties", ""),
                                        r"(?i)(?:^|;)\s*HexalithEventStoreVersion\s*=")

    def test_package_mode_does_not_add_source_edge_metadata(self):
        document, metadata = self.selection(["-p:UseHexalithProjectReferences=false"])
        self.assertEqual("", metadata)
        self.assertNotEqual("true", document["Properties"]["RestoreUseStaticGraphEvaluation"])

    def excluded(self, signal):
        document, metadata = self.selection(["-p:UseHexalithProjectReferences=true", signal])
        self.assertEqual("", metadata)
        self.assertNotEqual("true", document["Properties"]["RestoreUseStaticGraphEvaluation"])

    def test_source_mapping_mode_keeps_its_version_authority(self):
        self.excluded("-p:HexalithSourceMappingMode=source")

    def test_source_mapping_hash_keeps_its_version_authority(self):
        self.excluded("-p:HexalithSourceMappingHash=" + "a" * 64)

    def test_parent_mapping_hash_keeps_its_version_authority(self):
        self.excluded("-p:HEXALITH_SOURCE_MAPPING_HASH=" + "b" * 64)

    def test_parent_mapping_path_keeps_its_version_authority(self):
        # A metadata-only exclusion signal; this is never accepted as an authenticated mapping.
        self.excluded("-p:HEXALITH_SOURCE_MAPPING_PATH=" + str(Path(self.temporary.name) / "not-an-authenticated-mapping.json"))

    def test_actual_sdk_promoted_references_receive_the_same_selected_sdk(self):
        project = ROOT / "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj"
        properties = ["-p:UseHexalithProjectReferences=true"]
        before = self.invoke(project, properties)["Items"]["ProjectReference"]
        after = self.invoke(project, properties, "IncludeTransitiveProjectReferences")["Items"]["ProjectReference"]
        previous = {item["FullPath"] for item in before}
        promoted = [item for item in after if item["FullPath"] not in previous]
        self.assertTrue(promoted, "The actual restored SDK graph must promote at least one reference.")
        for item in promoted:
            values = re.findall(r"(?:^|;)\s*HexalithEventStoreVersion\s*=([^;]+)", item.get("AdditionalProperties", ""), re.IGNORECASE)
            removes_sdk = re.search(r"(?:^|;)\s*HexalithEventStoreVersion\s*(?:;|$)", item.get("GlobalPropertiesToRemove", ""), re.IGNORECASE)
            self.assertEqual([] if removes_sdk else [self.default_sdk], values)
            modes = re.findall(r"(?:^|;)\s*UseHexalithProjectReferences\s*=([^;]+)", item.get("AdditionalProperties", ""), re.IGNORECASE)
            self.assertEqual(["true"], modes)


    def child_selection(self, assignments="", global_properties=None):
        directory = Path(self.temporary.name) / ("child-selection-" + str(next(self.dir_counter)))
        directory.mkdir()
        leaf = directory / "observe-child.targets"
        leaf.write_text("<Project><Target Name='ObserveSourceModeLeaf' Returns='@(_ObservedSourceMode)'><ItemGroup><_ObservedSourceMode Include='$(MSBuildProjectName)'><Mode>$(UseHexalithProjectReferences)</Mode><Sdk>$(HexalithEventStoreVersion)</Sdk><EventStoreFromSource>$(HexalithEventStoreFromSource)</EventStoreFromSource></_ObservedSourceMode></ItemGroup></Target></Project>")
        project = ET.Element("Project", Sdk="Microsoft.NET.Sdk")
        group = ET.SubElement(project, "ItemGroup")
        reference = ET.SubElement(group, "ProjectReference", Include=str(ROOT / "references/Hexalith.Tenants/src/Hexalith.Tenants.Contracts/Hexalith.Tenants.Contracts.csproj"))
        if assignments:
            ET.SubElement(reference, "AdditionalProperties").text = assignments
        target = ET.SubElement(project, "Target", Name="ObserveChildSourceMode", Returns="@(_ObservedChildSourceMode)")
        task = ET.SubElement(target, "MSBuild", Projects="@(ProjectReference)", Targets="ObserveSourceModeLeaf", BuildInParallel="false",
                             Properties="%(ProjectReference.AdditionalProperties)",
                             RemoveProperties="DirectoryBuildPropsPath;DirectoryBuildTargetsPath;DirectoryPackagesPropsPath")
        ET.SubElement(task, "Output", TaskParameter="TargetOutputs", ItemName="_ObservedChildSourceMode")
        fixture = directory / "Hexalith.Platform.Composition.csproj"
        fixture.write_bytes(ET.tostring(project, encoding="utf-8"))
        document = self.invoke(fixture, ["-p:CustomAfterMicrosoftCommonTargets=" + str(leaf),
                              "-getTargetResult:ObserveChildSourceMode", *(global_properties or [])],
                              "ObserveChildSourceMode", configuration="Debug")
        items = document["TargetResults"]["ObserveChildSourceMode"]["Items"]
        self.assertEqual(1, len(items))
        self.assertEqual("Hexalith.Tenants.Contracts", items[0]["Identity"])
        return items[0]

    def test_default_debug_source_mode_reaches_actual_owner_without_global_override(self):
        child = self.child_selection()
        self.assertEqual("true", child["Mode"])
        self.assertEqual(self.default_sdk, child["Sdk"])
        self.assertEqual("true", child["EventStoreFromSource"])

    def test_explicit_global_source_mode_reaches_actual_owner(self):
        child = self.child_selection(global_properties=["-p:UseHexalithProjectReferences=true"])
        self.assertEqual("true", child["Mode"])
        self.assertEqual(self.default_sdk, child["Sdk"])
        self.assertEqual("true", child["EventStoreFromSource"])

    def test_explicit_global_package_mode_keeps_actual_owner_in_package_mode(self):
        child = self.child_selection(global_properties=["-p:UseHexalithProjectReferences=false"])
        self.assertEqual("false", child["Mode"])
        self.assertNotEqual("true", child.get("EventStoreFromSource", ""))

    def test_case_insensitive_explicit_package_edge_keeps_its_own_sdk(self):
        child = self.child_selection("ControlContext=keep;useHEXALITHProjectReferences=false;hexalithEventStoreVersion=4.1.0")
        self.assertEqual("false", child["Mode"])
        self.assertEqual("4.1.0", child["Sdk"])
        self.assertNotEqual("true", child.get("EventStoreFromSource", ""))

    def test_explicit_sdk_only_edge_still_inherits_default_debug_source_mode(self):
        child = self.child_selection("ControlContext=keep;hexalithEventStoreVersion=4.1.0")
        self.assertEqual("true", child["Mode"])
        self.assertEqual("4.1.0", child["Sdk"])
        self.assertEqual("true", child["EventStoreFromSource"])

    def test_source_mode_propagation_is_independent_of_an_empty_sdk_selection(self):
        child = self.child_selection(global_properties=["-p:HexalithEventStoreVersion="])
        self.assertEqual("true", child["Mode"])
        self.assertEqual("true", child["EventStoreFromSource"])

    def test_default_debug_sdk_promoted_edges_keep_source_mode_without_global_override(self):
        project = ROOT / "tests/Hexalith.Platform.Composition.Tests/Hexalith.Platform.Composition.Tests.csproj"
        before = self.invoke(project, [], configuration="Debug")["Items"]["ProjectReference"]
        after = self.invoke(project, [], "IncludeTransitiveProjectReferences", configuration="Debug")["Items"]["ProjectReference"]
        previous = {item["FullPath"] for item in before}
        promoted = [item for item in after if item["FullPath"] not in previous]
        self.assertTrue(promoted)
        for item in promoted:
            values = re.findall(r"(?:^|;)\s*HexalithEventStoreVersion\s*=([^;]+)", item.get("AdditionalProperties", ""), re.IGNORECASE)
            removes_sdk = re.search(r"(?:^|;)\s*HexalithEventStoreVersion\s*(?:;|$)", item.get("GlobalPropertiesToRemove", ""), re.IGNORECASE)
            self.assertEqual([] if removes_sdk else [self.default_sdk], values)
            modes = re.findall(r"(?:^|;)\s*UseHexalithProjectReferences\s*=([^;]+)", item.get("AdditionalProperties", ""), re.IGNORECASE)
            self.assertEqual(["true"], modes)


    def test_explicit_package_edge_overrides_inherited_global_source_mode(self):
        child = self.child_selection("ControlContext=keep;useHEXALITHProjectReferences=false;hexalithEventStoreVersion=4.1.0",
                                     ["-p:UseHexalithProjectReferences=true"])
        self.assertEqual("false", child["Mode"])
        self.assertEqual("4.1.0", child["Sdk"])
        self.assertNotEqual("true", child.get("EventStoreFromSource", ""))

    def restore_edge(self, assignments="", properties=None, solution=False):
        directory = Path(self.temporary.name) / ("restore-control-" + str(next(self.dir_counter)))
        owner = directory / "owner"
        owner.mkdir(parents=True)
        (owner / "Directory.Build.props").write_text("<Project><PropertyGroup><TargetFramework>net10.0</TargetFramework><UseHexalithProjectReferences Condition=\"'$(UseHexalithProjectReferences)' == ''\">false</UseHexalithProjectReferences><HexalithEventStoreVersion Condition=\"'$(HexalithEventStoreVersion)' == ''\">4.0.4</HexalithEventStoreVersion><ManagePackageVersionsCentrally>false</ManagePackageVersionsCentrally></PropertyGroup></Project>")
        child = owner / "RestoreOwner.csproj"
        child.write_text("<Project Sdk='Microsoft.NET.Sdk'><ItemGroup><PackageReference Include='Hexalith.EventStore.DomainService' Version='$(HexalithEventStoreVersion)' /><PackageReference Include='Microsoft.Bcl.Cryptography' Version='11.0.1' /></ItemGroup><ItemGroup Condition=\"'$(UseHexalithProjectReferences)' == 'true'\"><ProjectReference Include='RestoreLeaf.csproj' /></ItemGroup></Project>")
        (owner / "RestoreLeaf.csproj").write_text("<Project Sdk='Microsoft.NET.Sdk' />")
        project = ET.Element("Project", Sdk="Microsoft.NET.Sdk")
        ET.SubElement(project, "Import", Project=str(ROOT / "Directory.Build.props"))
        ET.SubElement(project, "Import", Project=str(ROOT / "Directory.Packages.props"))
        group = ET.SubElement(project, "ItemGroup")
        reference = ET.SubElement(group, "ProjectReference", Include=str(child))
        if assignments:
            ET.SubElement(reference, "AdditionalProperties").text = assignments
        ET.SubElement(project, "Import", Project=str(ROOT / "Directory.Build.targets"))
        parent = directory / "Hexalith.Platform.Composition.csproj"
        parent.write_bytes(ET.tostring(project, encoding="utf-8"))
        entry = parent
        if solution:
            entry = directory / "RestoreControl.slnx"
            entry.write_text('<Solution><Project Path="' + parent.name + '" /></Solution>')
            solution_props = ET.Element("Project")
            ET.SubElement(solution_props, "Import", Project=str(ROOT / "Directory.Solution.props"))
            (directory / "Directory.Solution.props").write_bytes(ET.tostring(solution_props, encoding="utf-8"))
        artifacts = directory / "artifacts"
        args = ["dotnet", "restore", str(entry), "--artifacts-path", str(artifacts),
                "-p:Configuration=Debug", "-nodeReuse:false", *(properties or [])]
        completed = subprocess.run(args, cwd=ROOT, env=self.msbuild_env, capture_output=True, text=True, timeout=180)
        with self.eval_lock:
            index = len(self.evaluations)
            self.evaluations.append({"command": args, "exitCode": completed.returncode})
        prefix = OPTIONS.evidence / ("restore-" + str(index))
        prefix.with_suffix(".stdout").write_text(completed.stdout)
        prefix.with_suffix(".stderr").write_text(completed.stderr)
        self.assertEqual(0, completed.returncode, completed.stdout + completed.stderr)
        assets = artifacts / "obj/RestoreOwner/project.assets.json"
        document = json.loads(assets.read_bytes())
        (OPTIONS.evidence / ("restore-" + str(index) + "-owner-assets.json")).write_text(json.dumps(document, indent=2) + "\n")
        leaf = artifacts / "obj/RestoreLeaf/project.assets.json"
        return document["libraries"], leaf.exists()

    def test_default_debug_restore_keeps_the_actual_source_and_sdk_graph(self):
        libraries, leaf = self.restore_edge()
        self.assertTrue(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/" + self.default_sdk, libraries)

    def test_restore_preserves_explicit_package_edge_and_sdk_against_global_source(self):
        libraries, leaf = self.restore_edge("useHEXALITHProjectReferences=false;hexalithEventStoreVersion=4.1.0",
                                            ["-p:UseHexalithProjectReferences=true"])
        self.assertFalse(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/4.1.0", libraries)

    def test_restore_preserves_explicit_sdk_only_and_inherits_default_source_mode(self):
        libraries, leaf = self.restore_edge("hexalithEventStoreVersion=4.1.0")
        self.assertTrue(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/4.1.0", libraries)

    def test_explicit_legacy_restore_choice_is_retained_and_exposes_the_context_loss(self):
        libraries, leaf = self.restore_edge(properties=["-p:RestoreUseStaticGraphEvaluation=false"])
        self.assertFalse(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/4.0.4", libraries)

    def test_package_restore_keeps_its_original_owner_defaults(self):
        libraries, leaf = self.restore_edge(properties=["-p:UseHexalithProjectReferences=false"])
        self.assertFalse(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/4.0.4", libraries)


    def test_solution_restore_keeps_default_debug_edge_source_and_sdk_context(self):
        libraries, leaf = self.restore_edge(solution=True)
        self.assertTrue(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/" + self.default_sdk, libraries)

    def test_solution_package_restore_keeps_its_original_owner_defaults(self):
        libraries, leaf = self.restore_edge(properties=["-p:UseHexalithProjectReferences=false"], solution=True)
        self.assertFalse(leaf)
        self.assertIn("Hexalith.EventStore.DomainService/4.0.4", libraries)

    def test_explicit_restore_engine_choice_is_preserved_for_source_and_package_modes(self):
        for mode in ["true", "false"]:
            for engine in ["true", "false"]:
                with self.subTest(mode=mode, engine=engine):
                    document = self.invoke(self.fixture, ["-p:UseHexalithProjectReferences=" + mode,
                                           "-p:RestoreUseStaticGraphEvaluation=" + engine])
                    self.assertEqual(engine, document["Properties"]["RestoreUseStaticGraphEvaluation"])


def load_tests(loader, tests, pattern):
    """Discovery cannot supply this command's evidence arguments; run_tuple_ci invokes it through main()."""
    return unittest.TestSuite() if OPTIONS is None else tests


def main():
    global OPTIONS
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--artifacts", type=Path)
    parser.add_argument("--published-tool-root", type=Path)
    OPTIONS = parser.parse_args()
    if OPTIONS.evidence.exists():
        raise ValueError("Choose a fresh metadata-control evidence directory.")
    OPTIONS.evidence.mkdir(parents=True)
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(SourceSdkPropagationTests)
    if suite.countTestCases() != 30:
        raise ValueError("The source SDK metadata contract requires exactly thirty controls.")
    tests = list(suite)
    result = unittest.TestResult()
    result_lock = threading.Lock()
    SourceSdkPropagationTests.setUpClass()
    try:
        def run_one(case):
            local = unittest.TestResult()
            case.run(local)
            with result_lock:
                result.testsRun += local.testsRun
                result.failures.extend(local.failures)
                result.errors.extend(local.errors)
                result.skipped.extend(local.skipped)
                result.expectedFailures.extend(local.expectedFailures)
                result.unexpectedSuccesses.extend(local.unexpectedSuccesses)
            return case, local

        workers = min(6, max(2, os.cpu_count() or 4))
        with ThreadPoolExecutor(max_workers=workers) as pool:
            outcomes = list(pool.map(run_one, tests))
        for case, local in outcomes:
            status = "ok" if local.wasSuccessful() and not local.skipped else "FAIL"
            print(f"{case.id()} ... {status}", file=sys.stderr)
            for _, trace in local.failures + local.errors:
                print(trace, file=sys.stderr)
    finally:
        (OPTIONS.evidence / "commands.json").write_text(json.dumps(SourceSdkPropagationTests.evaluations, indent=2) + "\n")
        SourceSdkPropagationTests.doClassCleanups()
    passed = result.testsRun == 30 and not result.skipped and result.wasSuccessful()
    (OPTIONS.evidence / "result.json").write_text(json.dumps({"expected": 30, "executed": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors), "skipped": len(result.skipped),
        "passed": passed, "qualificationCredit": False,
        "scope": "Real metadata evaluation only; controlled mapping signals grant no authentication or runtime authority."}, indent=2) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
