import datetime as dt
import errno
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_network_denial_capture as denial


class NetworkDenialCaptureTests(unittest.TestCase):
    def setUp(self):
        self.end = denial.native.timestamp() + dt.timedelta(minutes=5)
        self.pub_scope = denial.scope("independent-public")
        self.priv_scope = denial.scope("private-non-allowlisted")

    def test_public_nxdomain_with_passing_positive_control_establishes_dns_absence(self):
        events = []

        def query_dns(host, timeout):
            events.append(("dns", host))
            self.assertLessEqual(timeout, denial.DNS_TIMEOUT)
            if host == "example.com":
                return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
            self.assertEqual(host, denial.HOST)
            return {"exitCode": 0, "status": "NXDOMAIN", "answers": [], "cnames": []}

        def fetch_https(ip, host, path, timeout):
            events.append(("https", ip, host, path))
            self.assertEqual((ip, host, path), ("93.184.216.34", "example.com", "/"))
            self.assertLessEqual(timeout, denial.HTTP_TIMEOUT)
            return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca",
                    "httpStatus": 200, "bytes": 128, "responseSha256": "0" * 64}

        def keep(name, rec):
            events.append(("keep", name))

        outcome = denial.collect(self.pub_scope, self.end, query_dns, fetch_https, keep)
        self.assertEqual(events, [
            ("dns", "example.com"),
            ("keep", "control-dns.json.age"),
            ("https", "93.184.216.34", "example.com", "/"),
            ("keep", "control-https.json.age"),
            ("dns", denial.HOST),
            ("keep", "target-dns.json.age"),
        ])
        self.assertTrue(outcome["positiveControlPassed"])
        self.assertTrue(outcome["denialEstablished"])
        self.assertEqual(outcome["dnsOutcome"], "nxdomain")
        self.assertEqual(outcome["routeOutcome"], "not-attempted-dns-absent")
        self.assertFalse(outcome["targetHttpAttempted"])
        self.assertEqual(outcome["targetHttpRequests"], 0)

    def test_public_no_answer_establishes_dns_absence_without_http(self):
        http_calls = []

        def query_dns(host, timeout):
            if host == "example.com":
                return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
            return {"exitCode": 0, "status": "NOERROR", "answers": [], "cnames": []}

        def fetch_https(ip, host, path, timeout):
            http_calls.append((ip, host, path))
            return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}

        outcome = denial.collect(self.pub_scope, self.end, query_dns, fetch_https, lambda n, r: None)
        self.assertEqual(outcome["dnsOutcome"], "no-answer")
        self.assertTrue(outcome["denialEstablished"])
        self.assertEqual(http_calls, [("93.184.216.34", "example.com", "/")])

    def test_failed_positive_control_stops_before_touching_target(self):
        queried = []

        def query_dns(host, timeout):
            queried.append(host)
            return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}

        def fetch_https(ip, host, path, timeout):
            return {"routeOutcome": "connect-timeout", "tlsOutcome": "not-reached", "httpStatus": None}

        with self.assertRaisesRegex(ValueError, "positive-control-https-failed"):
            denial.collect(self.pub_scope, self.end, query_dns, fetch_https, lambda n, r: None)
        self.assertEqual(queried, ["example.com"])

    def test_target_dns_timeout_or_servfail_is_inconclusive_not_denial(self):
        for bad in (
            {"exitCode": 9, "status": "TIMEOUT", "answers": [], "cnames": []},
            {"exitCode": 0, "status": "SERVFAIL", "answers": [], "cnames": []},
            {"exitCode": 0, "status": "REFUSED", "answers": [], "cnames": []},
        ):
            with self.subTest(status=bad["status"]):
                def query_dns(host, timeout, res=bad):
                    if host == "example.com":
                        return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
                    return res

                def fetch_https(ip, host, path, timeout):
                    return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}

                with self.assertRaisesRegex(ValueError, "target-dns-inconclusive"):
                    denial.collect(self.pub_scope, self.end, query_dns, fetch_https, lambda n, r: None)

    def test_public_vantage_refuses_private_or_cgnat_resolved_target(self):
        for bad_ip in ("10.250.28.2", "192.168.1.30", "100.64.0.1", "127.0.0.1"):
            with self.subTest(ip=bad_ip):
                http_calls = []

                def query_dns(host, timeout, target_ip=bad_ip):
                    if host == "example.com":
                        return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
                    return {"exitCode": 0, "status": "NOERROR", "answers": [target_ip], "cnames": []}

                def fetch_https(ip, host, path, timeout):
                    http_calls.append((ip, host, path))
                    return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}

                with self.assertRaisesRegex(ValueError, "resolved-address-outside-policy"):
                    denial.collect(self.pub_scope, self.end, query_dns, fetch_https, lambda n, r: None)
                self.assertEqual(http_calls, [("93.184.216.34", "example.com", "/")])

    def test_private_non_allowlisted_network_refusal_records_route_denial(self):
        recorded = []

        def query_dns(host, timeout):
            if host == "example.com":
                return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
            return {"exitCode": 0, "status": "NOERROR", "answers": ["10.250.28.2"], "cnames": []}

        def fetch_https(ip, host, path, timeout):
            if host == "example.com":
                return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}
            return {"routeOutcome": "connect-timeout", "tlsOutcome": "not-reached", "httpStatus": None}

        outcome = denial.collect(self.priv_scope, self.end, query_dns, fetch_https, lambda n, r: recorded.append((n, r)))
        self.assertTrue(outcome["denialEstablished"])
        self.assertEqual(outcome["dnsOutcome"], "resolved")
        self.assertEqual(outcome["routeOutcome"], "connect-timeout")
        self.assertEqual(outcome["tlsOutcome"], "not-reached")
        self.assertEqual(outcome["targetHttpRequests"], 1)
        self.assertEqual([n for n, _ in recorded], [
            "control-dns.json.age", "control-https.json.age", "target-dns.json.age", "target-get-01.json.age"
        ])

    def test_tls_failure_is_not_treated_as_network_denial(self):
        recorded = []

        def query_dns(host, timeout):
            if host == "example.com":
                return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
            return {"exitCode": 0, "status": "NOERROR", "answers": ["10.250.28.2"], "cnames": []}

        def fetch_https(ip, host, path, timeout):
            if host == "example.com":
                return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}
            return {"routeOutcome": "tcp-connected", "tlsOutcome": "tls-verification-failed", "httpStatus": None}

        with self.assertRaisesRegex(ValueError, "target-tls-failure-not-denial"):
            denial.collect(self.priv_scope, self.end, query_dns, fetch_https, lambda n, r: recorded.append((n, r)))
        self.assertEqual(recorded[-1][0], "target-get-01.json.age")
        self.assertEqual(recorded[-1][1]["tlsOutcome"], "tls-verification-failed")

    def test_unexpected_reachable_http_surface_stops_and_retains_receipt(self):
        for status in (200, 302, 401, 403):
            with self.subTest(status=status):
                recorded = []

                def query_dns(host, timeout):
                    if host == "example.com":
                        return {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []}
                    return {"exitCode": 0, "status": "NOERROR", "answers": ["10.250.28.2"], "cnames": []}

                def fetch_https(ip, host, path, timeout, code=status):
                    if host == "example.com":
                        return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": 200, "bytes": 10}
                    return {"routeOutcome": "tcp-connected", "tlsOutcome": "verified-system-ca", "httpStatus": code, "bytes": 2}

                with self.assertRaisesRegex(ValueError, "unexpected-reachable-management-surface"):
                    denial.collect(self.priv_scope, self.end, query_dns, fetch_https, lambda n, r: recorded.append((n, r)))
                self.assertEqual(recorded[-1][0], "target-get-01.json.age")
                self.assertEqual(recorded[-1][1]["httpStatus"], status)

    def test_parse_dig_output_handles_answers_nxdomain_and_timeout(self):
        ok_out = (
            ";; Got answer:\n"
            ";; ->>HEADER<<- opcode: QUERY, status: NOERROR, id: 1234\n"
            ";; ANSWER SECTION:\n"
            "example.com.\t\t300\tIN\tA\t93.184.216.34\n"
        )
        parsed = denial.parse_dig_output(0, ok_out)
        self.assertEqual(parsed, {"exitCode": 0, "status": "NOERROR", "answers": ["93.184.216.34"], "cnames": []})

        nx_out = ";; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 5678\n"
        self.assertEqual(denial.parse_dig_output(0, nx_out)["status"], "NXDOMAIN")
        self.assertEqual(denial.parse_dig_output(9, ";; connection timed out; no servers could be reached\n")["status"], "TIMEOUT")

    def test_control_host_and_path_validation(self):
        self.assertEqual(denial.validate_control("Example.COM.", "/"), ("example.com", "/"))
        for bad_host in ("hexalith.com", "rancher.mgmt.hexalith.com", "a.hexalith.com", "rancher.example.com", "bad host"):
            with self.subTest(bad_host=bad_host):
                with self.assertRaises(ValueError):
                    denial.validate_control(bad_host, "/")
        for bad_path in ("no-slash", "/../secret", "/a b"):
            with self.subTest(bad_path=bad_path):
                with self.assertRaises(ValueError):
                    denial.validate_control("example.com", bad_path)

    def test_isolation_posture_rejects_proxy_hosts_vpn_and_mgmt_route(self):
        fake_links = json.dumps([{"ifname": "lo"}, {"ifname": "eth0"}]).encode()
        fake_routes = json.dumps([{"dst": "default", "dev": "eth0"}]).encode()
        fake_win = {
            "hostsMentionsRancher": False, "hostsMentionsHexalith": False, "specificMgmtRoute": False,
            "vpnConnectedCount": 0, "upVpnAdapterCount": 0, "proxyEnabled": False, "autoConfigUrlSet": False,
            "dnsSuffixMentionsHexalith": False, "nrptMentionsHexalith": False,
            "upAdapterCategories": ["virtual", "wifi"],
            "pinnedRancherCaInCurrentUserRoot": 0, "pinnedRancherCaInLocalMachineRoot": 0,
        }

        def make_run(links=fake_links, routes=fake_routes):
            def _run(cmd, **kwargs):
                class Proc:
                    stdout = links if "link" in cmd else routes
                return Proc()
            return _run

        with (
            patch.dict(os.environ, {"https_proxy": "http://127.0.0.1:8080"}, clear=False),
            self.assertRaisesRegex(ValueError, "proxy-env-var-set"),
        ):
            denial.collect_isolation_posture("/usr/sbin/ip")

        clean_env = {k: v for k, v in os.environ.items() if k.lower() not in denial.PROXY_ENV_KEYS}
        with (
            patch.dict(os.environ, clean_env, clear=True),
            patch.object(Path, "read_text", side_effect=["127.0.0.1 localhost\n10.250.28.2 rancher.mgmt.hexalith.com\n"]),
            self.assertRaisesRegex(ValueError, "hosts-override-present"),
        ):
            denial.collect_isolation_posture("/usr/sbin/ip")

        vpn_links = json.dumps([{"ifname": "lo"}, {"ifname": "eth0"}, {"ifname": "wg0"}]).encode()
        with (
            patch.dict(os.environ, clean_env, clear=True),
            patch.object(Path, "read_text", side_effect=["127.0.0.1 localhost\n", "nameserver 1.1.1.1\n"]),
            patch.object(denial.subprocess, "run", side_effect=make_run(links=vpn_links)),
            self.assertRaisesRegex(ValueError, "vpn-interface-present"),
        ):
            denial.collect_isolation_posture("/usr/sbin/ip")

        mgmt_routes = json.dumps([{"dst": "default", "dev": "eth0"}, {"dst": "10.250.28.0/29", "dev": "eth0"}]).encode()
        with (
            patch.dict(os.environ, clean_env, clear=True),
            patch.object(Path, "read_text", side_effect=["127.0.0.1 localhost\n", "nameserver 1.1.1.1\n"]),
            patch.object(denial.subprocess, "run", side_effect=make_run(routes=mgmt_routes)),
            self.assertRaisesRegex(ValueError, "specific-mgmt-route-present"),
        ):
            denial.collect_isolation_posture("/usr/sbin/ip")

        bad_win = {**fake_win, "pinnedRancherCaInCurrentUserRoot": 1}
        with (
            patch.dict(os.environ, clean_env, clear=True),
            patch.object(Path, "read_text", side_effect=["127.0.0.1 localhost\n", "nameserver 1.1.1.1\n"]),
            patch.object(denial.subprocess, "run", side_effect=make_run()),
            patch.object(denial, "is_wsl", return_value=True),
            patch.object(denial, "windows_host_posture", return_value=bad_win),
            self.assertRaisesRegex(ValueError, "windows-host-not-isolated"),
        ):
            denial.collect_isolation_posture("/usr/sbin/ip")

        with (
            patch.dict(os.environ, clean_env, clear=True),
            patch.object(Path, "read_text", side_effect=["127.0.0.1 localhost\n", "nameserver 1.1.1.1\n"]),
            patch.object(denial.subprocess, "run", side_effect=make_run()),
            patch.object(denial, "is_wsl", return_value=True),
            patch.object(denial, "windows_host_posture", return_value=fake_win),
        ):
            posture = denial.collect_isolation_posture("/usr/sbin/ip")
            self.assertEqual(posture["boundResolver"], "1.1.1.1")
            self.assertEqual(posture["windowsHost"]["upAdapterCategories"], ["virtual", "wifi"])

    def test_classify_connect_errors(self):
        self.assertEqual(denial.classify_connect_error(TimeoutError()), "connect-timeout")
        self.assertEqual(denial.classify_connect_error(ConnectionRefusedError()), "connection-refused")
        self.assertEqual(denial.classify_connect_error(OSError(errno.ENETUNREACH, "no net")), "network-unreachable")
        self.assertEqual(denial.classify_connect_error(OSError(errno.EHOSTUNREACH, "no host")), "host-unreachable")

    def test_unsigned_attempt_never_loads_live_inputs_or_runs_network(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work).resolve()
            root.chmod(0o700)
            directory = root / "s428-rancher-denial-fixture"
            directory.mkdir(mode=0o700)
            approval = directory / "approval.json"
            approval.write_bytes(b"{}")
            approval.chmod(0o600)
            with (
                patch.object(denial, "local_inputs") as inputs,
                patch.object(denial, "dns_query") as qdns,
                patch.object(denial, "https_get") as hget,
            ):
                rc = denial.main([
                    "execute",
                    "--vantage", "independent-public",
                    "--request-dir", str(directory),
                    "--custody", "unused",
                    "--age", "unused",
                ])
                self.assertEqual(rc, 1)
                inputs.assert_not_called()
                qdns.assert_not_called()
                hget.assert_not_called()
                self.assertFalse((directory / "evidence").exists())


if __name__ == "__main__":
    unittest.main()
