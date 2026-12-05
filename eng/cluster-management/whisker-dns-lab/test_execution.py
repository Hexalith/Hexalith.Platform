"""Network-free regressions for runner lifecycle and fixture HTTP deadlines."""
import signal
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import runner
from verdict import NOT_PROVEN, PROVEN, REQUIRED_PREFLIGHT
from wire import CASES, MARKER

with patch.dict(sys.modules, {"grpc": SimpleNamespace(ServerInterceptor=object)}):
    # The HTTP fixture tests do not instantiate a gRPC server.
    import fixture


class ScriptedSocket:
    def __init__(self, early_timeout):
        self.now = 0
        self.timeouts = []
        self.sent = []
        self.early_timeout = early_timeout

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return False

    def bind(self, _address):
        pass

    def getsockname(self):
        return "192.0.2.3", 40100

    def settimeout(self, seconds):
        self.timeouts.append(seconds)

    def connect(self, _address):
        self.now = 2_000_000_000

    def sendall(self, request):
        self.sent.append(request)
        self.now = 4_000_000_000

    def recv_into(self, buffer):
        if self.now == 4_000_000_000:
            data = b"HTTP/1.1 500"
            buffer[:len(data)] = data
            self.now = 7_000_000_000
            return len(data)
        if not self.early_timeout:
            self.now = 8_000_000_000
        raise TimeoutError


class FixtureDeadlineTests(unittest.TestCase):
    def test_deadline_is_shared_by_connect_send_and_each_read(self):
        for early_timeout in (False, True):
            with self.subTest(early_timeout=early_timeout):
                raw = ScriptedSocket(early_timeout)
                case = fixture.Fixture("missing-tcp-answer")
                with (patch.object(fixture.socket, "socket", return_value=raw),
                      patch.object(fixture.time, "monotonic_ns", side_effect=lambda: raw.now),
                      patch.object(fixture.time, "time_ns", side_effect=lambda: 10_000_000_000 + raw.now),
                      patch.object(fixture, "write_json") as write):
                    case.trigger(8_000_000_000)
                result = write.call_args.args[1]
                self.assertEqual(raw.timeouts, [8, 6, 4, 1])
                self.assertEqual(len(raw.sent), 1)
                self.assertTrue(result["get_sent"])
                self.assertIsNone(result["status"])
                if early_timeout:
                    self.assertNotIn("deadline_timeout_ns", result)
                    self.assertEqual(case.errors, {"fixture-http-premature-timeout"})
                else:
                    self.assertEqual(result["deadline_timeout_ns"], 18_000_000_000)
                    self.assertEqual(result["completed_ns"], result["deadline_timeout_ns"])
                    self.assertFalse(case.errors)

    def test_complete_response_with_marker_finishes_within_budget(self):
        raw = ScriptedSocket(False)
        case = fixture.Fixture("truncated-udp")
        body = f'{{"source_name":"{MARKER}"}}'.encode()
        payload = f"HTTP/1.1 200 OK\r\nContent-Length: {len(body)}\r\n\r\n".encode() + body

        def recv(buffer):
            buffer[:len(payload)] = payload
            raw.now = 5_000_000_000
            return len(payload)

        with (patch.object(raw, "recv_into", side_effect=recv),
              patch.object(fixture.socket, "socket", return_value=raw),
              patch.object(fixture.time, "monotonic_ns", side_effect=lambda: raw.now),
              patch.object(fixture, "write_json") as write):
            case.trigger(8_000_000_000)
        result = write.call_args.args[1]
        self.assertEqual(len(raw.sent), 1)
        self.assertEqual(result["status"], 200)
        self.assertTrue(result["marker_matches"])
        self.assertNotIn("deadline_timeout_ns", result)
        self.assertFalse(case.errors)


class RunnerTests(unittest.TestCase):
    def test_case_refuses_missing_preflight_and_cleans_up_despite_signal(self):
        def prepare(scratch, _deadline):
            for filename in ("observer.json", "fixture.json", "http.json"):
                (scratch / "report" / filename).write_text("{}")
            return scratch / "tls-backend", scratch / "tls-peer"

        def engine(reason, *_args, **_kwargs):
            if reason == "whisker-start-failed":
                self.fail("Whisker startup must not be attempted after incomplete preflight")
            return ""

        def collect(_path):
            runner.interrupt(signal.SIGTERM, None)
            return {}

        def cleanup(_label, _deadline):
            runner.interrupt(signal.SIGINT, None)
            return True

        ready = {}
        core = {key: True for key in REQUIRED_PREFLIGHT
                if not key.startswith(("observer_", "fixture_")) and key != "capture_no_preflight_errors"}
        for service in ("fixture", "observer"):
            prefix = service + "_"
            ready[service] = {"at_ns": 10, "checks": {
                key.removeprefix(prefix): True for key in REQUIRED_PREFLIGHT if key.startswith(prefix)
                and key != "observer_capture_active"
            }}
        with (tempfile.TemporaryDirectory() as work,
              patch.object(runner.time, "monotonic", return_value=100),
              patch.object(runner, "interrupt_pending", False),
              patch.object(runner, "populate_tls", side_effect=prepare) as tls,
              patch.object(runner, "dc", side_effect=engine) as docker,
              patch.object(runner, "wait_file", side_effect=(ready["fixture"], ready["observer"])),
              patch.object(runner, "check_docker", return_value=core),
              patch.object(runner, "read", side_effect=collect),
              patch.object(runner, "cleanup", side_effect=cleanup) as remove,
              runner.defer_interruption()):
            root = Path(work)
            result = runner.case("truncated-udp", root / "case", root / "deps", {})
            tls.assert_called_once_with(root / "case", 100 + runner.STARTUP)
            self.assertEqual(docker.call_args_list[0].kwargs["deadline"], 100 + runner.STARTUP)
            remove.assert_called_once()
            self.assertTrue(result["cleanup_verified"])
            self.assertTrue(result["interrupted"])
            self.assertFalse(result["backend_started"])
            self.assertIn("lab-interrupted", result["errors"])
            self.assertIn("preflight-check-failed", result["errors"])

    def test_all_openssl_calls_use_the_case_startup_deadline(self):
        def openssl(_reason, args, **_kwargs):
            for flag in ("-out", "-keyout"):
                if flag in args:
                    args[args.index(flag) + 1].write_text("fixture")

        with (tempfile.TemporaryDirectory() as work,
              patch.object(runner, "command", side_effect=openssl) as command):
            runner.populate_tls(Path(work), 47.0)
        self.assertEqual(command.call_count, 8)
        self.assertTrue(all(call.kwargs == {"deadline": 47.0} for call in command.call_args_list))

    def test_untracked_case_cannot_claim_verified_cleanup(self):
        with tempfile.TemporaryDirectory() as work:
            scratch, output = Path(work) / "scratch", Path(work) / "output"
            with (patch.object(sys, "argv", ["runner.py", str(output)]),
                  patch.object(runner, "scratch_path", return_value=scratch),
                  patch.object(runner, "command", side_effect=("revision", "")),
                  patch.object(runner, "fixture_identity", return_value={}),
                  patch.object(runner, "stage", return_value=scratch / "deps"),
                  patch.object(runner, "case", side_effect=runner.Interrupted("lab-interrupted")),
                  patch("builtins.print")):
                self.assertEqual(runner.main(), 1)
            untracked = runner.read(output / "normal-udp.json")
            not_started = runner.read(output / "truncated-udp.json")
            self.assertIsNone(untracked["executed"])
            self.assertIsNone(untracked["cleanup_verified"])
            self.assertEqual(untracked["disposition"]["reason"], "case-uncollected")
            self.assertIs(not_started["executed"], False)
            self.assertIs(runner.read(output / "summary.json")["cleanup_verified"], False)

    def test_only_complete_passing_case_set_proves_fallback(self):
        def case(name, passed=True):
            return {"case": name, "disposition": {"pass": passed, "verdict": NOT_PROVEN},
                    "cleanup_verified": True}

        for results, expected in (
            ([case(name) for name in CASES], PROVEN),
            ([case(CASES[0], False), case(CASES[1]), case(CASES[2])], NOT_PROVEN),
            ([case(CASES[1]), case(CASES[1]), case(CASES[2])], NOT_PROVEN),
        ):
            with (self.subTest(expected=expected), tempfile.TemporaryDirectory() as work,
                  patch("builtins.print")):
                output = Path(work)
                runner.summary([], results, [], {}, output)
                summary = runner.read(output / "summary.json")
                self.assertEqual(summary["verdict"], expected)
                self.assertTrue(all(item["verdict"] == NOT_PROVEN for item in summary["cases"].values()))


if __name__ == "__main__":
    unittest.main()
