#!/usr/bin/env python3
"""Offline unit tests for rancher_preservation_closeout_capture.py."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from rancher_image_scan_binding import BindingError
import rancher_preservation_closeout_capture as cap


def good_public_responses() -> dict[str, dict]:
    return {
        "keycloak-tache-oidc-discovery": {
            "httpStatus": 200,
            "headers": {},
            "body": json.dumps({"issuer": "https://auth.tache.ai/realms/tache"}).encode("utf-8"),
        },
        "keycloak-tache-jwks": {
            "httpStatus": 200,
            "headers": {},
            "body": json.dumps({"keys": [{"kid": "k1"}]}).encode("utf-8"),
        },
        "keycloak-master-realm-closed": {"httpStatus": 404, "headers": {}, "body": b"not found"},
        "keycloak-master-discovery-closed": {"httpStatus": 404, "headers": {}, "body": b"not found"},
        "forgejo-version": {
            "httpStatus": 200,
            "headers": {},
            "body": json.dumps({"version": cap.EXPECTED_FORGEJO_VERSION}).encode("utf-8"),
        },
        "registry-hexalith-v2-auth": {
            "httpStatus": 401,
            "headers": {"WWW-Authenticate": 'Bearer realm="https://auth.tache.ai"'},
            "body": b"{}",
        },
        "registry-tache-v2-auth": {
            "httpStatus": 401,
            "headers": {"www-authenticate": 'Bearer realm="https://auth.tache.ai"'},
            "body": b"{}",
        },
    }


def good_workload_objects() -> dict:
    return {
        "cnpgClusters": [{
            "metadata": {"name": "keycloak-postgres"},
            "status": {"instances": 2, "readyInstances": 2, "phase": "Cluster in healthy state"},
        }],
        "openbaoStatefulSet": {
            "spec": {"replicas": 3},
            "status": {"readyReplicas": 3},
        },
        "extSecretsPods": [{
            "status": {
                "phase": "Running",
                "containerStatuses": [
                    {"name": "app", "ready": True},
                    {"name": "daprd", "ready": True},
                ],
            }
        }],
        "veleroBsls": [{"status": {"phase": "Available"}}],
        "veleroBackupRepos": [{"status": {"phase": "Ready"}}],
        "tigeraStatuses": [
            {"status": {"conditions": [{"type": "Available", "status": "True"}, {"type": "Degraded", "status": "False"}]}}
            for _ in range(6)
        ],
        "deployments": [{"metadata": {"namespace": "memories", "name": "memories"}, "spec": {"replicas": 1}, "status": {"readyReplicas": 1}}],
        "statefulSets": [{"metadata": {"namespace": "openbao", "name": "hexalith-keys"}, "spec": {"replicas": 3}, "status": {"readyReplicas": 3}}],
        "daemonSets": [{"metadata": {"namespace": "kube-system", "name": "kube-proxy"}, "status": {"desiredNumberScheduled": 1, "numberReady": 1}}],
    }


def good_sar_rows() -> list[dict]:
    rows = []
    for subj, role in cap.SAR_SUBJECTS:
        allowed = role in ("sole-administrator-positive-control", "rancher-agent", "downstream-fleet-agent")
        for ns in cap.SAR_NAMESPACES:
            rows.append({
                "subject": subj,
                "role": role,
                "namespace": ns,
                "verb": "create",
                "resource": "deployments",
                "allowed": allowed,
            })
    return rows


class PreservationCloseoutCaptureTests(unittest.TestCase):
    def test_scope_and_external_request_dir_guard(self) -> None:
        sc = cap.scope()
        self.assertEqual(sc["story"], "4.28")
        self.assertEqual(sc["namespace"], cap.NAMESPACE)
        self.assertEqual(sc["budgets"]["persistedMutations"], 0)
        self.assertEqual(sc["budgets"]["retries"], 0)
        self.assertEqual(sc["budgets"]["redirects"], 0)

        with self.assertRaisesRegex(BindingError, "request-dir-must-be-absolute"):
            cap.validate_external_request_dir(Path("relative-dir"))
        with self.assertRaisesRegex(BindingError, "request-dir-must-be-outside-git"):
            cap.validate_external_request_dir(cap.REPO_ROOT / "tmp-req")

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            real = td / "real"
            real.mkdir()
            sym = td / "sym"
            sym.symlink_to(real)
            with self.assertRaisesRegex(BindingError, "symlink-in-request-dir"):
                cap.validate_external_request_dir(sym / "attempt")
            ok = cap.validate_external_request_dir(real / "attempt")
            self.assertEqual(ok, real / "attempt")

    def test_public_smoke_evaluator_positive_and_negative(self) -> None:
        ok = cap.evaluate_public_smoke(good_public_responses())
        self.assertTrue(ok["passed"])

        bad_master = good_public_responses()
        bad_master["keycloak-master-realm-closed"]["httpStatus"] = 200
        self.assertFalse(cap.evaluate_public_smoke(bad_master)["passed"])

        bad_forgejo = good_public_responses()
        bad_forgejo["forgejo-version"]["body"] = b'{"version":"9.9.9"}'
        self.assertFalse(cap.evaluate_public_smoke(bad_forgejo)["passed"])

        bad_reg = good_public_responses()
        bad_reg["registry-tache-v2-auth"]["headers"] = {}
        self.assertFalse(cap.evaluate_public_smoke(bad_reg)["passed"])

    def test_workload_smoke_evaluator_positive_and_negative(self) -> None:
        ok = cap.evaluate_workload_smoke(good_workload_objects())
        self.assertTrue(ok["passed"])

        bad_ob = good_workload_objects()
        bad_ob["openbaoStatefulSet"]["status"]["readyReplicas"] = 2
        self.assertFalse(cap.evaluate_workload_smoke(bad_ob)["passed"])

        bad_tigera = good_workload_objects()
        bad_tigera["tigeraStatuses"][0]["status"]["conditions"][1]["status"] = "True"
        self.assertFalse(cap.evaluate_workload_smoke(bad_tigera)["passed"])

        bad_dep = good_workload_objects()
        bad_dep["deployments"][0]["status"]["readyReplicas"] = 0
        res = cap.evaluate_workload_smoke(bad_dep)
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["unreadyControllers"]), 1)

    def test_rbac_and_psa_evaluator_positive_and_negative(self) -> None:
        crbs = [
            {
                "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
                "subjects": [{"kind": "User", "name": cap.SOLE_ADMIN_CN}],
            },
            {
                "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
                "subjects": [{"kind": "User", "name": cap.SOLE_ADMIN_RANCHER_USER_ID}],
            },
            {
                "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
                "subjects": [{"kind": "ServiceAccount", "namespace": "cattle-system", "name": "cattle"}],
            },
        ]
        vwh = [{"metadata": {"name": "rancher.cattle.io"}, "webhooks": [{"rules": [{"apiGroups": ["management.cattle.io"], "resources": ["*"]}]}]}]
        mwh = [{"metadata": {"name": "rancher.cattle.io"}, "webhooks": []}]
        psa = {
            "openbao": {"privilegedPodStatus": 403, "restrictedPodStatus": 201},
            "ext-secrets-1-isolated": {"privilegedPodStatus": 403, "restrictedPodStatus": 201},
        }
        res = cap.evaluate_rbac_and_psa(crbs, vwh, mwh, good_sar_rows(), psa)
        self.assertTrue(res["passed"])
        self.assertTrue(res["soleHumanClusterAdminVerified"])

        # Unauthorized deputy human cluster-admin fails closed
        crbs_deputy = crbs + [{
            "roleRef": {"kind": "ClusterRole", "name": "cluster-admin"},
            "subjects": [{"kind": "User", "name": "deputy-user"}],
        }]
        self.assertFalse(cap.evaluate_rbac_and_psa(crbs_deputy, vwh, mwh, good_sar_rows(), psa)["passed"])

        # Privileged pod allowed in dryRun fails closed
        psa_bad = dict(psa)
        psa_bad["openbao"] = {"privilegedPodStatus": 201, "restrictedPodStatus": 201}
        self.assertFalse(cap.evaluate_rbac_and_psa(crbs, vwh, mwh, good_sar_rows(), psa_bad)["passed"])

    def test_controllers_and_stacks_evaluator_positive_and_negative(self) -> None:
        mgmt = {
            "importedCluster": {
                "spec": {"rkeConfig": None, "rke2Config": None, "k3sConfig": None, "enableClusterAlerting": False, "enableClusterMonitoring": False},
                "status": {"driver": "imported"},
            },
            "features": [{"metadata": {"name": "continuous-delivery"}, "spec": {"value": False}}],
            "plans": [],
            "gitrepos": [],
            "helmops": [],
            "bundles": [{"metadata": {"name": "fleet-agent-c-ncwst"}, "spec": {"defaultNamespace": "cattle-fleet-system"}}],
            "bundleDeployments": [{"metadata": {"name": "bd-1"}, "spec": {"options": {"defaultNamespace": "cattle-fleet-system"}}}],
            "catalogApps": [{"metadata": {"name": "rancher-webhook"}}, {"metadata": {"name": "rancher-backup"}}],
        }
        self.assertTrue(cap.evaluate_controllers_and_stacks(mgmt, 0)["passed"])

        # Non-zero workload Plan fails closed
        self.assertFalse(cap.evaluate_controllers_and_stacks(mgmt, 1)["passed"])

        # Optional app stack fails closed
        bad_app = dict(mgmt)
        bad_app["catalogApps"] = mgmt["catalogApps"] + [{"metadata": {"name": "rancher-monitoring"}}]
        res = cap.evaluate_controllers_and_stacks(bad_app, 0)
        self.assertFalse(res["passed"])
        self.assertEqual(res["unexpectedOptionalApps"], ["rancher-monitoring"])

        # continuous-delivery enabled fails closed
        bad_cd = dict(mgmt)
        bad_cd["features"] = [{"metadata": {"name": "continuous-delivery"}, "spec": {"value": True}}]
        self.assertFalse(cap.evaluate_controllers_and_stacks(bad_cd, 0)["passed"])

    def test_coredns_evaluator_matched_drift_and_not_proven(self) -> None:
        baseline = ".:53 {\n    errors\n    health\n    kubernetes cluster.local\n}\n"
        current = (
            ".:53 {\n"
            "    errors\n"
            "    health\n"
            "    hosts {\n"
            "        10.250.28.2 rancher.mgmt.hexalith.com\n"
            "        fallthrough\n"
            "    }\n"
            "    kubernetes cluster.local\n"
            "}\n"
        )
        no_base = cap.evaluate_coredns(current, None)
        self.assertTrue(no_base["passed"])
        self.assertEqual(no_base["unrelatedRulesStatus"], "not-proven")
        self.assertEqual(no_base["hostEntryOccurrences"], 1)

        matched = cap.evaluate_coredns(current, baseline)
        self.assertTrue(matched["passed"])
        self.assertEqual(matched["unrelatedRulesStatus"], "matched")

        drift = cap.evaluate_coredns(current.replace("health", "health\n    log"), baseline)
        self.assertFalse(drift["passed"])
        self.assertEqual(drift["unrelatedRulesStatus"], "drift")

    def test_runtime_images_and_os_evaluator_positive_and_negative(self) -> None:
        p3_ledger = json.loads((cap.EVIDENCE_428 / "s428-stage-p3-artifacts-20261206/artifact-ledger.json").read_bytes())
        reconciliation = json.loads((cap.EVIDENCE_428 / "management-image-archive-reconciliation.json").read_bytes())
        disposition = json.loads((cap.EVIDENCE_428 / "s428-closeout-disposition-20261208/decision.json").read_bytes())

        shell_amd64 = next(img["amd64Digest"] for img in p3_ledger["images"] if img["key"] == "rancher-shell")
        mgmt_crictl = {
            "images": [
                {
                    "id": "sha256:1306f147611b11bc794bfaa81cb66711e390bd5f558d08198a1fd33693b99081",
                    "repoTags": ["rancher/cluster-api-controller:v1.11.0"],
                    "repoDigests": [],
                },
                {
                    "id": "sha256:0000",
                    "repoTags": ["rancher/mirrored-coredns-coredns:1.13.1"],
                    "repoDigests": [],
                },
            ]
        }
        node1_crictl = {
            "images": [
                {
                    "id": shell_amd64,
                    "repoTags": ["rancher/shell:v0.9.0"],
                    "repoDigests": [f"docker.io/rancher/shell@{shell_amd64}"],
                },
                {
                    "id": "sha256:9999",
                    "repoTags": ["quay.io/keycloak/keycloak:26.6.4"],
                    "repoDigests": [],
                },
            ]
        }
        os_rel = 'PRETTY_NAME="Ubuntu 24.04.5 LTS"\nVERSION_ID="24.04"\n'
        uname = "Linux rancher-mgmt 6.8.0-generic x86_64 GNU/Linux"
        media = "Ubuntu-Server 24.04.5 LTS _Noble Numbat_ - Release amd64"

        ok = cap.evaluate_runtime_images_and_os(
            mgmt_crictl, node1_crictl, os_rel, uname, media, p3_ledger, reconciliation, disposition
        )
        self.assertTrue(ok["passed"])
        self.assertTrue(ok["managementGuestOs"]["osBaselineMatched"])
        self.assertTrue(ok["managementGuestOs"]["installerMediaInfoPresent"])
        self.assertEqual(ok["workloadContainerd"]["rancherAndManagementImageCount"], 1)
        self.assertEqual(ok["workloadContainerd"]["rancherAndManagementImages"][0]["classification"], "covered-by-signed-p3-ledger")

        # Unaccounted Rancher image fails closed
        bad_mgmt = {"images": mgmt_crictl["images"] + [{"id": "sha256:dead", "repoTags": ["rancher/rogue:latest"], "repoDigests": []}]}
        bad = cap.evaluate_runtime_images_and_os(
            bad_mgmt, node1_crictl, os_rel, uname, media, p3_ledger, reconciliation, disposition
        )
        self.assertFalse(bad["passed"])
        self.assertEqual(bad["managementContainerd"]["unaccountedRancherImages"], ["rancher/rogue:latest"])

    def test_ssh_parsers_and_pinned_host_key_extraction(self) -> None:
        raw_mgmt = (
            b"__OS_RELEASE__\nPRETTY_NAME=\"Ubuntu 24.04.5 LTS\"\n"
            b"__UNAME__\nLinux host x86_64 GNU/Linux\n"
            b"__MEDIA_INFO__\nABSENT\n"
            b"__CRICTL_IMAGES__\n{\"images\":[]}\n"
        )
        os_rel, uname, media, crictl = cap.parse_mgmt_ssh_output(raw_mgmt)
        self.assertIn("24.04.5", os_rel)
        self.assertIn("x86_64", uname)
        self.assertEqual(media, "ABSENT")
        self.assertEqual(crictl["images"], [])

        # Also handle media-info without trailing newline (Ubuntu Server /var/log/installer/media-info)
        raw_no_nl = (
            b"__OS_RELEASE__\nPRETTY_NAME=\"Ubuntu 24.04.5 LTS\"\n"
            b"__UNAME__\nLinux host x86_64 GNU/Linux\n"
            b"__MEDIA_INFO__\nUbuntu-Server 24.04.5 LTS__CRICTL_IMAGES__\n{\"images\":[]}\n"
        )
        _, _, media_no_nl, crictl_no_nl = cap.parse_mgmt_ssh_output(raw_no_nl)
        self.assertEqual(media_no_nl, "Ubuntu-Server 24.04.5 LTS")
        self.assertEqual(crictl_no_nl["images"], [])

        raw_node1 = b"__CRICTL_IMAGES__\n{\"images\":[]}\n"
        self.assertEqual(cap.parse_node1_ssh_output(raw_node1)["images"], [])

        with tempfile.TemporaryDirectory() as td_str:
            td = Path(td_str)
            key = td / "host_ed25519"
            subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key)], stdin=subprocess.DEVNULL, check=True)
            pub = key.with_suffix(".pub").read_text(encoding="ascii").strip().split()
            kh = td / "known_hosts"
            kh.write_text(f"10.250.28.2 {pub[0]} {pub[1]}\n", encoding="ascii")
            pin = cap.extract_pinned_host_keys(kh, "10.250.28.2")
            self.assertEqual(pin["host"], "10.250.28.2")
            self.assertEqual(len(pin["fingerprints"]), 1)
            self.assertTrue(pin["fingerprints"][0].startswith("SHA256:"))

            with self.assertRaisesRegex(BindingError, "missing-pinned-ssh-host-key:192.0.2.99"):
                cap.extract_pinned_host_keys(kh, "192.0.2.99")

    def test_wire_post_json_uses_boolean_true_client_context(self) -> None:
        fake_ctx = object()
        fake_resp = mock.Mock()
        fake_resp.status = 201
        fake_resp.read.return_value = b'{"status":{"allowed":true}}'
        fake_conn = mock.Mock()
        fake_conn.getresponse.return_value = fake_resp
        origin = cap.urllib.parse.urlparse("https://192.0.2.10:6443")
        with mock.patch("http.client.HTTPSConnection", return_value=fake_conn) as mock_cls:
            st, body = cap.wire_post_json(
                origin, {True: fake_ctx, False: object()}, "/apis/authorization.k8s.io/v1/subjectaccessreviews",
                {"kind": "SubjectAccessReview"}, 5, 1024,
            )
        self.assertEqual(st, 201)
        self.assertEqual(body, b'{"status":{"allowed":true}}')
        mock_cls.assert_called_once_with("192.0.2.10", 6443, timeout=5, context=fake_ctx)

    def test_cli_refuses_missing_signature_and_invalid_path(self) -> None:
        rc = cap.main([
            "prepare",
            "--request-dir", str(cap.REPO_ROOT / "inside-git-forbidden"),
            "--workload-kubeconfig", "/nonexistent/wl",
            "--management-kubeconfig", "/nonexistent/mg",
            "--prior-management-identity", "/nonexistent/prior",
            "--custody", "/nonexistent/custody",
            "--age", "/nonexistent/age",
            "--node1-ssh", "jpiquot@192.168.1.30",
            "--mgmt-ssh", "jpiquot@10.250.28.2",
            "--known-hosts", "/nonexistent/kh",
        ])
        self.assertEqual(rc, 1)


if __name__ == "__main__":
    unittest.main()
