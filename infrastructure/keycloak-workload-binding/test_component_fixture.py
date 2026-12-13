"""Failure injection for owned lifetime and strict executed-test evidence."""
import contextlib
import io
import json
import os
from pathlib import Path
import signal
import stat
import subprocess
import sys
import threading
import time
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from component_fixture import (
    BoundedOutputCapture,
    ChildFailure,
    ComponentFixture,
    DEFAULT_MAX_CAPTURE_BYTES,
    TerminationRequested,
    _drain_stream,
    command,
    sanitize,
    sigterm_scope,
    verify_execution,
)
import verify_component


class ComponentFixtureTests(unittest.TestCase):
    def test_missing_provider_refuses_without_allocating_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(verify_component, "__file__", str(Path(directory) / "verify_component.py")), patch.object(verify_component, "ComponentFixture") as scope:
                with self.assertRaisesRegex(RuntimeError, "Build the provider"):
                    verify_component.run(complete_assembly="unneeded.dll")
                scope.assert_not_called()

    def test_missing_command_is_sanitized(self):
        with patch("component_fixture.subprocess.check_output", side_effect=FileNotFoundError("protected-value")):
            with self.assertRaisesRegex(RuntimeError, "protected arguments and output withheld") as caught:
                command("nonexistent", "protected-value")
            self.assertNotIn("protected-value", str(caught.exception))

    def test_cleanup_command_oserror_still_removes_private_files(self):
        def unavailable(*args):
            raise OSError("protected-value")
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "owned-container-cleanup-unverified"):
            with ComponentFixture("owned", unavailable) as fixture:
                path = fixture.directory
                (path / "secret").write_text("private")
        self.assertFalse(path.exists())

    def evidence(self, directory, fault=None):
        root = ET.Element("assemblies")
        assembly = ET.SubElement(root, "assembly")
        collection = ET.SubElement(assembly, "collection")
        faults = ["none", "credential", "caller", "tenant", "audience", "signature", "scope", "expired", "malformed", "missing-proof", "cancelled"]
        for value in faults:
            ET.SubElement(collection, "test", type="Hexalith.Folders.Server.Tests.EnrolledWorkloadSourceBoundaryTests", method="ActualIssuerAndIndependentSdkGuardEverySourceRequest",
                          name=f'Test(fault: "{value}")', result="Skip" if fault == "skipped" else "Pass")
        if fault != "filtered":
            ET.SubElement(collection, "test", name="other", result="Pass")
        path = Path(directory) / "result.xml"
        if fault == "missing":
            path.unlink(missing_ok=True)
            return path
        if fault == "duplicate": collection[0].set("name", collection[1].get("name"))
        assembly.attrib.update(total=str(len(collection)), passed=str(len(collection)), errors="1" if fault == "errors" else "0", failed="0", skipped="0", **{"not-run": "0"})
        ET.ElementTree(root).write(path)
        return path

    def test_strict_executed_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.evidence(directory)
            output = "Hexalith.Folders.Server.Tests  Total: 12, Errors: 0, Failed: 0, Skipped: 0, Not Run: 0, Time: 1.0s\n"
            self.assertEqual(verify_execution(output, path, "Hexalith.Folders.Server.Tests", True)["securityCases"], 11)
            escaped = ET.parse(path)
            for test in escaped.findall(".//test"):
                test.set("name", test.get("name", "").replace('"', chr(92) + '"'))
            escaped.write(path)
            self.assertEqual(verify_execution(output, path, "Hexalith.Folders.Server.Tests", True)["securityCases"], 11)
            for changed in ("", output + output, output.replace("Total: 12", "Total: 0"), output.replace("Not Run: 0", "Not Run: 1"), output.replace("Skipped: 0", "Skipped: 1")):
                with self.subTest(output=changed), self.assertRaises(RuntimeError):
                    verify_execution(changed, path, "Hexalith.Folders.Server.Tests", True)
            for fault in ("missing", "duplicate", "skipped", "errors"):
                with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                    verify_execution(output, self.evidence(directory, fault), "Hexalith.Folders.Server.Tests", True)

    def test_complete_guard_rejects_matching_focused_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            path = self.evidence(directory, "filtered")
            summary = "Hexalith.Folders.Server.Tests Total: 11, Errors: 0, Failed: 0, Skipped: 0, Not Run: 0\n"
            self.assertEqual(verify_execution(summary, path, "Hexalith.Folders.Server.Tests", False)["total"], 11)
            with self.assertRaisesRegex(RuntimeError, "XML does not prove"):
                verify_execution(summary, path, "Hexalith.Folders.Server.Tests", True)

    def test_xml_requires_counters_and_refuses_assembly_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            summary = "Hexalith.Folders.Server.Tests Total: 12, Errors: 0, Failed: 0, Skipped: 0, Not Run: 0\n"
            for fault in ("errors", "failed", "skipped", "not-run", "error-element", "errors-element"):
                path = self.evidence(directory)
                tree = ET.parse(path)
                assembly = tree.getroot().find("assembly")
                if fault.endswith("element"):
                    if fault == "error-element": ET.SubElement(assembly, "error")
                    else: ET.SubElement(ET.SubElement(assembly, "errors"), "message").text = "failure"
                else:
                    del assembly.attrib[fault]
                tree.write(path)
                with self.subTest(fault=fault), self.assertRaises(RuntimeError):
                    verify_execution(summary, path, "Hexalith.Folders.Server.Tests", True)

    def test_real_blocking_child_is_terminated_before_cleanup(self):
        children = []
        original = subprocess.Popen
        def launch(args, **kwargs):
            child = original([sys.executable, "-c", "import time; time.sleep(60)"], **kwargs)
            children.append(child)
            return child
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as directory:
            assembly = Path(directory) / "Server.dll"
            assembly.touch()
            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "deadline elapsed"):
                with ComponentFixture("owned", lambda *args: "") as fixture:
                    private = fixture.directory
                    with patch("component_fixture.subprocess.Popen", side_effect=launch):
                        fixture.run_tests(assembly, timeout=0.2)
        self.assertLess(time.monotonic() - started, 5)
        self.assertIsNotNone(children[0].returncode)
        self.assertFalse(Path("/proc", str(children[0].pid)).exists())
        self.assertFalse(private.exists())

    def test_structured_diagnostics_and_all_xml_text_are_sanitized(self):
        credential = 'private"value\\credential'
        output = io.StringIO()
        with tempfile.TemporaryDirectory() as directory, contextlib.redirect_stdout(output):
            path = self.evidence(directory)
            tree = ET.parse(path)
            test = tree.getroot().find(".//test")
            test.set("name", credential)
            test.set("result", "Fail")
            ET.SubElement(test, "output").text = credential + "x" * 20000 + credential
            test.tail = credential
            tree.write(path)
            retained = Path(directory) / "retained.xml"
            with ComponentFixture("owned", lambda *args: "") as fixture:
                fixture.secrets.append(credential)
                bindings = "\n".join("COMPONENT_RUNTIME_BINDING " + json.dumps(dict(name=credential, version="x" * 20000)) for _ in range(3))
                self.assertEqual(fixture.record_evidence(bindings, path, retained), [])
            for line in output.getvalue().splitlines():
                self.assertLessEqual(len(line), 16000)
                if line.startswith("{"): json.loads(line)
                self.assertNotIn(credential, line)
                self.assertNotIn(json.dumps(credential)[1:-1], line)
            result = ET.parse(retained)
            self.assertEqual(result.getroot().find(".//test").get("name"), "[redacted]")
            self.assertEqual(len(result.getroot().find(".//output").text), 20000 + 2 * len("[redacted]"))
            self.assertNotIn(credential, retained.read_text())

    def test_cleanup_on_startup_or_preparation_failure(self):
        for failure in ("startup", "fixture preparation", "child"):
            calls = []
            def runner(*args):
                calls.append(args)
                return "owned" if len(calls) == 1 else ""
            output = io.StringIO()
            with contextlib.redirect_stdout(output), self.assertRaisesRegex(RuntimeError, failure):
                with ComponentFixture("owned", runner) as fixture:
                    path = fixture.directory
                    self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o700)
                    secret = path / "secret"
                    secret.write_text("private")
                    self.assertEqual(stat.S_IMODE(secret.stat().st_mode), 0o600)
                    raise RuntimeError(failure)
            self.assertFalse(path.exists())
            self.assertEqual(calls[1], ("docker", "rm", "--force", "--volumes", "owned"))
            self.assertEqual(json.loads(output.getvalue())["observedRemainingContainers"], 0)

    def test_cleanup_uses_owned_label_and_immutable_id(self):
        calls = []
        def runner(*args):
            calls.append(args)
            return "immutable-owned-id" if len(calls) == 1 else ""
        with contextlib.redirect_stdout(io.StringIO()), ComponentFixture("shared-name", runner) as fixture:
            token = fixture.owner_token
        self.assertIn("label=hexalith.component.fixture=" + token, calls[0])
        self.assertEqual(calls[1], ("docker", "rm", "--force", "--volumes", "immutable-owned-id"))
        self.assertNotIn("shared-name", calls[1])

    def test_cleanup_failures_are_exposed(self):
        for fault in ("container", "private"):
            output = io.StringIO()
            fixture = ComponentFixture("owned", lambda *args: "still-owned" if fault == "container" else "")
            fixture.__enter__()
            path = fixture.directory
            try:
                with contextlib.redirect_stdout(output), self.assertRaisesRegex(RuntimeError, "cleanup"):
                    if fault == "private":
                        with patch("component_fixture.shutil.rmtree", side_effect=OSError()):
                            fixture.__exit__(None, None, None)
                    else:
                        fixture.__exit__(None, None, None)
                self.assertIn("cleanup-incomplete", output.getvalue())
            finally:
                if path.exists(): __import__('shutil').rmtree(path)

    def test_child_failure_and_timeout_are_awaited_and_sanitized(self):
        for timed_out in (False, True):
            output = io.StringIO()
            with tempfile.TemporaryDirectory() as directory:
                assembly = Path(directory) / "Server.dll"
                assembly.touch()
                with contextlib.redirect_stdout(output):
                    with ComponentFixture("owned", lambda *args: "") as fixture:
                        fixture.secrets.append("private-value")
                        class FakeChild:
                            pid = 99999999
                            returncode = 7
                            waits = 0
                            stdout = io.BytesIO(b'\xffclient_secret=private-value\nCOMPONENT_RUNTIME_BINDING {broken}\n')
                            def wait(self, timeout=None):
                                self.waits += 1
                                if timed_out and timeout is not None: raise subprocess.TimeoutExpired("protected", timeout)
                                return self.returncode
                        child = FakeChild()
                        def launch(*args, **kwargs):
                            self.assertEqual(kwargs['stdout'], subprocess.PIPE)
                            self.assertEqual(kwargs['stderr'], subprocess.STDOUT)
                            (fixture.directory / "sdk-results.xml").write_text("<unfinished")
                            return child
                        with patch("component_fixture.subprocess.Popen", side_effect=launch), patch("component_fixture.owned_processes.stop_child") as stop:
                            if timed_out:
                                with self.assertRaisesRegex(RuntimeError, r"^Component test child deadline elapsed\.$") as caught:
                                    fixture.run_tests(assembly, complete=True, timeout=1)
                                self.assertNotIsInstance(caught.exception, ChildFailure)
                            else:
                                with self.assertRaises(ChildFailure) as caught:
                                    fixture.run_tests(assembly, complete=True, timeout=1)
                                self.assertEqual(caught.exception.code, 7)
                            self.assertEqual(child.waits, 2)
                            stop.assert_called_once()
            self.assertNotIn("private-value", output.getvalue())

    def test_diagnostic_bound_and_redaction(self):
        value = sanitize('x' * 20000 + ' secret=hidden abcdefghijk.abcdefghijk.abcdefghijk', ['hidden'])
        self.assertLessEqual(len(value), 16000)
        self.assertNotIn('hidden', value)
        self.assertNotIn('abcdefghijk', value)

    def test_sigterm_handler_restored_on_normal_exception_and_worker_thread(self):
        sentinel = lambda signum, frame: None
        original = signal.signal(signal.SIGTERM, sentinel)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                with ComponentFixture("owned", lambda *args: "") as fixture:
                    self.assertIsNot(signal.getsignal(signal.SIGTERM), sentinel)
                    self.assertTrue(fixture._sigterm_installed)
                self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)

            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "boom"):
                with ComponentFixture("owned", lambda *args: ""):
                    self.assertIsNot(signal.getsignal(signal.SIGTERM), sentinel)
                    raise RuntimeError("boom")
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)

            output = io.StringIO()
            with contextlib.redirect_stdout(output), self.assertRaises(TerminationRequested) as caught:
                with ComponentFixture("owned", lambda *args: "") as fixture:
                    path = fixture.directory
                    raise TerminationRequested(signal.SIGTERM)
            self.assertEqual(caught.exception.code, 128 + int(signal.SIGTERM))
            self.assertFalse(path.exists())
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)
            record = json.loads(output.getvalue())
            self.assertTrue(record["componentFixtureCleanup"])
            self.assertEqual(record["observedRemainingContainers"], 0)
            self.assertEqual(record["observedRemainingTemporaryPaths"], 0)
            self.assertEqual(record["terminatedBySignal"], int(signal.SIGTERM))

            with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(RuntimeError, "owned-container-cleanup-incomplete"):
                with ComponentFixture("owned", lambda *args: "still-owned"):
                    pass
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)

            with sigterm_scope():
                self.assertIsNot(signal.getsignal(signal.SIGTERM), sentinel)
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)

            with self.assertRaisesRegex(RuntimeError, "scope-error"):
                with sigterm_scope():
                    raise RuntimeError("scope-error")
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)

            thread_errors = []
            def worker():
                try:
                    with contextlib.redirect_stdout(io.StringIO()), sigterm_scope():
                        with ComponentFixture("threaded", lambda *args: "") as fixture:
                            self.assertFalse(fixture._sigterm_installed)
                            self.assertTrue(fixture.directory.exists())
                except BaseException as error:
                    thread_errors.append(error)
            thread = threading.Thread(target=worker)
            thread.start()
            thread.join(timeout=5)
            self.assertFalse(thread.is_alive())
            self.assertEqual(thread_errors, [])
            self.assertIs(signal.getsignal(signal.SIGTERM), sentinel)
        finally:
            signal.signal(signal.SIGTERM, original)

    def _wait_for_path(self, path, process, timeout=10.0):
        deadline = time.monotonic() + timeout
        while not path.exists() and process.poll() is None and time.monotonic() < deadline:
            time.sleep(0.02)

    def _force_kill_pids(self, *pids):
        for pid in pids:
            if pid:
                try:
                    os.kill(pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass

    def test_real_sigterm_during_active_child_cleans_tree_container_and_private_dir(self):
        binding_dir = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="sigterm-component-test-") as work:
            work_path = Path(work)
            assembly = work_path / "Server.dll"
            assembly.touch()
            ready_file = work_path / "ready.json"
            docker_log = work_path / "docker-calls.json"
            secret_value = "top-secret-component-credential-value"
            child_script = (
                "import json, os, pathlib, subprocess, sys, time\n"
                "ready = pathlib.Path(sys.argv[1])\n"
                "fixture_dir = sys.argv[2]\n"
                "secret_file = sys.argv[3]\n"
                "owner_token = sys.argv[4]\n"
                "descendant = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], start_new_session=True)\n"
                "tmp = ready.with_suffix('.tmp')\n"
                "tmp.write_text(json.dumps(dict(fixtureDir=fixture_dir, secretFile=secret_file, ownerToken=owner_token, childPid=os.getpid(), descendantPid=descendant.pid)))\n"
                "os.replace(tmp, ready)\n"
                "time.sleep(60)\n"
            )
            harness_script = (
                "import json, pathlib, subprocess, sys\n"
                "from unittest.mock import patch\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import component_fixture, verify_component\n"
                "assembly, ready_file, docker_log, secret_value, child_script = sys.argv[2:7]\n"
                "calls = []\n"
                "def fake_runner(*args):\n"
                "    calls.append(list(args))\n"
                "    pathlib.Path(docker_log).write_text(json.dumps(calls))\n"
                "    if args[:2] == ('docker', 'ps') and len([c for c in calls if c[:2] == ['docker', 'ps']]) == 1:\n"
                "        return 'owned-container-id-123456'\n"
                "    return ''\n"
                "original_popen = subprocess.Popen\n"
                "def fake_run(sdk_assembly=None, apphost_assembly=None, complete_assembly=None, child_timeout=600, evidence_file=None):\n"
                "    with component_fixture.ComponentFixture('sigterm-owned', fake_runner) as fixture:\n"
                "        fixture.secrets.append(secret_value)\n"
                "        secret_path = fixture.directory / 'private.key'\n"
                "        secret_path.write_text(secret_value)\n"
                "        def launch(args, **kwargs):\n"
                "            return original_popen([sys.executable, '-B', '-c', child_script, ready_file, str(fixture.directory), str(secret_path), fixture.owner_token], **kwargs)\n"
                "        with patch('component_fixture.subprocess.Popen', side_effect=launch):\n"
                "            fixture.run_tests(sdk_assembly, timeout=60)\n"
                "with patch.object(verify_component, 'run', side_effect=fake_run):\n"
                "    verify_component.main(['--sdk-assembly', assembly])\n"
            )
            verifier = subprocess.Popen(
                [sys.executable, "-B", "-c", harness_script, str(binding_dir), str(assembly), str(ready_file), str(docker_log), secret_value, child_script],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            child_pid = None
            descendant_pid = None
            try:
                self._wait_for_path(ready_file, verifier)
                self.assertTrue(ready_file.exists(), "Verifier child never reached ready state before SIGTERM.")
                state = json.loads(ready_file.read_text())
                child_pid = state["childPid"]
                descendant_pid = state["descendantPid"]
                fixture_dir = Path(state["fixtureDir"])
                self.assertTrue(fixture_dir.exists())
                self.assertTrue(Path(state["secretFile"]).exists())
                self.assertTrue(Path("/proc", str(child_pid)).exists())
                self.assertTrue(Path("/proc", str(descendant_pid)).exists())

                os.kill(verifier.pid, signal.SIGTERM)
                stdout, stderr = verifier.communicate(timeout=15)

                self.assertEqual(verifier.returncode, 128 + int(signal.SIGTERM), f"stdout={stdout!r} stderr={stderr!r}")
                self.assertFalse(Path("/proc", str(child_pid)).exists())
                self.assertFalse(Path("/proc", str(descendant_pid)).exists())
                self.assertFalse(fixture_dir.exists())
                self.assertFalse(Path(state["secretFile"]).exists())
                self.assertNotIn(secret_value, stdout + stderr)

                calls = json.loads(docker_log.read_text())
                self.assertEqual(len(calls), 3)
                self.assertIn("label=hexalith.component.fixture=" + state["ownerToken"], calls[0])
                self.assertEqual(calls[1], ["docker", "rm", "--force", "--volumes", "owned-container-id-123456"])
                self.assertEqual(calls[2][:2], ["docker", "ps"])

                records = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
                cleanup = next(item for item in records if item.get("componentFixtureCleanup") is True)
                self.assertEqual(cleanup["observedRemainingContainers"], 0)
                self.assertEqual(cleanup["observedRemainingTemporaryPaths"], 0)
                self.assertEqual(cleanup["failures"], [])
                self.assertEqual(cleanup["terminatedBySignal"], int(signal.SIGTERM))
                self.assertIn(f"terminated by signal {int(signal.SIGTERM)}", stdout)
            finally:
                if verifier.poll() is None:
                    verifier.kill()
                    verifier.wait(timeout=5)
                self._force_kill_pids(child_pid, descendant_pid)

    def test_real_sigterm_during_consumer_child_and_reentrant_signal_during_cleanup(self):
        binding_dir = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="sigterm-consumer-test-") as work:
            work_path = Path(work)
            ready_file = work_path / "ready.json"
            cleaning_file = work_path / "cleaning.marker"
            second_sent_file = work_path / "second-sent.marker"
            docker_log = work_path / "docker-calls.json"
            child_script = (
                "import json, os, pathlib, subprocess, sys, time\n"
                "ready, fixture_dir, owner_token = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
                "descendant = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], start_new_session=True)\n"
                "tmp = ready.with_suffix('.tmp')\n"
                "tmp.write_text(json.dumps(dict(fixtureDir=fixture_dir, ownerToken=owner_token, childPid=os.getpid(), descendantPid=descendant.pid)))\n"
                "os.replace(tmp, ready)\n"
                "time.sleep(60)\n"
            )
            harness_script = (
                "import json, pathlib, sys, time\n"
                "from unittest.mock import patch\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import component_fixture, verify_component\n"
                "ready_file, cleaning_file, second_sent_file, docker_log, child_script = sys.argv[2:7]\n"
                "calls = []\n"
                "def fake_runner(*args):\n"
                "    calls.append(list(args))\n"
                "    if args[:2] == ('docker', 'rm'):\n"
                "        pathlib.Path(cleaning_file).write_text('cleaning')\n"
                "        deadline = time.monotonic() + 2.0\n"
                "        while not pathlib.Path(second_sent_file).exists() and time.monotonic() < deadline:\n"
                "            time.sleep(0.02)\n"
                "        time.sleep(0.05)\n"
                "    pathlib.Path(docker_log).write_text(json.dumps(calls))\n"
                "    if args[:2] == ('docker', 'ps') and len([c for c in calls if c[:2] == ['docker', 'ps']]) == 1:\n"
                "        return 'consumer-container-id-999'\n"
                "    return ''\n"
                "def fake_run(*_args):\n"
                "    with component_fixture.ComponentFixture('sigterm-consumer', fake_runner) as fixture:\n"
                "        (fixture.directory / 'consumer-manifest.json').write_text('{}')\n"
                "        fixture.run_child([sys.executable, '-B', '-c', child_script, ready_file, str(fixture.directory), fixture.owner_token], timeout=60)\n"
                "with patch.object(verify_component, 'run', side_effect=fake_run):\n"
                "    verify_component.main([])\n"
            )
            verifier = subprocess.Popen(
                [sys.executable, "-B", "-c", harness_script, str(binding_dir), str(ready_file), str(cleaning_file), str(second_sent_file), str(docker_log), child_script],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            child_pid = None
            descendant_pid = None
            try:
                self._wait_for_path(ready_file, verifier)
                self.assertTrue(ready_file.exists(), "Consumer child never reached ready state.")
                state = json.loads(ready_file.read_text())
                child_pid = state["childPid"]
                descendant_pid = state["descendantPid"]
                fixture_dir = Path(state["fixtureDir"])

                os.kill(verifier.pid, signal.SIGTERM)
                self._wait_for_path(cleaning_file, verifier)
                self.assertTrue(cleaning_file.exists(), "Container cleanup never started after first SIGTERM.")
                # Send a second SIGTERM while docker rm is in progress; cleanup must complete uninterrupted.
                os.kill(verifier.pid, signal.SIGTERM)
                second_sent_file.write_text("sent")

                stdout, stderr = verifier.communicate(timeout=15)
                self.assertEqual(verifier.returncode, 128 + int(signal.SIGTERM), f"stdout={stdout!r} stderr={stderr!r}")
                self.assertFalse(Path("/proc", str(child_pid)).exists())
                self.assertFalse(Path("/proc", str(descendant_pid)).exists())
                self.assertFalse(fixture_dir.exists())

                calls = json.loads(docker_log.read_text())
                self.assertEqual(len(calls), 3)
                self.assertEqual(calls[1], ["docker", "rm", "--force", "--volumes", "consumer-container-id-999"])
                records = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
                cleanup = next(item for item in records if item.get("componentFixtureCleanup") is True)
                self.assertEqual(cleanup["observedRemainingContainers"], 0)
                self.assertEqual(cleanup["observedRemainingTemporaryPaths"], 0)
                self.assertEqual(cleanup["failures"], [])
                self.assertEqual(cleanup["terminatedBySignal"], int(signal.SIGTERM))
            finally:
                if verifier.poll() is None:
                    verifier.kill()
                    verifier.wait(timeout=5)
                self._force_kill_pids(child_pid, descendant_pid)

    def test_real_sigterm_during_normal_exit_completes_cleanup_and_exits_nonzero(self):
        binding_dir = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="sigterm-exit-test-") as work:
            work_path = Path(work)
            cleaning_file = work_path / "cleaning.marker"
            signal_sent_file = work_path / "sent.marker"
            state_file = work_path / "state.json"
            harness_script = (
                "import json, pathlib, sys, time\n"
                "from unittest.mock import patch\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import component_fixture, verify_component\n"
                "cleaning_file, signal_sent_file, state_file = sys.argv[2:5]\n"
                "calls = []\n"
                "def fake_runner(*args):\n"
                "    calls.append(list(args))\n"
                "    if args[:2] == ('docker', 'rm'):\n"
                "        pathlib.Path(cleaning_file).write_text('cleaning')\n"
                "        deadline = time.monotonic() + 2.0\n"
                "        while not pathlib.Path(signal_sent_file).exists() and time.monotonic() < deadline:\n"
                "            time.sleep(0.02)\n"
                "        time.sleep(0.05)\n"
                "    if args[:2] == ('docker', 'ps') and len([c for c in calls if c[:2] == ['docker', 'ps']]) == 1:\n"
                "        return 'normal-exit-container-id'\n"
                "    return ''\n"
                "def fake_run(*_args):\n"
                "    with component_fixture.ComponentFixture('sigterm-exit', fake_runner) as fixture:\n"
                "        pathlib.Path(state_file).write_text(json.dumps(dict(fixtureDir=str(fixture.directory))))\n"
                "with patch.object(verify_component, 'run', side_effect=fake_run):\n"
                "    verify_component.main([])\n"
            )
            verifier = subprocess.Popen(
                [sys.executable, "-B", "-c", harness_script, str(binding_dir), str(cleaning_file), str(signal_sent_file), str(state_file)],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            try:
                self._wait_for_path(cleaning_file, verifier)
                self.assertTrue(cleaning_file.exists(), "Fixture never entered cleanup.")
                os.kill(verifier.pid, signal.SIGTERM)
                signal_sent_file.write_text("sent")
                stdout, stderr = verifier.communicate(timeout=15)
                self.assertEqual(verifier.returncode, 128 + int(signal.SIGTERM), f"stdout={stdout!r} stderr={stderr!r}")
                fixture_dir = Path(json.loads(state_file.read_text())["fixtureDir"])
                self.assertFalse(fixture_dir.exists())
                records = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
                cleanup = next(item for item in records if item.get("componentFixtureCleanup") is True)
                self.assertEqual(cleanup["observedRemainingContainers"], 0)
                self.assertEqual(cleanup["observedRemainingTemporaryPaths"], 0)
                self.assertEqual(cleanup["failures"], [])
                self.assertEqual(cleanup["terminatedBySignal"], int(signal.SIGTERM))
            finally:
                if verifier.poll() is None:
                    verifier.kill()
                    verifier.wait(timeout=5)


    def test_bounded_capture_redacts_secrets_across_cut_boundaries_and_handles_large_runs(self):
        explicit_secret = "EXPLICIT-BOUNDARY-SECRET-VALUE-9876543210"
        jwt_token = "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6InRlc3QifQ.SignaturePayloadValue123456"
        kv_secret_val = "KV-BOUNDARY-SECRET-XYZ-456789"
        cap = 4096
        head_budget = cap // 4  # 1024
        tail_budget = cap - head_budget  # 3072
        capture = BoundedOutputCapture(max_bytes=cap, secrets=[explicit_secret])

        # Place secrets directly across the head cut boundary (byte 1024) and tail cut boundary.
        head_prefix = b"H" * (head_budget - 10)
        head_straddle = explicit_secret.encode() + b" " + jwt_token.encode() + b"\n"
        middle_noise = (b"noise line " * 4000) + b"\n"
        tail_straddle = b"client_secret=" + kv_secret_val.encode() + b" " + explicit_secret.encode() + b" " + jwt_token.encode()
        tail_suffix = b"\n" + (b"T" * (tail_budget - 20)) + b"\nFINAL-DIAGNOSTIC-TAIL\n"
        payload = head_prefix + head_straddle + middle_noise + tail_straddle + tail_suffix
        for offset in range(0, len(payload), 1024):
            capture.append(payload[offset:offset + 1024])

        self.assertTrue(capture.truncated)
        self.assertEqual(capture.total_bytes, len(payload))
        self.assertLess(capture.peak_buffered_bytes, len(payload))
        result = capture.finish()
        marker = capture.truncation_marker()
        self.assertIn(marker, result)
        self.assertLessEqual(len(result), cap + len(marker) + 2)
        self.assertIn("FINAL-DIAGNOSTIC-TAIL", result)
        # Ensure neither full secrets nor halves crossing the cut boundaries survive.
        for leaked in (
            explicit_secret,
            explicit_secret[:12],
            explicit_secret[-12:],
            kv_secret_val,
            kv_secret_val[-12:],
            "eyJhbGciOiJSUzI1NiIsInR5cCI6IkpXVCJ9",
            "SignaturePayloadValue123456",
        ):
            self.assertNotIn(leaked, result)

        # Ensure pathological dotless output does not cause quadratic regex backtracking.
        started = time.monotonic()
        sanitized = sanitize("a" * (512 * 1024), secrets=[explicit_secret], limit=16000)
        self.assertLess(time.monotonic() - started, 2.0)
        self.assertEqual(len(sanitized), 16000)

    def test_real_noisy_run_tests_bounds_capture_and_validates_xunit(self):
        secret_value = "noisy-run-tests-super-secret-token-value"
        jwt_value = "eyJhbGciOiJSUzI1NiJ9.eyJzdWIiOiJub2lzeS10ZXN0In0.SuperSecretJwtSignature999"
        emitted_target = 5 * 1024 * 1024  # 5 MiB (> 1 MiB default cap)
        output = io.StringIO()
        original_popen = subprocess.Popen
        with tempfile.TemporaryDirectory() as directory:
            assembly = Path(directory) / "Hexalith.Folders.Server.Tests.dll"
            assembly.touch()
            source_xml = self.evidence(directory)
            xml_content = source_xml.read_text()
            child_script = (
                "import json, pathlib, sys\n"
                "result_file, xml_text, secret_val, jwt_val, target = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], int(sys.argv[5])\n"
                "sys.stdout.write('COMPONENT_RUNTIME_BINDING ' + json.dumps({'name': 'folders-sdk', 'version': '1.0.0'}) + '\\n')\n"
                "sys.stdout.flush()\n"
                "chunk_out = ('NOISY-OUT ' + 'x' * 4000 + ' secret=' + secret_val + ' ' + jwt_val + '\\n')\n"
                "chunk_err = ('NOISY-ERR ' + 'y' * 4000 + ' ' + secret_val + '\\n')\n"
                "written = 0\n"
                "while written < target:\n"
                "    sys.stdout.write(chunk_out)\n"
                "    sys.stderr.write(chunk_err)\n"
                "    written += len(chunk_out) + len(chunk_err)\n"
                "pathlib.Path(result_file).write_text(xml_text)\n"
                "sys.stdout.write('DIAGNOSTIC-TAIL-MARKER client_secret=' + secret_val + '\\n')\n"
                "sys.stdout.write('  Hexalith.Folders.Server.Tests  Total: 12, Errors: 0, Failed: 0, Skipped: 0, Not Run: 0, Time: 1.5s\\n')\n"
                "sys.stdout.flush()\n"
                "sys.stderr.flush()\n"
            )
            with contextlib.redirect_stdout(output):
                with ComponentFixture("owned-noisy", lambda *args: "") as fixture:
                    fixture.secrets.append(secret_value)
                    result_path = fixture.directory / "sdk-results.xml"
                    def launch(args, **kwargs):
                        # Confirm no spool file was created in fixture.directory before or during launch.
                        self.assertEqual(list(fixture.directory.iterdir()), [])
                        self.assertEqual(kwargs["stdout"], subprocess.PIPE)
                        self.assertEqual(kwargs["stderr"], subprocess.STDOUT)
                        return original_popen(
                            [sys.executable, "-B", "-c", child_script, str(result_path), xml_content, secret_value, jwt_value, str(emitted_target)],
                            **kwargs,
                        )
                    with patch("component_fixture.subprocess.Popen", side_effect=launch):
                        execution = fixture.run_tests(assembly, complete=True, timeout=30)
                    # Only sdk-results.xml should exist in fixture.directory (no output spool file).
                    self.assertEqual([path.name for path in fixture.directory.iterdir()], ["sdk-results.xml"])
                    capture = fixture.last_capture
                    self.assertIsNotNone(capture)
                    self.assertTrue(capture.truncated)
                    self.assertGreaterEqual(capture.total_bytes, emitted_target)
                    self.assertLessEqual(capture.peak_buffered_bytes, DEFAULT_MAX_CAPTURE_BYTES + 64 * 1024)
            self.assertEqual(execution["total"], 12)
            self.assertEqual(execution["securityCases"], 11)
            self.assertTrue(execution["completeProject"])
            emitted = output.getvalue()
            self.assertIn("[component output truncated: omitted ", emitted)
            self.assertIn("DIAGNOSTIC-TAIL-MARKER", emitted)
            self.assertNotIn(secret_value, emitted)
            self.assertNotIn("SuperSecretJwtSignature999", emitted)
            records = [json.loads(line) for line in emitted.splitlines() if line.startswith("{")]
            self.assertTrue(any(item.get("componentRuntimeBindings") for item in records))
            self.assertTrue(any(item.get("componentExecutionObservation") for item in records))

    def test_real_noisy_failing_consumer_child_bounds_capture_and_fails_cleanly(self):
        secret_value = "consumer-noisy-secret-value-12345"
        emitted_target = 4 * 1024 * 1024  # 4 MiB
        custom_cap = 32 * 1024  # 32 KiB
        child_script = (
            "import sys\n"
            "secret_val, target = sys.argv[1], int(sys.argv[2])\n"
            "line = 'CONSUMER-NOISE ' + 'z' * 4000 + ' access_token=' + secret_val + '\\n'\n"
            "written = 0\n"
            "while written < target:\n"
            "    sys.stdout.write(line)\n"
            "    written += len(line)\n"
            "sys.stdout.flush()\n"
            "sys.stderr.write('CONSUMER-FAILURE-SENTINEL client_secret=' + secret_val + '\\n')\n"
            "sys.stderr.flush()\n"
            "sys.exit(5)\n"
        )
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            with ComponentFixture("owned-consumer-noisy", lambda *args: "", max_output_bytes=custom_cap) as fixture:
                fixture.secrets.append(secret_value)
                returncode, captured, timed_out = fixture.run_child(
                    [sys.executable, "-B", "-c", child_script, secret_value, str(emitted_target)],
                    timeout=30,
                )
                fixture.emit_child_output(captured)
                capture = fixture.last_capture
                self.assertEqual(returncode, 5)
                self.assertFalse(timed_out)
                self.assertTrue(capture.truncated)
                self.assertGreaterEqual(capture.total_bytes, emitted_target)
                self.assertLessEqual(capture.peak_buffered_bytes, custom_cap + 64 * 1024)
                marker = capture.truncation_marker()
                self.assertIn(marker, captured)
                self.assertLessEqual(len(captured), custom_cap + len(marker) + 2)
                self.assertIn("CONSUMER-FAILURE-SENTINEL", captured)
                self.assertNotIn(secret_value, captured)
        emitted = output.getvalue()
        self.assertIn("[component output truncated: omitted ", emitted)
        self.assertIn("CONSUMER-FAILURE-SENTINEL", emitted)
        self.assertNotIn(secret_value, emitted)

    def test_real_noisy_child_timeout_and_leaked_pipe_do_not_hang(self):
        # 1. Noisy child that continuously writes and exceeds timeout stops cleanly with bounded buffer.
        secret_value = "timeout-noisy-secret-value-777"
        custom_cap = 16 * 1024
        children = []
        original_popen = subprocess.Popen
        noisy_timeout_script = (
            "import sys\n"
            "secret_val = sys.argv[1]\n"
            "chunk = ('TIMEOUT-FLOOD ' + 'w' * 8192 + ' secret=' + secret_val + '\\n')\n"
            "try:\n"
            "    while True:\n"
            "        sys.stdout.write(chunk)\n"
            "        sys.stdout.flush()\n"
            "except BrokenPipeError:\n"
            "    pass\n"
        )
        output = io.StringIO()
        started = time.monotonic()
        with tempfile.TemporaryDirectory() as directory:
            assembly = Path(directory) / "Server.dll"
            assembly.touch()
            with contextlib.redirect_stdout(output), self.assertRaisesRegex(RuntimeError, r"^Component test child deadline elapsed\.$"):
                with ComponentFixture("owned-timeout-noisy", lambda *args: "", max_output_bytes=custom_cap) as fixture:
                    fixture.secrets.append(secret_value)
                    private_dir = fixture.directory
                    def launch(args, **kwargs):
                        child = original_popen([sys.executable, "-B", "-c", noisy_timeout_script, secret_value], **kwargs)
                        children.append(child)
                        return child
                    with patch("component_fixture.subprocess.Popen", side_effect=launch):
                        fixture.run_tests(assembly, timeout=0.35)
        self.assertLess(time.monotonic() - started, 8.0)
        self.assertIsNotNone(children[0].returncode)
        self.assertFalse(Path("/proc", str(children[0].pid)).exists())
        self.assertFalse(private_dir.exists())
        self.assertNotIn(secret_value, output.getvalue())

        # 2. A leaked write-end descriptor must not hang _drain_stream or close() after stop_event is set.
        read_fd, write_fd = os.pipe()
        reader_stream = os.fdopen(read_fd, "rb")
        try:
            capture = BoundedOutputCapture(max_bytes=1024)
            stop_event = threading.Event()
            thread = threading.Thread(target=_drain_stream, args=(reader_stream, capture, stop_event), daemon=True)
            thread.start()
            os.write(write_fd, b"before-leak-data\n")
            time.sleep(0.05)
            join_started = time.monotonic()
            stop_event.set()
            thread.join(timeout=2.0)
            self.assertFalse(thread.is_alive())
            self.assertLess(time.monotonic() - join_started, 1.0)
            reader_stream.close()
            self.assertEqual(capture.finish(), "before-leak-data\n")
        finally:
            try:
                reader_stream.close()
            except OSError:
                pass
            os.close(write_fd)

    def test_real_sigterm_during_noisy_child_bounds_capture_and_cleans_up(self):
        binding_dir = Path(__file__).resolve().parent
        with tempfile.TemporaryDirectory(prefix="sigterm-noisy-test-") as work:
            work_path = Path(work)
            ready_file = work_path / "ready.json"
            secret_value = "sigterm-noisy-secret-credential-999"
            child_script = (
                "import json, os, pathlib, sys\n"
                "ready, fixture_dir, secret_val = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]\n"
                "chunk = ('SIGTERM-NOISE ' + 'q' * 8192 + ' secret=' + secret_val + '\\n')\n"
                "for _ in range(300):\n"
                "    sys.stdout.write(chunk)\n"
                "sys.stdout.flush()\n"
                "tmp = ready.with_suffix('.tmp')\n"
                "tmp.write_text(json.dumps(dict(fixtureDir=fixture_dir, childPid=os.getpid())))\n"
                "os.replace(tmp, ready)\n"
                "try:\n"
                "    while True:\n"
                "        sys.stdout.write(chunk)\n"
                "        sys.stdout.flush()\n"
                "except BrokenPipeError:\n"
                "    pass\n"
            )
            harness_script = (
                "import sys\n"
                "from unittest.mock import patch\n"
                "sys.path.insert(0, sys.argv[1])\n"
                "import component_fixture, verify_component\n"
                "ready_file, secret_value, child_script = sys.argv[2:5]\n"
                "def fake_run(*_args):\n"
                "    with component_fixture.ComponentFixture('sigterm-noisy', lambda *a: '', max_output_bytes=32768) as fixture:\n"
                "        fixture.secrets.append(secret_value)\n"
                "        fixture.run_child([sys.executable, '-B', '-c', child_script, ready_file, str(fixture.directory), secret_value], timeout=60)\n"
                "with patch.object(verify_component, 'run', side_effect=fake_run):\n"
                "    verify_component.main([])\n"
            )
            verifier = subprocess.Popen(
                [sys.executable, "-B", "-c", harness_script, str(binding_dir), str(ready_file), secret_value, child_script],
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            )
            child_pid = None
            try:
                self._wait_for_path(ready_file, verifier)
                self.assertTrue(ready_file.exists(), "Noisy child never reached ready state before SIGTERM.")
                state = json.loads(ready_file.read_text())
                child_pid = state["childPid"]
                fixture_dir = Path(state["fixtureDir"])
                os.kill(verifier.pid, signal.SIGTERM)
                stdout, stderr = verifier.communicate(timeout=15)
                self.assertEqual(verifier.returncode, 128 + int(signal.SIGTERM), f"stdout={stdout!r} stderr={stderr!r}")
                self.assertFalse(Path("/proc", str(child_pid)).exists())
                self.assertFalse(fixture_dir.exists())
                self.assertNotIn(secret_value, stdout + stderr)
                records = [json.loads(line) for line in stdout.splitlines() if line.startswith("{")]
                cleanup = next(item for item in records if item.get("componentFixtureCleanup") is True)
                self.assertEqual(cleanup["observedRemainingContainers"], 0)
                self.assertEqual(cleanup["observedRemainingTemporaryPaths"], 0)
                self.assertEqual(cleanup["failures"], [])
                self.assertEqual(cleanup["terminatedBySignal"], int(signal.SIGTERM))
            finally:
                if verifier.poll() is None:
                    verifier.kill()
                    verifier.wait(timeout=5)
                self._force_kill_pids(child_pid)


if __name__ == '__main__':
    unittest.main()
