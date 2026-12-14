import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

import prepare_acceptance as prepare
import verify_full as verify

TRX = """<?xml version="1.0" encoding="utf-8"?>
<TestRun>
  <Results>
    <UnitTestResult testName="{name}" outcome="Passed" />
  </Results>
</TestRun>
"""


def write_trx(results, name):
    results.mkdir(parents=True, exist_ok=True)
    (results / "results.trx").write_text(TRX.format(name=name))


class VerifyFullTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("dotnet"), "The source graph control requires MSBuild")
    def test_component_key_tracks_evaluated_suite_sources_and_imports(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "platform"
            guard = root.parent / "Hexalith.EventStore/tests/Hexalith.EventStore.Server.Tests"
            custody = root / "tests/Hexalith.Platform.Custody.Tests"
            agents_host = root / "tests/Hexalith.Platform.Agents.Host.Tests"
            library = root / "src/Library"
            for folder in (guard, custody, agents_host, library):
                folder.mkdir(parents=True)
            props = root / "shared.props"
            props.write_text("<Project />")
            binary = root / "reference.dll"
            binary.write_bytes(b"original reference")
            published = root / "published-fixture.nupkg"
            published.write_bytes(b"original fixture")
            custom_source = root / "external.cs"
            custom_source.write_text("class External {}")
            custom_target = root / "caller.targets"
            custom_target.write_text('<Project><ItemGroup><Compile Include="' + str(custom_source)
                                     + '" /></ItemGroup></Project>')
            hook = patch.dict(os.environ, {"CustomAfterMicrosoftCommonTargets": str(custom_target)})
            hook.start()
            self.addCleanup(hook.stop)
            # A plain MSBuild fixture keeps this test independent of package restore.
            for folder in (guard, custody, agents_host, library):
                reference = ('<ProjectReference Include="../../src/Library/Library.csproj" />'
                             if folder == custody else "")
                (folder / (folder.name + ".csproj")).write_text(
                    '<Project><Import Project="' + str(props) + '" /><ItemGroup>'
                    '<Compile Include="*.cs" /><EmbeddedResource Include="*.json" />' +
                    '<Reference Include="Fixture"><HintPath>' + str(binary) + '</HintPath></Reference>' +
                    '<PublishedTenantQuerySelectorFixture Include="' + str(published) + '" />' +
                    reference + '</ItemGroup><Target Name="GetTargetPath" />'
                    '<Import Project="$(CustomAfterMicrosoftCommonTargets)" /></Project>')
            for folder in (guard, custody, agents_host, library):
                (folder / "Cell.cs").write_text("class Original {}")
            baseline = verify.component_inputs(root, "Debug")
            (root / "notes.txt").write_text("unrelated")
            self.assertEqual(baseline, verify.component_inputs(root, "Debug"))
            for path in (custody / "Cell.cs", guard / "Cell.cs", agents_host / "Cell.cs", library / "Cell.cs",
                         custody / "new.json", binary, published, custom_source, props):
                with self.subTest(path=path):
                    original = path.read_bytes() if path.exists() else None
                    path.write_bytes(b"<Project><!-- changed --></Project>" if path == props else b"changed")
                    self.assertNotEqual(baseline, verify.component_inputs(root, "Debug"))
                    if original is None:
                        path.unlink()
                    else:
                        path.write_bytes(original)
            binary.unlink()
            with self.assertRaises(FileNotFoundError):
                verify.component_inputs(root, "Debug")
            binary.write_bytes(b"original reference")
            (agents_host / "Hexalith.Platform.Agents.Host.Tests.csproj").unlink()
            with self.assertRaisesRegex(ValueError, "Missing required EXT-HOST-1 suite project"):
                verify.component_inputs(root, "Debug")

    @unittest.skipUnless(shutil.which("dotnet"), "The compiler settings control requires the .NET SDK")
    def test_replay_fingerprint_binds_compiler_options_and_effective_global_json(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            root = base / "platform"
            guard = base / "Hexalith.EventStore/tests/Hexalith.EventStore.Server.Tests"
            custody = root / "tests/Hexalith.Platform.Custody.Tests"
            agents_host = root / "tests/Hexalith.Platform.Agents.Host.Tests"
            major = subprocess.check_output(["dotnet", "--version"], text=True).split(".", 1)[0]
            for directory in (guard, custody, agents_host):
                directory.mkdir(parents=True)
                (directory / (directory.name + ".csproj")).write_text(
                    '<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><TargetFramework>net' + major +
                    '.0</TargetFramework></PropertyGroup></Project>')
                (directory / "Cell.cs").write_text("public class Cell {}")
            config = base / "global.json"
            config.write_text(json.dumps({"test": {"runner": "VSTest"}}))
            baseline = verify.component_inputs(root, "Debug", base / "build-logs")
            self.assertEqual(baseline, verify.component_inputs(root, "Debug"))
            with patch.dict(os.environ, {"DefineConstants": "NEW_TEST_SYMBOL"}):
                self.assertNotEqual(baseline, verify.component_inputs(root, "Debug"))
            config.write_text(json.dumps({"test": {"runner": "Microsoft.Testing.Platform"}}))
            self.assertNotEqual(baseline, verify.component_inputs(root, "Debug"))

    def test_suite_command_uses_mtp_flags_version_suffix_and_explicit_prebuilt(self):
        project = Path("/tmp/Hexalith.Platform.Agents.Host.Tests.csproj")
        results = Path("/tmp/results")
        debug_cmd = verify.suite_command(project, "FullyQualifiedName~ClassA|FullyQualifiedName~ClassB", results, "Debug")
        self.assertEqual(debug_cmd[:4], ["dotnet", "test", "--project", str(project)])
        self.assertNotIn("--no-build", debug_cmd)
        self.assertIn("-p:VersionSuffix=ext-host-1", debug_cmd)
        self.assertIn("--", debug_cmd)
        mtp_args = debug_cmd[debug_cmd.index("--") + 1:]
        self.assertEqual(mtp_args, [
            "--filter-class", "*ClassA*",
            "--filter-class", "*ClassB*",
            "--results-directory", str(results),
            "--report-xunit-trx",
            "--report-xunit-trx-filename", "results.trx",
        ])

        prebuilt_cmd = verify.suite_command(project, "FullyQualifiedName~ClassA", results, "Debug", prebuilt=True)
        self.assertIn("--no-build", prebuilt_cmd)

        release_cmd = verify.suite_command(project, "FullyQualifiedName~ClassA", results, "Release", prebuilt=False)
        self.assertNotIn("--no-build", release_cmd)
        self.assertNotIn("-p:VersionSuffix=ext-host-1", release_cmd)
        self.assertIn("-p:UseHexalithProjectReferences=false", release_cmd)
        self.assertIn("-p:UseNuGetDeps=true", release_cmd)

    def test_failed_build_preserves_project_command_and_diagnostics(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            logs = root / "artifacts"
            def fail(command, **kwargs):
                kwargs["stdout"].write("Example compiler diagnostic CS0001")
                raise subprocess.CalledProcessError(1, command)
            with patch.object(verify.subprocess, "run", side_effect=fail), self.assertRaisesRegex(
                    ValueError, "Hexalith.Platform.Custody.Tests.csproj preparation failed"):
                verify.component_inputs(root, "Debug", logs)
            log_directory = logs / "Hexalith.Platform.Custody.Tests"
            self.assertIn("CS0001", (log_directory / "build.log").read_text())
            self.assertEqual(["dotnet", "build"], json.loads((log_directory / "build-command.json").read_text())[:2])

    def test_joint_route_requires_exact_supplied_raw_profile_before_any_cohort_contact(self):
        import hashlib
        platform=Path(__file__).resolve().parents[2]
        sys.path.insert(0,str(platform / "eng/ext-secrets-1"))
        with tempfile.TemporaryDirectory() as temp:
            directory=Path(temp);profile=directory/'profile.json';profile.write_bytes(b'{ "fixture" : true }\n')
            joint=directory/'joint.json';joint.write_text(json.dumps({'binding':{'profileSha256':hashlib.sha256(profile.read_bytes()).hexdigest()}}))
            with patch.dict(os.environ,{'PLATFORM_JOINT_COHORT_CONFIGURATION':str(joint)}), patch('joint_live_phase_runner.run_installed_cohort',return_value={'cohortPassed':True}) as cohort:
                for invalid in (None,str(directory/'missing'),str(directory/'bad')):
                    (directory/'bad').write_text('{')
                    self.assertEqual(1,verify.verify(platform,directory/'artifacts',invalid))
                cohort.assert_not_called()
                self.assertEqual(0,verify.verify(platform,directory/'artifacts',str(profile)))
                self.assertEqual(1,cohort.call_count)
                profile.write_text('{"fixture":true}')
                self.assertEqual(1,verify.verify(platform,directory/'artifacts',str(profile)))
                self.assertEqual(1,cohort.call_count)

    def test_release_configuration_reaches_both_real_full_probe_compile_commands(self):
        platform = Path(__file__).resolve().parents[2]
        script = platform / "eng/verify-agents-host.sh"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            commands = root / "bin"
            commands.mkdir()
            captured = root / "dotnet-commands.jsonl"
            # Bypass only prerequisite Python checks. The real shell -> verify_full -> run_suites ->
            # run_suite call chain executes, with only dotnet itself replaced at the process boundary.
            python = commands / "python3"
            python.write_text('#!/bin/sh\ncase "$1" in *verify-platform-pins.py|-m) exit 0 ;; esac\nexec "$REAL_PYTHON" "$@"\n')
            dotnet = commands / "dotnet"
            dotnet.write_text('#!/usr/bin/env python3\nimport json, os, sys\n'
                              'with open(os.environ["CAPTURED_DOTNET"], "a") as output:\n'
                              ' output.write(json.dumps(sys.argv[1:]) + "\\n")\n'
                              'sys.exit(17)\n')
            python.chmod(stat.S_IRWXU)
            dotnet.chmod(stat.S_IRWXU)
            env = os.environ | {"PATH": str(commands) + os.pathsep + os.environ["PATH"],
                                "REAL_PYTHON": sys.executable, "CAPTURED_DOTNET": str(captured)}
            for configuration in ["Debug", "Release"]:
                captured.unlink(missing_ok=True)
                options = [] if configuration == "Debug" else ["--configuration", configuration]
                artifacts = root / configuration
                result = subprocess.run(["bash", script, "--mode", "Full", *options, "--artifacts-path", artifacts],
                                        env=env, capture_output=True, text=True)
                self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                self.assertIn(verify.REFUSAL, result.stderr)
                executed = [json.loads(line) for line in captured.read_text().splitlines()]
                self.assertEqual(len(executed), 3)
                self.assertEqual({Path(command[command.index("--project") + 1]).stem for command in executed},
                                 {"Hexalith.Platform.Custody.Tests", "Hexalith.EventStore.Server.Tests", "Hexalith.Platform.Agents.Host.Tests"})
                for command in executed:
                    self.assertEqual(command[command.index("--configuration") + 1], configuration)
                    self.assertIn("-p:UseHexalithProjectReferences=" + ("false" if configuration == "Release" else "true"), command)
                    self.assertIn("-p:UseNuGetDeps=" + ("true" if configuration == "Release" else "false"), command)
                recorded = json.loads((artifacts / "evidence/blocked.json").read_text())["suites"]
                self.assertEqual(recorded["configuration"], configuration)
                self.assertEqual(recorded["dependencyMode"], "public-packages" if configuration == "Release" else "source-projects")
                for lane in ["custody", "guard", "agents-host"]:
                    evidence = json.loads((artifacts / lane / "command.json").read_text())
                    self.assertEqual(evidence["configuration"], configuration)
                    self.assertIn(evidence["command"], [["dotnet", *command] for command in executed])
                agents_host_command = json.loads((artifacts / "agents-host" / "command.json").read_text())["command"]
                self.assertIn("*AgentsComposedHostQualificationTests*", agents_host_command)
                self.assertIn("*AgentsAuditQueryCallerAuthorityTests*", agents_host_command)

    def test_non_object_and_pending_are_binding_gaps(self):
        with tempfile.TemporaryDirectory() as temp:
            array = Path(temp) / "array.json"
            array.write_text("[1]")
            self.assertEqual(list(verify.BINDING_GAPS), verify.binding_gaps(array))
            pending = Path(temp) / "pending.json"
            pending.write_text(json.dumps({
                "partiesBinding": "pending",
                "conversationsBinding": "PENDING",
                "protectionEngine": "ref:engine",
                "protectionObserver": " pending ",
            }))
            gaps = verify.binding_gaps(pending)
            self.assertEqual(["partiesBinding", "conversationsBinding", "protectionObserver"], gaps)

    def test_blocked_evidence_records_zero_effects_and_binding_gaps(self):
        with tempfile.TemporaryDirectory() as temp:
            artifacts = Path(temp) / "artifacts"

            def succeed(command, cwd, text, capture_output, timeout):
                results = Path(command[command.index("--results-directory") + 1])
                write_trx(results, "GovernanceScopeGuardTests.AclFence")
                return subprocess.CompletedProcess(command, 0, stdout="passed", stderr="")

            with patch.object(verify.subprocess, "run", side_effect=succeed):
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(Path(__file__).resolve().parents[2], artifacts, None)
            self.assertEqual(1, code)
            self.assertIn(verify.REFUSAL, stderr.getvalue())
            blocked = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertTrue(blocked["blocked"])
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(0, blocked["liveEffects"])
            self.assertEqual(list(verify.BINDING_GAPS), blocked["gap"])
            self.assertFalse(blocked["dependencyAvailable"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), blocked["missingRuntimeInputs"])
            self.assertFalse(blocked["componentQualification"])
            lost = json.loads((artifacts / "evidence" / "lost-ack.json").read_text())
            self.assertEqual(0, lost["effects"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), lost["missingRuntimeInputs"])
            self.assertFalse(lost["componentQualification"])
            for name in ("acl", "isolation", "outage", "restart", "restore"):
                document = json.loads((artifacts / "evidence" / f"{name}.json").read_text())
                self.assertEqual(0, document["effects"])
                self.assertEqual(list(verify.BINDING_GAPS), document["gap"])

    def test_timeout_bad_trx_old_trx_and_empty_suite_still_refuse(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            results = root / "results"
            results.mkdir()
            (results / "results.trx").write_text(TRX.format(name="OldTest"))

            def write_new(command, cwd, text, capture_output, timeout):
                write_trx(results, "NewTest")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with patch.object(verify.subprocess, "run", side_effect=write_new):
                code, names = verify.run_suite(root, root / "tests.csproj", "FullyQualifiedName~New", results, "suite.log")
            self.assertEqual(0, code)
            self.assertEqual(["NewTest"], [item["name"] for item in names])

            def invalid(command, cwd, text, capture_output, timeout):
                (results / "results.trx").write_text("<not-xml")
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with patch.object(verify.subprocess, "run", side_effect=invalid):
                code, names = verify.run_suite(root, root / "tests.csproj", "FullyQualifiedName~New", results, "suite.log")
            self.assertEqual(1, code)
            self.assertEqual([], names)

            def empty(command, cwd, text, capture_output, timeout):
                return subprocess.CompletedProcess(command, 0, stdout="", stderr="")

            with patch.object(verify.subprocess, "run", side_effect=empty):
                code, names = verify.run_suite(root, root / "tests.csproj", "FullyQualifiedName~New", results, "suite.log")
            self.assertEqual(1, code)
            self.assertEqual([], names)

            def expire(command, cwd, text, capture_output, timeout):
                raise subprocess.TimeoutExpired(command, timeout)

            with patch.object(verify.subprocess, "run", side_effect=expire):
                code, names = verify.run_suite(root, root / "tests.csproj", "FullyQualifiedName~New", results, "suite.log")
            self.assertEqual(1, code)
            self.assertEqual([], names)

            artifacts = root / "artifacts"
            with patch.object(verify, "run_suite", return_value=(1, [])):
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(Path(__file__).resolve().parents[2], artifacts, None)
            self.assertEqual(1, code)
            self.assertIn("ERROR: " + verify.REFUSAL, stderr.getvalue())
            blocked = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(list(verify.BINDING_GAPS), blocked["gap"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), blocked["missingRuntimeInputs"])

    def test_run_suite_turns_missing_or_unexecutable_dotnet_into_clean_failure(self):
        cases = (
            ("missing-errno", FileNotFoundError(2, "No such file or directory", "dotnet"), "FileNotFoundError", "No such file or directory"),
            ("missing-message", FileNotFoundError("dotnet executable not found"), "FileNotFoundError", "dotnet executable not found"),
            ("permission-denied", PermissionError(13, "Permission denied", "dotnet"), "PermissionError", "Permission denied"),
        )
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for label, error, expected_type, expected_detail in cases:
                with self.subTest(case=label):
                    results = root / label
                    with patch.object(verify.subprocess, "run", side_effect=error):
                        code, names = verify.run_suite(root, root / "tests.csproj", "FullyQualifiedName~New", results, "suite.log")
                    self.assertEqual(1, code)
                    self.assertEqual([], names)
                    log_text = (results / "suite.log").read_text()
                    self.assertIn("Failed to execute dotnet:", log_text)
                    self.assertIn(expected_type, log_text)
                    self.assertIn(expected_detail, log_text)
                    self.assertNotIn("Traceback (most recent call last):", log_text)

    def test_missing_dotnet_in_main_and_cli_emits_refusal_without_traceback(self):
        platform = Path(__file__).resolve().parents[2]
        verifier = platform / "eng/ext-host-1/verify_full.py"
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            in_process_artifacts = root / "in-process"
            stderr = StringIO()
            stdout = StringIO()
            with patch.object(verify.sys, "argv", ["verify_full.py", "--artifacts-path", str(in_process_artifacts), "--root", str(platform)]), \
                    patch.object(verify.subprocess, "run", side_effect=FileNotFoundError(2, "No such file or directory", "dotnet")), \
                    patch.object(verify.sys, "stderr", stderr), \
                    patch.object(verify.sys, "stdout", stdout):
                code = verify.main()
            self.assertEqual(1, code)
            self.assertIn("ERROR: EXT-HOST-1 evidence suites failed.", stderr.getvalue())
            self.assertIn("ERROR: " + verify.REFUSAL, stderr.getvalue())
            self.assertNotIn("Traceback (most recent call last):", stderr.getvalue())
            self.assertNotIn("Traceback (most recent call last):", stdout.getvalue())
            blocked = json.loads((in_process_artifacts / "evidence" / "blocked.json").read_text())
            self.assertTrue(blocked["blocked"])
            self.assertEqual("DependencyNotAvailable", blocked["code"])
            self.assertEqual("EXT-HOST-1", blocked["dependency"])
            self.assertFalse(blocked["dependencyAvailable"])
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(0, blocked["liveEffects"])
            self.assertEqual(1, blocked["suites"]["custodyExitCode"])
            self.assertEqual(1, blocked["suites"]["guardExitCode"])
            self.assertEqual(1, blocked["suites"]["agentsHostExitCode"])
            for lane, log_name in (("custody", "custody.log"), ("guard", "guard.log"), ("agents-host", "agents-host.log")):
                log_text = (in_process_artifacts / lane / log_name).read_text()
                self.assertIn("Failed to execute dotnet: FileNotFoundError:", log_text)

            empty_bin = root / "empty-bin"
            empty_bin.mkdir()
            cli_artifacts = root / "cli"
            env = {key: value for key, value in os.environ.items() if key != "PLATFORM_JOINT_COHORT_CONFIGURATION"}
            env["PATH"] = str(empty_bin)
            completed = subprocess.run(
                [sys.executable, str(verifier), "--artifacts-path", str(cli_artifacts), "--root", str(platform)],
                env=env, capture_output=True, text=True)
            self.assertEqual(1, completed.returncode)
            self.assertIn("ERROR: EXT-HOST-1 evidence suites failed.", completed.stderr)
            self.assertIn("ERROR: " + verify.REFUSAL, completed.stderr)
            self.assertNotIn("Traceback (most recent call last):", completed.stdout)
            self.assertNotIn("Traceback (most recent call last):", completed.stderr)
            cli_blocked = json.loads((cli_artifacts / "evidence" / "blocked.json").read_text())
            self.assertTrue(cli_blocked["blocked"])
            self.assertEqual("DependencyNotAvailable", cli_blocked["code"])
            self.assertEqual("EXT-HOST-1", cli_blocked["dependency"])
            self.assertFalse(cli_blocked["dependencyAvailable"])
            self.assertEqual(0, cli_blocked["effects"])
            self.assertEqual(0, cli_blocked["liveEffects"])
            for lane, log_name in (("custody", "custody.log"), ("guard", "guard.log"), ("agents-host", "agents-host.log")):
                log_text = (cli_artifacts / lane / log_name).read_text()
                self.assertIn("Failed to execute dotnet: FileNotFoundError:", log_text)

    @unittest.skipUnless(shutil.which("git"), "Requires git to initialize fixture repository")
    def test_missing_dotnet_with_complete_profile_refuses_without_traceback(self):
        platform = Path(__file__).resolve().parents[2]
        verifier = platform / "eng/ext-host-1/verify_full.py"
        git_path = shutil.which("git")
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            fixture_root = base / "platform"
            subprocess.run([git_path, "init", "-q", str(fixture_root)], check=True)
            subprocess.run(
                [git_path, "-C", str(fixture_root), "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                 "commit", "--allow-empty", "-qm", "test: fixture"],
                check=True)
            for project in verify.suite_projects(fixture_root):
                project.parent.mkdir(parents=True, exist_ok=True)
                project.write_text("<Project />")
            profile = write_profile(base, complete_profile())
            git_only_bin = base / "git-only-bin"
            git_only_bin.mkdir()
            (git_only_bin / "git").symlink_to(git_path)
            artifacts = base / "artifacts"
            env = {key: value for key, value in os.environ.items() if key != "PLATFORM_JOINT_COHORT_CONFIGURATION"}
            env["PATH"] = str(git_only_bin)

            first = subprocess.run(
                [sys.executable, str(verifier), "--artifacts-path", str(artifacts), "--root", str(fixture_root), "--profile", str(profile)],
                env=env, capture_output=True, text=True)
            self.assertEqual(1, first.returncode)
            self.assertIn("ERROR: EXT-HOST-1 component inputs could not be verified:", first.stderr)
            self.assertNotIn("Traceback (most recent call last):", first.stdout)
            self.assertNotIn("Traceback (most recent call last):", first.stderr)
            blocked = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertTrue(blocked["blocked"])
            self.assertEqual("DependencyNotAvailable", blocked["code"])
            self.assertEqual("EXT-HOST-1", blocked["dependency"])
            self.assertFalse(blocked["dependencyAvailable"])
            self.assertFalse(blocked["componentQualification"])
            self.assertEqual(["componentInputsUnavailable"], blocked["coverageGaps"])
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(0, blocked["liveEffects"])
            build_log = (artifacts / "Hexalith.Platform.Custody.Tests" / "build.log").read_text()
            self.assertIn("Failed to execute dotnet: FileNotFoundError:", build_log)
            attempt_bytes = (artifacts / verify.ATTEMPT_NAME).read_bytes()
            self.assertEqual(1, json.loads(attempt_bytes)["exitCode"])

            replay = subprocess.run(
                [sys.executable, str(verifier), "--artifacts-path", str(artifacts), "--root", str(fixture_root), "--profile", str(profile)],
                env=env, capture_output=True, text=True)
            self.assertEqual(1, replay.returncode)
            self.assertIn("ERROR: EXT-HOST-1 component inputs could not be verified:", replay.stderr)
            self.assertNotIn("Traceback (most recent call last):", replay.stdout)
            self.assertNotIn("Traceback (most recent call last):", replay.stderr)
            self.assertEqual(attempt_bytes, (artifacts / verify.ATTEMPT_NAME).read_bytes())


def complete_profile():
    profile = prepare.default_profile()
    profile["integrationDate"] = "2028-02-29"  # Explicit fixture date; no production default is inferred.
    for key in prepare.REFERENCE_KEYS:
        profile[key] = "ref-" + key
    profile["replicaCount"] = 1
    return profile


def write_profile(directory, profile, name="agents-deployment-profile.json"):
    path = Path(directory) / name
    path.write_bytes(prepare.canonical(profile))
    return path


def passed_names():
    names = []
    for name in verify.REQUIRED_CELLS:
        if name == "RoutingUsesAuthenticatedOriginAndRetainedReceiptDigest":
            shown = ("Hexalith.Platform.Custody.Tests.PlatformSecurityDenialRecorderTests."
                     + name + "(kind: denial, routing: tenant)")
        else:
            shown = "Hexalith.Platform.Custody.Tests.Cell." + name
        names.append({"name": shown, "outcome": "Passed"})
    names.append({"name": "Hexalith.Platform.Custody.Tests.Keyword.AclFence", "outcome": "Passed"})
    names.append({"name": "Hexalith.Platform.Custody.Tests.RecoverSomething", "outcome": "Passed"})
    return names


def passed_suite(root, project, test_filter, results, log_name, configuration="Debug"):
    return 0, passed_names()


class QualificationMatrixTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.platform = Path(temporary.name)
        inputs = patch.object(verify, "component_inputs", return_value="a" * 64)
        self.inputs = inputs.start()
        self.addCleanup(inputs.stop)
        subprocess.run(["git", "init", "-q", self.platform], check=True)
        subprocess.run(["git", "-C", self.platform, "-c", "user.name=Component fixture",
                        "-c", "user.email=component@example.invalid", "commit", "--allow-empty", "-qm", "test: component fixture"],
                       check=True)

    def test_component_attempt_identity_cannot_reuse_debug_evidence_for_release(self):
        profile = complete_profile()
        head = "a" * 40
        self.assertNotEqual(verify.attempt_key(head, profile, "Debug", "a" * 64), verify.attempt_key(head, profile, "Release", "a" * 64))
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            selected = write_profile(root, profile)
            artifacts = root / "attempt"
            with patch.object(verify, "git_head", return_value=head), \
                    patch.object(verify, "run_suite", side_effect=passed_suite) as started:
                self.assertEqual(verify.verify(root, artifacts, selected), 1)
                self.assertEqual(started.call_count, 3)
                recorded = {path.relative_to(artifacts): path.read_bytes() for path in artifacts.rglob("*") if path.is_file()}
                self.assertEqual(verify.verify(root, artifacts, selected, "Release"), 1)
                self.assertEqual(started.call_count, 3)
                self.assertEqual(recorded, {path.relative_to(artifacts): path.read_bytes() for path in artifacts.rglob("*") if path.is_file()})
                release_artifacts = root / "release-attempt"
                self.assertEqual(verify.verify(root, release_artifacts, selected, "Release"), 1)
                self.assertTrue(all(call.args[-1] == "Release" for call in started.call_args_list[-3:]))
            attempt = json.loads((release_artifacts / verify.ATTEMPT_NAME).read_text())
            self.assertEqual(attempt["configuration"], "Release")
            self.assertEqual(attempt["dependencyMode"], "public-packages")
            self.assertEqual(attempt["attemptKey"], verify.attempt_key(head, profile, "Release", "a" * 64))

    def test_source_drift_cannot_reuse_or_replace_the_first_component_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            artifacts = Path(temp) / "attempt"
            with patch.object(verify, "run_suite", side_effect=passed_suite) as suites:
                self.assertEqual(1, verify.verify(self.platform, artifacts, profile))
                first = {p: p.read_bytes() for p in artifacts.rglob("*") if p.is_file()}
                self.inputs.return_value = "b" * 64
                with patch.object(verify.sys, "stderr", new_callable=StringIO) as errors:
                    self.assertEqual(1, verify.verify(self.platform, artifacts, profile))
                self.assertIn("keeps the first complete attempt", errors.getvalue())
                self.assertEqual(suites.call_count, 3)
                self.assertEqual(first, {p: p.read_bytes() for p in artifacts.rglob("*") if p.is_file()})

    def test_unavailable_input_preserves_an_unqualified_first_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            artifacts = Path(temp) / "attempt"
            self.inputs.side_effect = PermissionError("unreadable suite input")
            with patch.object(verify, "run_suite") as suites:
                self.assertEqual(1, verify.verify(self.platform, artifacts, profile))
                first = (artifacts / verify.ATTEMPT_NAME).read_bytes()
                self.assertFalse(json.loads(first)["componentQualification"])
                self.inputs.side_effect = None
                self.assertEqual(1, verify.verify(self.platform, artifacts, profile))
                self.assertEqual(first, (artifacts / verify.ATTEMPT_NAME).read_bytes())
                suites.assert_not_called()

    def test_source_drift_during_suites_records_unqualified_first_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            artifacts = Path(temp) / "attempt"
            self.inputs.side_effect = ["a" * 64, "b" * 64]
            with patch.object(verify, "run_suite", side_effect=passed_suite):
                self.assertEqual(1, verify.verify(self.platform, artifacts, profile))
            evidence = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertFalse(evidence["componentQualification"])
            self.assertIn("componentInputsChanged", evidence["coverageGaps"])
            attempt = json.loads((artifacts / verify.ATTEMPT_NAME).read_text())
            self.assertFalse(attempt["componentQualification"])

    def test_profile_absent_refuses_when_every_required_cell_passed(self):
        with tempfile.TemporaryDirectory() as temp:
            artifacts = Path(temp) / "artifacts"

            def every_cell(root, project, test_filter, results, log_name, configuration="Debug"):
                return 0, [{"name": name, "outcome": "Passed"} for name in verify.REQUIRED_CELLS]

            with patch.object(verify, "run_suite", side_effect=every_cell) as started:
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(self.platform, artifacts, None)
            self.assertEqual(1, code)
            self.assertEqual(3, started.call_count)
            self.assertIn(verify.REFUSAL, stderr.getvalue())
            blocked = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(0, blocked["liveEffects"])
            self.assertFalse(blocked["dependencyAvailable"])
            self.assertFalse(blocked["productionEngineRegistered"])
            self.assertFalse(blocked["componentQualification"])
            self.assertEqual(list(verify.BINDING_GAPS), blocked["gap"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), blocked["missingRuntimeInputs"])

    def test_bad_profiles_refuse_before_suites_and_keep_prior_digest(self):
        secret = prepare.FORBIDDEN[2]
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            pending = complete_profile()
            pending["partiesBinding"] = "pending"
            incomplete = prepare.default_profile()
            secret_profile = complete_profile()
            secret_profile["replay"] = secret
            cases = {
                "pending": write_profile(root, pending, "pending.json"),
                "incomplete": write_profile(root, incomplete, "incomplete.json"),
                "non-object": root / "array.json",
                "secret": write_profile(root, secret_profile, "secret.json"),
            }
            cases["non-object"].write_text("[1]")
            for label, path in cases.items():
                with self.subTest(label=label):
                    artifacts = root / label
                    evidence = artifacts / "evidence"
                    evidence.mkdir(parents=True)
                    (evidence / "marker.json").write_text('{"keep":true}\n')
                    with patch.object(verify, "run_suite") as started:
                        stderr = StringIO()
                        with patch.object(verify.sys, "stderr", stderr):
                            code = verify.verify(self.platform, artifacts, path)
                    self.assertEqual(1, code)
                    started.assert_not_called()
                    text = stderr.getvalue()
                    self.assertIn(verify.REFUSAL, text)
                    self.assertNotIn(secret, text)
                    tree = "\n".join(path.read_text(errors="ignore") for path in evidence.rglob("*") if path.is_file())
                    self.assertNotIn(secret, tree)
                    blocked = json.loads((evidence / "blocked.json").read_text())
                    self.assertEqual(0, blocked["effects"])
                    self.assertEqual(0, blocked["liveEffects"])
                    self.assertFalse(blocked["dependencyAvailable"])
                    self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), blocked["missingRuntimeInputs"])
                    self.assertFalse((artifacts / verify.ATTEMPT_NAME).exists())
            evidence = root / "pending" / "evidence"
            prior = next(path for path in (evidence / "prior").iterdir() if path.is_dir())
            self.assertEqual(64, len(prior.name))
            self.assertEqual('{"keep":true}\n', (prior / "marker.json").read_text())
            (prior / "marker.json").write_text("SENTINEL")
            for child in list(evidence.iterdir()):
                if child.name != "prior" and child.is_file():
                    child.unlink()
            (evidence / "marker.json").write_text('{"keep":true}\n')
            with patch.object(verify, "run_suite") as started:
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(self.platform, root / "pending", cases["pending"])
            self.assertEqual(1, code)
            started.assert_not_called()
            self.assertIn(verify.REFUSAL, stderr.getvalue())
            self.assertEqual("SENTINEL", (prior / "marker.json").read_text())

    def test_complete_profile_records_required_cells_without_live_flags(self):
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            artifacts = Path(temp) / "artifacts"
            with patch.object(verify, "run_suite", side_effect=passed_suite) as started:
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(self.platform, artifacts, profile)
                self.assertEqual(1, code)
                self.assertIn(verify.REFUSAL, stderr.getvalue())
                self.assertEqual(3, started.call_count)
                blocked_bytes = (artifacts / "evidence" / "blocked.json").read_bytes()
                attempt_bytes = (artifacts / verify.ATTEMPT_NAME).read_bytes()
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    again = verify.verify(self.platform, artifacts, profile)
            self.assertEqual(1, again)
            self.assertEqual("", stderr.getvalue())
            self.assertEqual(3, started.call_count)
            self.assertEqual(blocked_bytes, (artifacts / "evidence" / "blocked.json").read_bytes())
            self.assertEqual(attempt_bytes, (artifacts / verify.ATTEMPT_NAME).read_bytes())
            blocked = json.loads(blocked_bytes)
            self.assertTrue(blocked["blocked"])
            self.assertEqual("DependencyNotAvailable", blocked["code"])
            self.assertTrue(blocked["componentQualification"])
            self.assertFalse(blocked["dependencyAvailable"])
            self.assertFalse(blocked["productionEngineRegistered"])
            self.assertEqual(0, blocked["effects"])
            self.assertEqual(0, blocked["liveEffects"])
            self.assertEqual([], blocked["coverageGaps"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), blocked["missingRuntimeInputs"])
            self.assertEqual(
                [{"name": name, "outcome": "Passed"} for name in verify.REQUIRED_CELLS],
                blocked["requiredCells"])
            acl = json.loads((artifacts / "evidence" / "acl.json").read_text())
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), acl["missingRuntimeInputs"])
            self.assertTrue(acl["componentQualification"])
            self.assertEqual(0, acl["effects"])
            lost = json.loads((artifacts / "evidence" / "lost-ack.json").read_text())
            self.assertEqual("lost-ack", lost["category"])
            self.assertTrue(lost["componentQualification"])
            self.assertEqual(set(verify.LOST_ACK_CELLS), {item["name"].split("(", 1)[0].rsplit(".", 1)[-1] for item in lost["matchedTests"]})
            self.assertFalse(any("RecoverSomething" in item["name"] or "AclFence" in item["name"] for item in lost["matchedTests"]))
            attempt = json.loads(attempt_bytes)
            self.assertEqual(1, attempt["exitCode"])
            self.assertFalse(attempt["dependencyAvailable"])
            self.assertEqual(0, attempt["effects"])
            self.assertEqual(0, attempt["liveEffects"])
            self.assertEqual(list(verify.MISSING_RUNTIME_INPUTS), attempt["missingRuntimeInputs"])
            self.assertNotIn("signature", attempt)
            self.assertEqual(verify.evidence_digest(artifacts / "evidence"), attempt["evidenceDigest"])
            acl_methods = {item["name"].split("(", 1)[0].rsplit(".", 1)[-1] for item in acl["matchedTests"]}
            self.assertTrue(acl_methods <= set(verify.REQUIRED_CELLS))
            self.assertNotIn("AclFence", acl_methods)
            self.assertFalse(any("RecoverSomething" in item["name"] or "AclFence" in item["name"] for item in acl["matchedTests"]))
            blocked_path = artifacts / "evidence" / "blocked.json"
            blocked_path.write_bytes(blocked_path.read_bytes() + b" ")
            stderr = StringIO()
            with patch.object(verify.sys, "stderr", stderr):
                tampered = verify.verify(self.platform, artifacts, profile)
            self.assertEqual(1, tampered)
            self.assertIn("evidence digest", stderr.getvalue())
            self.assertEqual(3, started.call_count)
            self.assertEqual(attempt_bytes, (artifacts / verify.ATTEMPT_NAME).read_bytes())

    def test_missing_cell_or_suite_names_gap_and_keeps_prior_evidence(self):
        platform = self.platform
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            omitted = "LostRecorderAcknowledgementRecoversExactSourceBeforeSpoolAck"

            def unnamed(root, project, test_filter, results, log_name, configuration="Debug"):
                names = [item for item in passed_names() if omitted not in item["name"]]
                names.append({"name": "Hexalith.Platform.Custody.Tests.Cell." + omitted + "Extra", "outcome": "Passed"})
                return 0, names

            artifacts = Path(temp) / "unnamed"
            evidence = artifacts / "evidence"
            evidence.mkdir(parents=True)
            (evidence / "marker.json").write_text('{"keep":true}\n')
            with patch.object(verify, "run_suite", side_effect=unnamed) as started:
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(platform, artifacts, profile)
                self.assertEqual(1, code)
                self.assertNotIn(verify.REFUSAL, stderr.getvalue())
                self.assertEqual(3, started.call_count)
                blocked = json.loads((evidence / "blocked.json").read_text())
                self.assertEqual([omitted], blocked["coverageGaps"])
                self.assertEqual(0, blocked["effects"])
                self.assertEqual(0, blocked["liveEffects"])
                self.assertFalse(blocked["dependencyAvailable"])
                self.assertFalse(blocked["componentQualification"])
                prior = next(path for path in (evidence / "prior").iterdir() if path.is_dir())
                self.assertEqual('{"keep":true}\n', (prior / "marker.json").read_text())
                (prior / "marker.json").write_text("SENTINEL")
                blocked_bytes = (evidence / "blocked.json").read_bytes()
                attempt_bytes = (artifacts / verify.ATTEMPT_NAME).read_bytes()
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    again = verify.verify(platform, artifacts, profile)
            self.assertEqual(1, again)
            self.assertEqual("", stderr.getvalue())
            self.assertEqual(3, started.call_count)
            self.assertEqual("SENTINEL", (prior / "marker.json").read_text())
            self.assertEqual(blocked_bytes, (evidence / "blocked.json").read_bytes())
            self.assertEqual(attempt_bytes, (artifacts / verify.ATTEMPT_NAME).read_bytes())

            def failed(root, project, test_filter, results, log_name, configuration="Debug"):
                names = passed_names()
                names[0] = {"name": names[0]["name"], "outcome": "Failed"}
                return 0, names

            failed_artifacts = Path(temp) / "failed"
            with patch.object(verify, "run_suite", side_effect=failed):
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(platform, failed_artifacts, profile)
            self.assertNotIn(verify.REFUSAL, stderr.getvalue())
            failed_blocked = json.loads((failed_artifacts / "evidence" / "blocked.json").read_text())
            self.assertEqual(1, code)
            self.assertEqual(["RoutingUsesAuthenticatedOriginAndRetainedReceiptDigest"], failed_blocked["coverageGaps"])
            self.assertEqual(0, failed_blocked["effects"])
            attempt_path = failed_artifacts / verify.ATTEMPT_NAME
            flipped = json.loads(attempt_path.read_text())
            self.assertEqual(1, flipped["exitCode"])
            flipped["exitCode"] = 0
            attempt_path.write_bytes(verify.canonical(flipped))
            with patch.object(verify, "run_suite", side_effect=failed) as replayed:
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(platform, failed_artifacts, profile)
            self.assertEqual(1, code)
            self.assertIn("component attempt cannot pass", stderr.getvalue())
            self.assertEqual(0, replayed.call_count)

            def mixed(root, project, test_filter, results, log_name, configuration="Debug"):
                method = "ExactLookupDoesNotMutateAndRequiresCurrentPrivateAuthority"
                names = passed_names()
                names.append({"name": "Hexalith.Platform.Custody.Tests.Cell." + method, "outcome": "Failed"})
                return 0, names

            mixed_artifacts = Path(temp) / "mixed"
            with patch.object(verify, "run_suite", side_effect=mixed):
                code = verify.verify(platform, mixed_artifacts, profile)
            mixed_blocked = json.loads((mixed_artifacts / "evidence" / "blocked.json").read_text())
            self.assertEqual(1, code)
            self.assertFalse(mixed_blocked["componentQualification"])
            self.assertIn("ExactLookupDoesNotMutateAndRequiresCurrentPrivateAuthority", mixed_blocked["coverageGaps"])

            def empty(root, project, test_filter, results, log_name, configuration="Debug"):
                return 1, []

            suite_artifacts = Path(temp) / "suite"
            suite_evidence = suite_artifacts / "evidence"
            suite_evidence.mkdir(parents=True)
            (suite_evidence / "marker.json").write_text('{"keep":true}\n')
            with patch.object(verify, "run_suite", side_effect=empty):
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(platform, suite_artifacts, profile)
            self.assertNotIn(verify.REFUSAL, stderr.getvalue())
            self.assertIn("evidence suites failed", stderr.getvalue())
            suite_blocked = json.loads((suite_evidence / "blocked.json").read_text())
            self.assertEqual(1, code)
            self.assertEqual(list(verify.REQUIRED_CELLS), suite_blocked["coverageGaps"])
            self.assertEqual(0, suite_blocked["effects"])
            self.assertEqual(0, suite_blocked["liveEffects"])
            self.assertEqual('{"keep":true}\n', next((suite_evidence / "prior").iterdir()).joinpath("marker.json").read_text())

    def test_other_complete_target_keeps_the_first_attempt(self):
        with tempfile.TemporaryDirectory() as temp:
            first = write_profile(temp, complete_profile(), "first.json")
            other_body = complete_profile()
            other_body["failureModel"] = "ref-failureModel-other"
            other = write_profile(temp, other_body, "other.json")
            artifacts = Path(temp) / "artifacts"
            platform = self.platform
            with patch.object(verify, "run_suite", side_effect=passed_suite) as started:
                self.assertEqual(1, verify.verify(platform, artifacts, first))
                snapshot = {
                    path.relative_to(artifacts).as_posix(): path.read_bytes()
                    for path in artifacts.rglob("*") if path.is_file()
                }
                stderr = StringIO()
                with patch.object(verify.sys, "stderr", stderr):
                    code = verify.verify(platform, artifacts, other)
            self.assertEqual(1, code)
            self.assertIn("keeps the first complete attempt", stderr.getvalue())
            self.assertNotIn(verify.REFUSAL, stderr.getvalue())
            self.assertEqual(3, started.call_count)
            current = {
                path.relative_to(artifacts).as_posix(): path.read_bytes()
                for path in artifacts.rglob("*") if path.is_file()
            }
            self.assertEqual(snapshot, current)
            attempt = json.loads((artifacts / verify.ATTEMPT_NAME).read_text())
            self.assertEqual(1, attempt["exitCode"])
            self.assertFalse(attempt["dependencyAvailable"])
            pending_body = complete_profile()
            pending_body["partiesBinding"] = "pending"
            pending = write_profile(temp, pending_body, "pending.json")
            with patch.object(verify, "run_suite", side_effect=passed_suite) as replay:
                with patch.object(verify, "git_head", return_value="b" * 40):
                    stderr = StringIO()
                    with patch.object(verify.sys, "stderr", stderr):
                        changed_head = verify.verify(platform, artifacts, first)
                self.assertEqual(1, changed_head)
                self.assertIn("keeps the first complete attempt", stderr.getvalue())
                self.assertEqual(0, replay.call_count)
                for label, profile_arg in (("missing", None), ("pending", pending)):
                    with self.subTest(profile=label):
                        code = verify.verify(platform, artifacts, profile_arg)
                        self.assertEqual(1, code)
                        self.assertEqual(0, replay.call_count)
            unchanged = {
                path.relative_to(artifacts).as_posix(): path.read_bytes()
                for path in artifacts.rglob("*") if path.is_file()
            }
            self.assertEqual(snapshot, unchanged)

    def test_parser_rejects_profile_flag_before_pins_and_forwards_a_real_path(self):
        platform = Path(__file__).resolve().parents[2]
        script = platform / "eng" / "verify-agents-host.sh"
        with tempfile.TemporaryDirectory() as temp:
            fake_dir = Path(temp)
            log = fake_dir / "python.log"
            dotnet_log = fake_dir / "dotnet.log"
            (fake_dir / "python3").write_text(
                "#!/bin/sh\n"
                "printf '%s\\n' \"$*\" >> \"$FAKE_PYTHON_LOG\"\n"
                "case \" $* \" in\n"
                "  *verify_full.py*) exit \"${FAKE_VERIFY_CODE:-1}\" ;;\n"
                "esac\n"
                "exit 0\n")
            (fake_dir / "dotnet").write_text("#!/bin/sh\nprintf '%s\\n' \"$*\" >> \"$FAKE_DOTNET_LOG\"\nexit 99\n")
            os.chmod(fake_dir / "python3", stat.S_IRWXU)
            os.chmod(fake_dir / "dotnet", stat.S_IRWXU)
            env = os.environ | {
                "PATH": str(fake_dir) + os.pathsep + os.environ.get("PATH", ""),
                "FAKE_PYTHON_LOG": str(log),
                "FAKE_DOTNET_LOG": str(dotnet_log),
                "FAKE_VERIFY_CODE": "1",
            }
            for args in (["--profile"], ["--profile", ""], ["--not-a-flag"]):
                with self.subTest(args=args):
                    log.unlink(missing_ok=True)
                    dotnet_log.unlink(missing_ok=True)
                    completed = subprocess.run(["bash", str(script), *args], cwd=platform, env=env, capture_output=True, text=True)
                    self.assertEqual(1, completed.returncode)
                    self.assertFalse(log.exists())
                    self.assertFalse(dotnet_log.exists())
                    self.assertNotIn("Building local Platform scaffold", completed.stdout)
            log.write_text("")
            completed = subprocess.run(
                ["bash", str(script), "--mode", "Full", "--artifacts-path", str(fake_dir / "artifacts")],
                cwd=platform, env=env, capture_output=True, text=True)
            self.assertEqual(1, completed.returncode)
            forwarded = log.read_text()
            self.assertIn("verify_full.py", forwarded)
            self.assertNotIn("--profile", forwarded)
            self.assertFalse(dotnet_log.exists())
            log.write_text("")
            profile = fake_dir / "agents-deployment-profile.json"
            profile.write_text("{}\n")
            completed = subprocess.run(
                ["bash", str(script), "--mode", "Full", "--profile", str(profile), "--artifacts-path", str(fake_dir / "out")],
                cwd=platform, env=env, capture_output=True, text=True)
            self.assertEqual(1, completed.returncode)
            forwarded = log.read_text()
            self.assertIn("verify_full.py", forwarded)
            self.assertIn("--profile", forwarded)
            self.assertIn(str(profile), forwarded)
            self.assertFalse(dotnet_log.exists())
            self.assertNotIn("Component qualification passed", completed.stdout)
            env["FAKE_VERIFY_CODE"] = "0"
            log.write_text("")
            completed = subprocess.run(
                ["bash", str(script), "--mode", "Full", "--profile", str(profile), "--artifacts-path", str(fake_dir / "pass")],
                cwd=platform, env=env, capture_output=True, text=True)
            self.assertEqual(0, completed.returncode)
            self.assertIn("OQ-5.4-1 joint owner qualification passed; dependency availability requires register acceptance.", completed.stdout)
            self.assertNotIn("unavailable", completed.stdout)
            self.assertNotIn("Available", completed.stdout)
            self.assertFalse(dotnet_log.exists())
            other = fake_dir / "elsewhere"
            other.mkdir()
            (other / "rel-profile.json").write_text("{}\n")
            log.write_text("")
            env["FAKE_VERIFY_CODE"] = "1"
            completed = subprocess.run(
                ["bash", str(script), "--mode", "Full", "--profile", "rel-profile.json", "--artifacts-path", "rel-artifacts"],
                cwd=other, env=env, capture_output=True, text=True)
            self.assertEqual(1, completed.returncode)
            caller = subprocess.run(["bash", "-c", "pwd"], cwd=other, capture_output=True, text=True, check=True).stdout.strip()
            forwarded = log.read_text()
            self.assertIn(caller + "/rel-profile.json", forwarded)
            self.assertIn(caller + "/rel-artifacts", forwarded)
            self.assertNotIn(str(platform / "rel-profile.json"), forwarded)

    def test_composed_agents_host_cells_are_required_for_component_qualification(self):
        expected_audit_cells = (
            "AclEnrolledAuditQueriesMatchContractsAndRegisteredHostHandlers",
            "AclDirectHumanAuditQueriesBindCallerAuthorityAcrossAllNineQueriesAndFallbackTenantReader",
            "AclDelegatedOwnerAuditQueriesBindOriginatingCallerAcrossAllNineQueriesAndRejectUntrusted",
            "AclUnenrolledGatewayAndNonHumanOriginsDenyAuditQueriesBeforeReads",
            "CrossTenantIsolationAndTamperedDigestDenyAuditQueriesBeforeReads",
            "AclBindingRefusedWorkloadGrantBlocksAuditQueriesBeforeAgentsHandler",
        )
        for cell in expected_audit_cells:
            self.assertIn(cell, verify.AGENTS_HOST_CELLS)
        with tempfile.TemporaryDirectory() as temp:
            profile = write_profile(temp, complete_profile())
            artifacts = Path(temp) / "missing-agents-cell"
            omitted = verify.AGENTS_HOST_CELLS[0]

            def without_one_agents_cell(root, project, test_filter, results, log_name, configuration="Debug"):
                names = [item for item in passed_names() if omitted not in item["name"]]
                return 0, names

            with patch.object(verify, "run_suite", side_effect=without_one_agents_cell):
                code = verify.verify(self.platform, artifacts, profile)
            self.assertEqual(1, code)
            blocked = json.loads((artifacts / "evidence" / "blocked.json").read_text())
            self.assertFalse(blocked["componentQualification"])
            self.assertEqual([omitted], blocked["coverageGaps"])
            self.assertIn("Hexalith.Platform.Agents.Host.Tests", json.loads((artifacts / "evidence" / "acl.json").read_text())["sources"])

    def test_readme_documents_default_full_refusal_and_modes(self):
        platform = Path(__file__).resolve().parents[2]
        readme = (platform / "README.md").read_text(encoding="utf-8")
        heading = "## Verify Agents host contract (clean checkout)"
        start = readme.index(heading)
        next_heading = readme.find("\n## ", start + len(heading))
        section = readme[start:next_heading if next_heading != -1 else len(readme)]
        self.assertNotIn("Release build of the platform AppHost succeeds", section)
        self.assertIn("./eng/verify-agents-host.sh", section)
        self.assertIn("DependencyNotAvailable: EXT-HOST-1", section)
        self.assertIn("--mode Full --profile", section)
        self.assertIn("dependencyAvailable:false", section)
        self.assertIn("--mode LocalScaffold", section)
        self.assertIn("docs/ext-host-1-agents-composition.md", section)
        self.assertTrue((platform / "docs/ext-host-1-agents-composition.md").is_file())


if __name__ == "__main__":
    unittest.main()
