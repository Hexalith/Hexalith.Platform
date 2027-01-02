"""Non-live unit tests for test-environment-provisioning lifecycle hooks.

Exercises ``eng/test-environment-provisioning/suite.py`` (``lifecycle-success``,
``lifecycle-failure``, ``lifecycle-timeout``, and two-peer ``descriptor-isolation``
against an in-process fake RESP TCP server) and
``eng/test-environment-provisioning/startup-verify.sh`` without Docker or
``HEXALITH_PLATFORM_LIFECYCLE_LIVE``.
"""

from __future__ import annotations

import json
import os
import pathlib
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import xml.etree.ElementTree as ET

HOOKS_DIR = pathlib.Path(__file__).resolve().parent
SUITE_PY = HOOKS_DIR / "suite.py"
STARTUP_VERIFY_SH = HOOKS_DIR / "startup-verify.sh"
IDENTICAL_KEY = "platform-story-2-4-identical-key"


class _RespHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        while True:
            header = self.rfile.readline()
            if not header:
                return
            if not header.startswith(b"*"):
                self.wfile.write(b"-ERR protocol error\r\n")
                self.wfile.flush()
                return
            count = int(header[1:].rstrip(b"\r\n"))
            parts: list[str] = []
            for _ in range(count):
                length_line = self.rfile.readline()
                if not length_line.startswith(b"$"):
                    self.wfile.write(b"-ERR protocol error\r\n")
                    self.wfile.flush()
                    return
                size = int(length_line[1:].rstrip(b"\r\n"))
                payload = self.rfile.read(size)
                crlf = self.rfile.read(2)
                if len(payload) != size or crlf != b"\r\n":
                    self.wfile.write(b"-ERR protocol error\r\n")
                    self.wfile.flush()
                    return
                parts.append(payload.decode("utf-8"))
            response = self.server.execute(parts)  # type: ignore[attr-defined]
            self.wfile.write(response)
            self.wfile.flush()


class _ThreadingRespTcpServer(socketserver.ThreadingTCPServer):
    allow_reuse_address = True
    daemon_threads = True

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.store: dict[str, str] = {}
        self.commands: list[tuple[str, ...]] = []
        self.save_count = 0
        super().__init__(("127.0.0.1", 0), _RespHandler)

    def execute(self, parts: list[str]) -> bytes:
        with self._lock:
            self.commands.append(tuple(parts))
            if not parts:
                return b"-ERR empty command\r\n"
            verb = parts[0].upper()
            if verb == "SET" and len(parts) == 3:
                self.store[parts[1]] = parts[2]
                return b"+OK\r\n"
            if verb == "GET" and len(parts) == 2:
                value = self.store.get(parts[1])
                if value is None:
                    return b"$-1\r\n"
                encoded = value.encode("utf-8")
                return b"$" + str(len(encoded)).encode("ascii") + b"\r\n" + encoded + b"\r\n"
            if verb == "SAVE" and len(parts) == 1:
                self.save_count += 1
                return b"+OK\r\n"
            return b"-ERR unsupported command\r\n"


class FakeRespServer:
    """Context-managed in-process loopback RESP server for suite.py tests."""

    def __init__(self) -> None:
        self._server: _ThreadingRespTcpServer | None = None
        self._thread: threading.Thread | None = None

    def __enter__(self) -> FakeRespServer:
        server = _ThreadingRespTcpServer()
        thread = threading.Thread(target=server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True)
        thread.start()
        self._server = server
        self._thread = thread
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._server is not None:
            self._server.shutdown()
            self._server.server_close()
        if self._thread is not None:
            self._thread.join(timeout=5)

    @property
    def endpoint(self) -> str:
        assert self._server is not None
        host, port = self._server.server_address[:2]
        return f"tcp://{host}:{port}/"

    @property
    def store(self) -> dict[str, str]:
        assert self._server is not None
        with self._server._lock:
            return dict(self._server.store)

    @property
    def commands(self) -> list[tuple[str, ...]]:
        assert self._server is not None
        with self._server._lock:
            return list(self._server.commands)

    @property
    def save_count(self) -> int:
        assert self._server is not None
        with self._server._lock:
            return self._server.save_count


def _build_descriptor(
    *,
    run_id: str,
    environment_id: str,
    catalog_instance_id: str,
    tenant_id: str,
    redis_endpoint: str,
    readiness_status: str = "ready",
    candidate: dict | None = None,
) -> dict:
    return {
        "schema": "hexalith.test-environment.v1",
        "policyId": "hexalith.platform.candidate-and-attachment-policy.v1",
        "bindings": {
            "run": {
                "runId": run_id,
                "ownerRunId": run_id,
                "environmentId": environment_id,
                "role": "owner",
            },
            "environment": {
                "catalog": {
                    "instanceId": catalog_instance_id,
                },
                "isolation": {
                    "syntheticTenantId": tenant_id,
                },
                "readiness": {
                    "status": readiness_status,
                },
                "startupTasks": {
                    "tasks": [
                        {"taskId": "platform-provisioning/verify-run-owner", "status": "passed"},
                    ],
                },
                "resources": [
                    {
                        "resourceId": "redis",
                        "moduleId": "platform-provisioning",
                        "endpoints": [
                            {
                                "name": "tcp",
                                "protocol": "tcp",
                                "uri": redis_endpoint,
                            },
                        ],
                    },
                ],
            },
            "candidate": candidate
            if candidate is not None
            else {
                "state": "populated",
                "classification": "baseline-only",
                "reason": "No authenticated candidate request was selected.",
            },
        },
    }


def _write_descriptor(workspace: pathlib.Path, run_id: str, descriptor: dict) -> pathlib.Path:
    descriptor_path = workspace / "runs" / run_id / "test-environment.json"
    descriptor_path.parent.mkdir(parents=True, exist_ok=True)
    descriptor_path.write_text(json.dumps(descriptor, indent=2), encoding="utf-8")
    return descriptor_path


def _suite_env(
    *,
    descriptor_path: pathlib.Path,
    run_id: str,
    tenant_id: str,
    test_name: str,
    report_path: pathlib.Path,
) -> dict[str, str]:
    return {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "PYTHONDONTWRITEBYTECODE": "1",
        "HEXALITH_TEST_ENVIRONMENT_PATH": str(descriptor_path),
        "HEXALITH_G4_RUN_ID": run_id,
        "HEXALITH_G4_TENANT": tenant_id,
        "HEXALITH_G4_TEST_NAME": test_name,
        "HEXALITH_G4_TEST_REPORT_PATH": str(report_path),
    }


def _parse_trx_counters(report_path: pathlib.Path) -> tuple[str | None, dict[str, str]]:
    root = ET.fromstring(report_path.read_text(encoding="utf-8"))
    summary = root.find("ResultSummary")
    assert summary is not None, "Expected ResultSummary element in TRX report"
    counters = summary.find("Counters")
    assert counters is not None, "Expected Counters element in TRX report"
    return summary.attrib.get("outcome"), dict(counters.attrib)


class StartupVerifyHookTests(unittest.TestCase):
    def _run_startup_verify(
        self,
        run_id: str | None,
        *args: str,
    ) -> subprocess.CompletedProcess[str]:
        env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin")}
        if run_id is not None:
            env["HEXALITH_G4_RUN_ID"] = run_id
        return subprocess.run(
            [str(STARTUP_VERIFY_SH), *args],
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_valid_run_id_exits_zero(self) -> None:
        for run_id in (
            "0123456789abcdef0123456789abcdef",
            "0" * 32,
            "f" * 32,
        ):
            with self.subTest(run_id=run_id):
                result = self._run_startup_verify(run_id)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_fail_after_readiness_exits_42(self) -> None:
        result = self._run_startup_verify(
            "0123456789abcdef0123456789abcdef",
            "--fail-after-readiness",
        )
        self.assertEqual(result.returncode, 42, result.stderr)

    def test_unrelated_argument_with_valid_run_id_exits_zero(self) -> None:
        result = self._run_startup_verify(
            "0123456789abcdef0123456789abcdef",
            "--other-argument",
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_invalid_run_ids_exit_nonzero(self) -> None:
        invalid_cases = [
            ("unset", None),
            ("empty", ""),
            ("too-short", "0" * 31),
            ("too-long", "0" * 33),
            ("uppercase-hex", "0123456789abcdef0123456789abcdeF"),
            ("non-hex-letter", "g" + ("0" * 31)),
            ("hyphenated", "01234567-89ab-cdef-0123-456789ab"),
        ]
        for label, run_id in invalid_cases:
            with self.subTest(case=label):
                result = self._run_startup_verify(run_id)
                self.assertNotEqual(result.returncode, 0)
                self.assertNotEqual(result.returncode, 42)

    def test_invalid_run_id_fails_before_fail_after_readiness_branch(self) -> None:
        for label, run_id in (
            ("short", "abc"),
            ("uppercase", "A" * 32),
            ("unset", None),
        ):
            with self.subTest(case=label):
                result = self._run_startup_verify(run_id, "--fail-after-readiness")
                self.assertNotEqual(result.returncode, 0)
                self.assertNotEqual(result.returncode, 42)


class SuiteHookTests(unittest.TestCase):
    def test_lifecycle_success_writes_proof_and_passing_trx(self) -> None:
        run_id = "11111111111111111111111111111111"
        env_id = "env-success-001"
        tenant_id = "g4t-111111111111"
        with tempfile.TemporaryDirectory() as tmpdir, FakeRespServer() as redis_server:
            workspace = pathlib.Path(tmpdir)
            descriptor = _build_descriptor(
                run_id=run_id,
                environment_id=env_id,
                catalog_instance_id=f"{env_id}-catalog",
                tenant_id=tenant_id,
                redis_endpoint=redis_server.endpoint,
            )
            descriptor_path = _write_descriptor(workspace, run_id, descriptor)
            report_path = workspace / "native-success.trx"
            result = subprocess.run(
                [sys.executable, "-B", str(SUITE_PY)],
                env=_suite_env(
                    descriptor_path=descriptor_path,
                    run_id=run_id,
                    tenant_id=tenant_id,
                    test_name="lifecycle-success",
                    report_path=report_path,
                ),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

            proof_dir = workspace / "suite-proof"
            receipt_path = proof_dir / f"{run_id}.descriptor.json"
            data_path = proof_dir / f"{run_id}.data.json"
            self.assertTrue(receipt_path.is_file())
            self.assertFalse(receipt_path.with_suffix(".tmp").exists())
            self.assertEqual(json.loads(receipt_path.read_text(encoding="utf-8")), descriptor)

            data = json.loads(data_path.read_text(encoding="utf-8"))
            self.assertEqual(
                data,
                {
                    "runId": run_id,
                    "environmentId": env_id,
                    "endpoint": redis_server.endpoint,
                    "persisted": True,
                    "observedValue": run_id,
                    "qualificationCredit": False,
                },
            )

            outcome, counters = _parse_trx_counters(report_path)
            self.assertEqual(outcome, "Completed")
            self.assertEqual(counters, {"total": "1", "passed": "1", "failed": "0"})

            own_key = f"platform-story-2-4-owner-{run_id}"
            self.assertEqual(redis_server.save_count, 1)
            self.assertEqual(redis_server.store[IDENTICAL_KEY], run_id)
            self.assertEqual(redis_server.store[own_key], run_id)
            self.assertEqual(
                redis_server.commands,
                [
                    ("SET", IDENTICAL_KEY, run_id),
                    ("SET", own_key, run_id),
                    ("SAVE",),
                    ("GET", own_key),
                ],
            )

    def test_lifecycle_failure_writes_failing_trx_and_exits_one(self) -> None:
        run_id = "22222222222222222222222222222222"
        env_id = "env-failure-002"
        tenant_id = "g4t-222222222222"
        with tempfile.TemporaryDirectory() as tmpdir, FakeRespServer() as redis_server:
            workspace = pathlib.Path(tmpdir)
            descriptor = _build_descriptor(
                run_id=run_id,
                environment_id=env_id,
                catalog_instance_id=f"{env_id}-catalog",
                tenant_id=tenant_id,
                redis_endpoint=redis_server.endpoint,
            )
            descriptor_path = _write_descriptor(workspace, run_id, descriptor)
            report_path = workspace / "native-failure.trx"
            result = subprocess.run(
                [sys.executable, "-B", str(SUITE_PY)],
                env=_suite_env(
                    descriptor_path=descriptor_path,
                    run_id=run_id,
                    tenant_id=tenant_id,
                    test_name="lifecycle-failure",
                    report_path=report_path,
                ),
                capture_output=True,
                text=True,
                timeout=15,
                check=False,
            )
            self.assertEqual(result.returncode, 1, result.stderr)

            proof_dir = workspace / "suite-proof"
            data = json.loads((proof_dir / f"{run_id}.data.json").read_text(encoding="utf-8"))
            self.assertEqual(data["runId"], run_id)
            self.assertEqual(data["observedValue"], run_id)
            self.assertTrue(data["persisted"])
            self.assertFalse(data["qualificationCredit"])

            outcome, counters = _parse_trx_counters(report_path)
            self.assertEqual(outcome, "Completed")
            self.assertEqual(counters, {"total": "1", "passed": "0", "failed": "1"})
            self.assertEqual(redis_server.save_count, 1)

    def test_lifecycle_timeout_persists_state_and_blocks_without_trx(self) -> None:
        run_id = "33333333333333333333333333333333"
        env_id = "env-timeout-003"
        tenant_id = "g4t-333333333333"
        with tempfile.TemporaryDirectory() as tmpdir, FakeRespServer() as redis_server:
            workspace = pathlib.Path(tmpdir)
            descriptor = _build_descriptor(
                run_id=run_id,
                environment_id=env_id,
                catalog_instance_id=f"{env_id}-catalog",
                tenant_id=tenant_id,
                redis_endpoint=redis_server.endpoint,
            )
            descriptor_path = _write_descriptor(workspace, run_id, descriptor)
            report_path = workspace / "native-timeout.trx"
            proc = subprocess.Popen(
                [sys.executable, "-B", str(SUITE_PY)],
                env=_suite_env(
                    descriptor_path=descriptor_path,
                    run_id=run_id,
                    tenant_id=tenant_id,
                    test_name="lifecycle-timeout",
                    report_path=report_path,
                ),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                proof_dir = workspace / "suite-proof"
                data_path = proof_dir / f"{run_id}.data.json"
                deadline = time.monotonic() + 5.0
                data: dict | None = None
                while time.monotonic() < deadline:
                    if data_path.is_file():
                        try:
                            data = json.loads(data_path.read_text(encoding="utf-8"))
                            break
                        except json.JSONDecodeError:
                            pass
                    if proc.poll() is not None:
                        _, stderr = proc.communicate(timeout=2)
                        self.fail(f"lifecycle-timeout exited prematurely ({proc.returncode}): {stderr}")
                    time.sleep(0.02)

                self.assertIsNotNone(data, "Expected lifecycle-timeout to write data.json before sleeping")
                assert data is not None
                self.assertEqual(data["runId"], run_id)
                self.assertEqual(data["observedValue"], run_id)
                self.assertTrue(data["persisted"])
                self.assertTrue((proof_dir / f"{run_id}.descriptor.json").is_file())
                self.assertEqual(redis_server.save_count, 1)

                with self.assertRaises(subprocess.TimeoutExpired):
                    proc.wait(timeout=0.35)
                self.assertFalse(report_path.exists(), "TRX report must not be written while blocked in timeout")
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait(timeout=5)
                if proc.stdout is not None:
                    proc.stdout.close()
                if proc.stderr is not None:
                    proc.stderr.close()
            self.assertNotEqual(proc.returncode, 0)

    def test_descriptor_isolation_two_peers_with_isolated_resp_servers(self) -> None:
        peer_a_id = "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
        peer_b_id = "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
        with (
            tempfile.TemporaryDirectory() as tmpdir,
            FakeRespServer() as redis_a,
            FakeRespServer() as redis_b,
        ):
            workspace = pathlib.Path(tmpdir)
            peers = [
                (peer_a_id, peer_b_id, "env-peer-a", "g4t-aaaaaaaaaaaa", redis_a),
                (peer_b_id, peer_a_id, "env-peer-b", "g4t-bbbbbbbbbbbb", redis_b),
            ]
            processes: list[tuple[str, str, str, FakeRespServer, pathlib.Path, subprocess.Popen[str]]] = []
            try:
                for run_id, other_id, env_id, tenant_id, server in peers:
                    descriptor = _build_descriptor(
                        run_id=run_id,
                        environment_id=env_id,
                        catalog_instance_id=f"{env_id}-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=server.endpoint,
                    )
                    descriptor_path = _write_descriptor(workspace, run_id, descriptor)
                    report_path = workspace / f"{run_id}.trx"
                    proc = subprocess.Popen(
                        [sys.executable, "-B", str(SUITE_PY)],
                        env=_suite_env(
                            descriptor_path=descriptor_path,
                            run_id=run_id,
                            tenant_id=tenant_id,
                            test_name="descriptor-isolation",
                            report_path=report_path,
                        ),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    processes.append((run_id, other_id, env_id, server, report_path, proc))

                proof_dir = workspace / "suite-proof"
                for run_id, other_id, env_id, server, report_path, proc in processes:
                    _, stderr = proc.communicate(timeout=15)
                    self.assertEqual(proc.returncode, 0, f"Peer {run_id} failed: {stderr}")

                    data = json.loads((proof_dir / f"{run_id}.data.json").read_text(encoding="utf-8"))
                    self.assertEqual(
                        data,
                        {
                            "runId": run_id,
                            "environmentId": env_id,
                            "identicalKey": IDENTICAL_KEY,
                            "observedValue": run_id,
                            "peerRunId": other_id,
                            "peerKeyVisible": False,
                            "endpoint": server.endpoint,
                            "persisted": True,
                            "qualificationCredit": False,
                        },
                    )

                    outcome, counters = _parse_trx_counters(report_path)
                    self.assertEqual(outcome, "Completed")
                    self.assertEqual(counters, {"total": "1", "passed": "1", "failed": "0"})

                    own_key = f"platform-story-2-4-owner-{run_id}"
                    peer_key = f"platform-story-2-4-owner-{other_id}"
                    self.assertEqual(server.save_count, 1)
                    self.assertEqual(server.store, {IDENTICAL_KEY: run_id, own_key: run_id})
                    self.assertIn(("GET", peer_key), server.commands)
            finally:
                for _, _, _, _, _, proc in processes:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=5)

    def test_descriptor_isolation_fails_when_peers_share_resp_store(self) -> None:
        peer_a_id = "cccccccccccccccccccccccccccccccc"
        peer_b_id = "dddddddddddddddddddddddddddddddd"
        with tempfile.TemporaryDirectory() as tmpdir, FakeRespServer() as shared_redis:
            workspace = pathlib.Path(tmpdir)
            procs: list[tuple[str, subprocess.Popen[str]]] = []
            try:
                for run_id, env_id, tenant_id in (
                    (peer_a_id, "env-shared-a", "g4t-cccccccccccc"),
                    (peer_b_id, "env-shared-b", "g4t-dddddddddddd"),
                ):
                    descriptor = _build_descriptor(
                        run_id=run_id,
                        environment_id=env_id,
                        catalog_instance_id=f"{env_id}-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=shared_redis.endpoint,
                    )
                    descriptor_path = _write_descriptor(workspace, run_id, descriptor)
                    report_path = workspace / f"{run_id}.trx"
                    proc = subprocess.Popen(
                        [sys.executable, "-B", str(SUITE_PY)],
                        env=_suite_env(
                            descriptor_path=descriptor_path,
                            run_id=run_id,
                            tenant_id=tenant_id,
                            test_name="descriptor-isolation",
                            report_path=report_path,
                        ),
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                        text=True,
                    )
                    procs.append((run_id, proc))

                for run_id, proc in procs:
                    _, stderr = proc.communicate(timeout=15)
                    self.assertNotEqual(
                        proc.returncode,
                        0,
                        f"Peer {run_id} unexpectedly passed against a shared RESP store",
                    )
                    self.assertIn("AssertionError", stderr)
            finally:
                for _, proc in procs:
                    if proc.poll() is None:
                        proc.kill()
                        proc.wait(timeout=5)

    def test_suite_refuses_mismatched_run_id_or_invalid_descriptor(self) -> None:
        run_id = "eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee"
        tenant_id = "g4t-eeeeeeeeeeee"
        with tempfile.TemporaryDirectory() as tmpdir, FakeRespServer() as redis_server:
            workspace = pathlib.Path(tmpdir)
            cases = [
                (
                    "mismatched-run-id",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-1",
                        catalog_instance_id="env-neg-1-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=redis_server.endpoint,
                    ),
                    "ffffffffffffffffffffffffffffffff",
                ),
                (
                    "non-loopback-redis",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-2",
                        catalog_instance_id="env-neg-2-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint="tcp://192.0.2.10:6379/",
                    ),
                    run_id,
                ),
                (
                    "unready-environment",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-3",
                        catalog_instance_id="env-neg-3-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=redis_server.endpoint,
                        readiness_status="starting",
                    ),
                    run_id,
                ),
                (
                    "unpopulated-candidate",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-4",
                        catalog_instance_id="env-neg-4-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=redis_server.endpoint,
                        candidate={"state": "not-yet-populated"},
                    ),
                    run_id,
                ),
                (
                    "non-baseline-candidate",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-5",
                        catalog_instance_id="env-neg-5-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=redis_server.endpoint,
                        candidate={
                            "state": "populated",
                            "classification": "candidate",
                            "repository": "Hexalith/Hexalith.Platform",
                            "moduleId": "platform-provisioning",
                            "committedRevision": "0" * 40,
                        },
                    ),
                    run_id,
                ),
                (
                    "blank-baseline-reason",
                    _build_descriptor(
                        run_id=run_id,
                        environment_id="env-neg-6",
                        catalog_instance_id="env-neg-6-catalog",
                        tenant_id=tenant_id,
                        redis_endpoint=redis_server.endpoint,
                        candidate={
                            "state": "populated",
                            "classification": "baseline-only",
                            "reason": "   ",
                        },
                    ),
                    run_id,
                ),
            ]
            for label, descriptor, env_run_id in cases:
                with self.subTest(case=label):
                    case_workspace = workspace / label
                    descriptor_path = _write_descriptor(case_workspace, run_id, descriptor)
                    report_path = case_workspace / "report.trx"
                    result = subprocess.run(
                        [sys.executable, "-B", str(SUITE_PY)],
                        env=_suite_env(
                            descriptor_path=descriptor_path,
                            run_id=env_run_id,
                            tenant_id=tenant_id,
                            test_name="lifecycle-success",
                            report_path=report_path,
                        ),
                        capture_output=True,
                        text=True,
                        timeout=15,
                        check=False,
                    )
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(report_path.exists())
            self.assertEqual(redis_server.commands, [])


if __name__ == "__main__":
    unittest.main()
