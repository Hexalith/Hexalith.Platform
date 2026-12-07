import datetime as dt
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import rancher_admin_access_capture as admin


CLUSTER_OK = json.dumps(
    {
        "id": admin.IMPORTED_CLUSTER_ID,
        "name": admin.IMPORTED_CLUSTER_NAME,
        "state": "active",
        "driver": "imported",
        "version": {"gitVersion": "v1.36.7"},
    }
).encode("utf-8")

NODES_OK = json.dumps(
    {
        "data": [
            {
                "nodeName": admin.EXPECTED_NODE_NAME,
                "hostname": admin.EXPECTED_NODE_NAME,
                "state": "active",
            }
        ]
    }
).encode("utf-8")

KUBE_SYSTEM_OK = json.dumps(
    {
        "kind": "Namespace",
        "metadata": {
            "name": "kube-system",
            "uid": admin.WORKLOAD_KUBE_SYSTEM_UID,
        },
    }
).encode("utf-8")

SAMPLE_TOKEN = "token-abc12:9f8e7d6c5b4a3210abcdef"


class AdminAccessCaptureTests(unittest.TestCase):
    def setUp(self):
        self.end = admin.native.timestamp() + dt.timedelta(minutes=5)

    def test_scope_pins_expected_origins_routes_and_non_native_boundary(self):
        sc = admin.scope()
        self.assertEqual(sc["vantage"], "allowlisted-workstation-administrator")
        self.assertEqual(sc["origin"], "https://rancher.mgmt.hexalith.com")
        self.assertEqual(sc["keycloakIssuer"], "https://auth.tache.ai/realms/tache")
        self.assertEqual(sc["keycloakClientId"], "rancher-mgmt")
        self.assertEqual(sc["keycloakMfaFlow"], "Browser with 2FA")
        self.assertEqual(sc["requests"], list(admin.ROUTES))
        self.assertEqual(sc["maxRequests"], 3)
        self.assertFalse(sc["followRedirects"])
        self.assertFalse(sc["exportCredentials"])
        self.assertTrue(sc["sendSessionCookie"])
        self.assertTrue(sc["proxySuccessIsNotNativeAccessProof"])

    def test_parse_session_cookie_accepts_raw_or_prefixed_and_rejects_injection(self):
        self.assertEqual(admin.parse_session_cookie(SAMPLE_TOKEN), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie(f"  R_SESS={SAMPLE_TOKEN}\n"), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie(f'"{SAMPLE_TOKEN}"'), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie(f"R_SESS\t{SAMPLE_TOKEN}"), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie(SAMPLE_TOKEN.replace(":", "%3A")), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie(f"\x1b[200~{SAMPLE_TOKEN}\x1b[201~"), SAMPLE_TOKEN)
        self.assertEqual(admin.parse_session_cookie("token-abc12:secret_with-dash_12345"), "token-abc12:secret_with-dash_12345")
        for bad in (
            "",
            "   ",
            "short",
            f"{SAMPLE_TOKEN}; Path=/",
            f"{SAMPLE_TOKEN}\r\nX-Injected: 1",
            "Bearer " + SAMPLE_TOKEN,
            None,
        ):
            with self.assertRaises(ValueError):
                admin.parse_session_cookie(bad)

    def test_exact_three_authenticated_gets_keep_receipts_in_order(self):
        events = []
        payloads = {
            admin.ROUTES[0]: CLUSTER_OK,
            admin.ROUTES[1]: NODES_OK,
            admin.ROUTES[2]: KUBE_SYSTEM_OK,
        }

        def get(path, timeout):
            events.append(("get", path))
            self.assertLessEqual(timeout, admin.TIMEOUT)
            return 200, "application/json; charset=utf-8", None, payloads[path]

        def keep(i, rec):
            self.assertEqual(rec["ordinal"], i)
            self.assertEqual(rec["method"], "GET")
            self.assertTrue(rec["sessionCookieSent"])
            self.assertFalse(rec["sessionCookieRecorded"])
            self.assertNotIn(SAMPLE_TOKEN, json.dumps(rec))
            events.append(("readback", rec["path"]))

        result = admin.collect(self.end, get, keep, SAMPLE_TOKEN)
        self.assertEqual(events, [(step, path) for path in admin.ROUTES for step in ("get", "readback")])
        self.assertEqual(result[admin.ROUTES[0]]["clusterId"], "c-ncwst")
        self.assertEqual(result[admin.ROUTES[0]]["state"], "active")
        self.assertEqual(result[admin.ROUTES[1]]["nodeName"], "node1")
        self.assertEqual(result[admin.ROUTES[1]]["nodeState"], "active")
        self.assertEqual(result[admin.ROUTES[2]]["kubeSystemUid"], admin.WORKLOAD_KUBE_SYSTEM_UID)
        self.assertTrue(result[admin.ROUTES[2]]["proxySuccessIsNotNativeAccessProof"])

    def test_redirect_or_auth_failure_is_retained_and_stops_immediately(self):
        recorded = []

        def get(path, timeout):
            self.assertEqual(path, admin.ROUTES[0])
            return 302, "text/html", "https://auth.tache.ai/login", b""

        with self.assertRaisesRegex(ValueError, "admin-endpoint-unexpected-status"):
            admin.collect(self.end, get, lambda i, rec: recorded.append(rec), SAMPLE_TOKEN)
        self.assertEqual(len(recorded), 1)
        self.assertEqual(recorded[0]["httpStatus"], 302)

    def test_echoed_session_token_in_response_refuses_before_writing_receipt(self):
        recorded = []
        leaked = json.dumps({"echo": SAMPLE_TOKEN}).encode("utf-8")

        def get(path, timeout):
            return 200, "application/json", None, leaked

        with self.assertRaisesRegex(ValueError, "session-cookie-leaked-in-receipt"):
            admin.collect(self.end, get, lambda i, rec: recorded.append(rec), SAMPLE_TOKEN)
        self.assertEqual(recorded, [])

    def test_wrong_cluster_node_or_kube_system_uid_fails_closed(self):
        bad_cluster = json.dumps({"id": "c-other", "name": "hexalith-node1", "state": "active", "driver": "imported"}).encode()
        with self.assertRaisesRegex(ValueError, "unexpected-imported-cluster-state"):
            admin.validate_route_payload(admin.ROUTES[0], bad_cluster)

        bad_nodes = json.dumps({"data": [{"nodeName": "node1", "state": "unavailable"}]}).encode()
        with self.assertRaisesRegex(ValueError, "expected-active-node-missing"):
            admin.validate_route_payload(admin.ROUTES[1], bad_nodes)

        bad_uid = json.dumps({"kind": "Namespace", "metadata": {"name": "kube-system", "uid": "wrong-uid"}}).encode()
        with self.assertRaisesRegex(ValueError, "unexpected-proxy-kube-system-identity"):
            admin.validate_route_payload(admin.ROUTES[2], bad_uid)

    def test_browser_mfa_attestation_requires_explicit_yes_for_all_three_checks(self):
        answers = iter(["yes", "yes", "yes"])
        att = admin.collect_browser_mfa_attestation(self.end, prompt_fn=lambda _: next(answers))
        self.assertEqual(att["administrativeMutations"], 0)
        self.assertEqual(att["keycloakIssuer"], admin.KEYCLOAK_ISSUER)
        self.assertTrue(all(att["attestations"].values()))

        bad_answers = iter(["yes", "no", "yes"])
        with self.assertRaisesRegex(ValueError, "browser-mfa-attestation-refused:keycloakMfaCompleted"):
            admin.collect_browser_mfa_attestation(self.end, prompt_fn=lambda _: next(bad_answers))

    def test_windows_trust_posture_enforces_exact_current_user_only_root(self):
        ok_out = json.dumps(
            {
                "currentUserRootMatchCount": 1,
                "localMachineRootMatchCount": 0,
            }
        )
        with (
            patch.object(admin.shutil, "which", return_value="/bin/true"),
            patch.object(admin.subprocess, "run") as mock_run,
        ):
            mock_run.return_value.stdout = ok_out
            posture = admin.windows_trust_posture(admin.PINNED_CA_DER_SHA256)
            self.assertEqual(posture["currentUserRootMatchCount"], 1)
            self.assertEqual(posture["localMachineRootMatchCount"], 0)

            mock_run.return_value.stdout = json.dumps(
                {"currentUserRootMatchCount": 0, "localMachineRootMatchCount": 0}
            )
            with self.assertRaisesRegex(ValueError, "windows-rancher-trust-store-mismatch"):
                admin.windows_trust_posture(admin.PINNED_CA_DER_SHA256)

    def test_unsigned_attempt_never_loads_live_inputs_or_fetches(self):
        with tempfile.TemporaryDirectory() as work:
            directory = Path(work).resolve() / "s428-rancher-admin-fixture"
            directory.mkdir(mode=0o700)
            approval = directory / "approval.json"
            approval.write_bytes(b"{}")
            approval.chmod(0o600)
            with (
                patch.object(admin, "local_inputs") as inputs,
                patch.object(admin, "fetch") as fetch,
                patch.object(admin, "verify_live_tls") as tls_check,
            ):
                result = admin.main(
                    [
                        "execute",
                        "--request-dir",
                        str(directory),
                        "--custody",
                        "unused",
                        "--age",
                        "unused",
                        "--ca",
                        "unused",
                    ]
                )
                self.assertEqual(result, 1)
                inputs.assert_not_called()
                fetch.assert_not_called()
                tls_check.assert_not_called()
                self.assertFalse((directory / "evidence").exists())

    def test_expired_window_stops_before_any_get(self):
        fetched = []

        def get(path, timeout):
            fetched.append(path)
            return 200, "application/json", None, CLUSTER_OK

        with self.assertRaisesRegex(ValueError, "approval-window-closed"):
            admin.collect(admin.native.timestamp(), get, lambda i, rec: None, SAMPLE_TOKEN)
        self.assertEqual(fetched, [])


if __name__ == "__main__":
    unittest.main()
