#!/usr/bin/env python3
"""Offline unit tests for rancher_auth_outage_closeout_capture.py."""

from __future__ import annotations

import copy
from pathlib import Path
import struct
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import rancher_auth_outage_closeout_capture as cap
from rancher_image_scan_binding import BindingError


def good_sole_admin_inputs() -> tuple:
    users = [
        {"metadata": {"name": cap.SOLE_ADMIN_RANCHER_USER_ID}, "enabled": True, "principalIds": [cap.SOLE_ADMIN_KEYCLOAK_PRINCIPAL]},
        {"metadata": {"name": "user-4x8g2"}, "username": "admin", "enabled": False, "principalIds": ["local://user-4x8g2"]},
        {"metadata": {"name": "u-system"}, "enabled": True, "principalIds": ["system://fleet"]},
    ]
    grbs = [{"globalRoleName": "admin", "userName": cap.SOLE_ADMIN_RANCHER_USER_ID}]
    auth_cfg = {
        "enabled": True,
        "accessMode": "restricted",
        "allowedPrincipalIds": [cap.SOLE_ADMIN_KEYCLOAK_PRINCIPAL],
        "groupSearchEnabled": False,
    }
    hide_feat = {"spec": {"value": True}}
    tokens = [{"metadata": {"name": "kubeconfig-u-1"}, "authProvider": "keycloakoidc", "userId": cap.SOLE_ADMIN_RANCHER_USER_ID, "expired": False}]
    return users, grbs, auth_cfg, hide_feat, tokens, 200, b"pong"


def good_unentitled_inputs() -> tuple:
    pos = {
        "rancherPingHttp": 200,
        "rancherPublicAuthProvidersHttp": 200,
        "mgmtK3sAdminApiHttp": 200,
        "workloadAdminApiHttp": 200,
    }
    probes = {p["id"]: 401 for p in cap.RANCHER_FORBIDDEN_PROBES}
    probes["production-proxy-access"] = 403
    principals = {
        p["category"]: {
            "rancherHttpProbes": dict(probes),
            "directK8sForbiddenProbeHttp": 403,
        }
        for p in cap.UNENTITLED_PRINCIPALS
    }
    sars = {
        p["category"]: {c["id"]: False for c in cap.MGMT_SAR_CHECKS}
        for p in cap.UNENTITLED_PRINCIPALS
    }
    sars["sole-admin-positive-control"] = {c["id"]: True for c in cap.MGMT_SAR_CHECKS}
    return pos, principals, sars


def good_outage_input() -> dict:
    return {
        "preOutageKeycloakReachableFromRancherPod": True,
        "keycloakUnreachableFromRancherPod": True,
        "publicAuthProviders": ["keycloakoidc"],
        "localProviderGetHttp": 404,
        "localApiLoginPostHttp": 404,
        "localCliLoginPostHttp": 404,
        "oidcCliLoginPostHttp": 500,
        "unauthClustersHttp": 401,
        "unauthProxyHttp": 403,
        "publicDnsDuringOutage": {
            "resolver": "1.1.1.1",
            "positiveControlRcode": "NOERROR",
            "positiveControlAnswers": 2,
            "rancherRcode": "NXDOMAIN",
            "rancherAnswers": 0,
        },
        "directNativeNode1Maintenance": {
            "kubeSystemUid": cap.WORKLOAD_KUBE_SYSTEM_UID,
            "createHttp": 201,
            "readbackHttp": 200,
            "patchHttp": 200,
            "patchVerified": True,
            "deleteHttp": 200,
            "postDeleteGetHttp": 404,
        },
        "independentNativeMgmtK3sNodeReady": True,
        "independentNativeMgmtK3sUidMatched": True,
    }


def good_recovery_input() -> dict:
    return {
        "outageBlockRuleRemoved": True,
        "keycloakReachableFromRancherPodAfterRestore": True,
        "postOutageAdminClusterGetHttp": 200,
        "postOutageClusterState": "active",
        "postOutageFreshKeycloakTokenObserved": True,
        "revokedTokenProbeHttp": 401,
        "remainingUserLocalTokenCount": 0,
    }


class AuthOutageCloseoutCaptureTests(unittest.TestCase):
    def test_scope_invariants_and_zero_standing_mutations(self) -> None:
        sc = cap.scope()
        self.assertEqual(sc["story"], "4.28")
        self.assertEqual(sc["namespace"], cap.NAMESPACE)
        self.assertEqual(sc["budgets"]["standingMutations"], 0)
        self.assertEqual(sc["budgets"]["credentialsExported"], 0)
        self.assertEqual([p["category"] for p in sc["unentitledPrincipals"]], ["staging", "workload-service", "executor"])

    def test_sole_admin_invariant_positive_and_negative(self) -> None:
        ok = cap.evaluate_sole_admin_invariant(*good_sole_admin_inputs())
        self.assertTrue(ok["passed"])
        self.assertFalse(ok["deputyPresent"])

        # Extra enabled human user (deputy) fails closed
        users, grbs, auth_cfg, hide_feat, tokens, st, body = good_sole_admin_inputs()
        users.append({"metadata": {"name": "u-deputy"}, "enabled": True, "principalIds": ["keycloakoidc_user://deputy"]})
        bad_deputy = cap.evaluate_sole_admin_invariant(users, grbs, auth_cfg, hide_feat, tokens, st, body)
        self.assertFalse(bad_deputy["passed"])
        self.assertTrue(bad_deputy["deputyPresent"])

        # Unrestricted accessMode fails closed
        users, grbs, auth_cfg, hide_feat, tokens, st, body = good_sole_admin_inputs()
        auth_cfg["accessMode"] = "unrestricted"
        self.assertFalse(cap.evaluate_sole_admin_invariant(users, grbs, auth_cfg, hide_feat, tokens, st, body)["passed"])

        # Active user local token fails closed
        users, grbs, auth_cfg, hide_feat, tokens, st, body = good_sole_admin_inputs()
        tokens.append({"metadata": {"name": "tok-local"}, "authProvider": "local", "userId": cap.SOLE_ADMIN_RANCHER_USER_ID, "expired": False})
        self.assertFalse(cap.evaluate_sole_admin_invariant(users, grbs, auth_cfg, hide_feat, tokens, st, body)["passed"])

    def test_unentitled_denials_positive_and_negative(self) -> None:
        ok = cap.evaluate_unentitled_denials(*good_unentitled_inputs())
        self.assertTrue(ok["passed"])

        # Staging principal returning 200 on generateKubeconfig fails closed
        pos, principals, sars = good_unentitled_inputs()
        principals["staging"]["rancherHttpProbes"]["production-kubeconfig-issuance"] = 200
        self.assertFalse(cap.evaluate_unentitled_denials(pos, principals, sars)["passed"])

        # Direct K8s returning 401 instead of authenticated 403 fails closed
        pos, principals, sars = good_unentitled_inputs()
        principals["executor"]["directK8sForbiddenProbeHttp"] = 401
        self.assertFalse(cap.evaluate_unentitled_denials(pos, principals, sars)["passed"])

        # SAR allowing workload principal fails closed
        pos, principals, sars = good_unentitled_inputs()
        sars["workload-service"]["create-globalrolebinding"] = True
        self.assertFalse(cap.evaluate_unentitled_denials(pos, principals, sars)["passed"])

    def test_outage_drill_evaluator_positive_and_negative(self) -> None:
        ok = cap.evaluate_outage_drill(good_outage_input())
        self.assertTrue(ok["passed"])

        # Missing pre-outage pod OIDC baseline fails closed
        bad_pre = copy.deepcopy(good_outage_input())
        bad_pre["preOutageKeycloakReachableFromRancherPod"] = False
        self.assertFalse(cap.evaluate_outage_drill(bad_pre)["passed"])

        # RANCHER_POD_OIDC_CMD must not pass env assignment directly to sudo -n,
        # must unset SSL_CERT_DIR/SSL_CERT_FILE so curl verifies against the container's public CA bundle,
        # and must never disable TLS verification.
        self.assertNotIn("sudo -n KUBECONFIG=", cap.RANCHER_POD_OIDC_CMD)
        self.assertIn("--kubeconfig /etc/rancher/k3s/k3s.yaml", cap.RANCHER_POD_OIDC_CMD)
        self.assertIn("env -u SSL_CERT_DIR -u SSL_CERT_FILE curl -fsS", cap.RANCHER_POD_OIDC_CMD)
        self.assertNotIn(" -k ", cap.RANCHER_POD_OIDC_CMD)
        self.assertNotIn("--insecure", cap.RANCHER_POD_OIDC_CMD)
        self.assertIn("s428_outage_drill", cap.OUTAGE_BLOCK_INSERT_CMD)
        self.assertIn("priority -10", cap.OUTAGE_BLOCK_INSERT_CMD)
        self.assertIn("reject with tcp reset", cap.OUTAGE_BLOCK_INSERT_CMD)
        self.assertIn("nft delete table ip s428_outage_drill", cap.OUTAGE_BLOCK_DELETE_CMD)

        # Local provider visible in UI fails closed
        bad_ui = copy.deepcopy(good_outage_input())
        bad_ui["publicAuthProviders"] = ["keycloakoidc", "local"]
        self.assertFalse(cap.evaluate_outage_drill(bad_ui)["passed"])

        # Canary ConfigMap not deleted (postDeleteGetHttp == 200) fails closed
        bad_cm = copy.deepcopy(good_outage_input())
        bad_cm["directNativeNode1Maintenance"]["postDeleteGetHttp"] = 200
        self.assertFalse(cap.evaluate_outage_drill(bad_cm)["passed"])

        # Public DNS resolving Rancher fails closed
        bad_dns = copy.deepcopy(good_outage_input())
        bad_dns["publicDnsDuringOutage"]["rancherRcode"] = "NOERROR"
        bad_dns["publicDnsDuringOutage"]["rancherAnswers"] = 1
        self.assertFalse(cap.evaluate_outage_drill(bad_dns)["passed"])

    def test_post_outage_recovery_evaluator_positive_and_negative(self) -> None:
        ok = cap.evaluate_post_outage_recovery(good_recovery_input())
        self.assertTrue(ok["passed"])

        bad_block = dict(good_recovery_input(), outageBlockRuleRemoved=False)
        self.assertFalse(cap.evaluate_post_outage_recovery(bad_block)["passed"])

        bad_mfa = dict(good_recovery_input(), postOutageFreshKeycloakTokenObserved=False)
        self.assertFalse(cap.evaluate_post_outage_recovery(bad_mfa)["passed"])

        bad_revoked = dict(good_recovery_input(), revokedTokenProbeHttp=200)
        self.assertFalse(cap.evaluate_post_outage_recovery(bad_revoked)["passed"])

    def test_k8s_request_forbids_combining_client_cert_and_bearer_token(self) -> None:
        origin = cap.urllib.parse.urlparse("https://192.0.2.10:6443")
        with self.assertRaisesRegex(BindingError, "cannot-combine-client-cert-and-bearer-token"):
            cap.k8s_request(
                origin, {True: object(), False: object()}, "GET", "/api/v1/secrets",
                use_client_cert=True, bearer_token="tok-123",
            )

    def test_udp_dns_a_query_parses_nxdomain_and_noerror(self) -> None:
        fake_sock = mock.Mock()
        with mock.patch("socket.socket", return_value=fake_sock), mock.patch("random.randint", return_value=0x1234):
            fake_sock.recvfrom.return_value = (struct.pack("!HHHHHH", 0x1234, 0x8183, 1, 0, 0, 0), ("1.1.1.1", 53))
            res = cap.udp_dns_a_query("1.1.1.1", "rancher.mgmt.hexalith.com.")
            self.assertEqual(res["rcode"], "NXDOMAIN")
            self.assertEqual(res["answers"], 0)

            fake_sock.recvfrom.return_value = (struct.pack("!HHHHHH", 0x1234, 0x8180, 1, 2, 0, 0), ("1.1.1.1", 53))
            res2 = cap.udp_dns_a_query("1.1.1.1", "example.com.")
            self.assertEqual(res2["rcode"], "NOERROR")
            self.assertEqual(res2["answers"], 2)

    def test_cli_refuses_repo_internal_request_dir(self) -> None:
        rc = cap.main([
            "prepare",
            "--request-dir", str(cap.REPO_ROOT / "forbidden-inside-git"),
            "--workload-kubeconfig", "/nonexistent/wl",
            "--management-kubeconfig", "/nonexistent/mg",
            "--prior-management-identity", "/nonexistent/prior",
            "--rancher-ca", "/nonexistent/ca.crt",
            "--custody", "/nonexistent/custody",
            "--age", "/nonexistent/age",
            "--mgmt-ssh", "jpiquot@10.250.28.2",
            "--known-hosts", "/nonexistent/kh",
        ])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
