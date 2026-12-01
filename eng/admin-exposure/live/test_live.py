"""Offline tests for the live-check verdict logic (no network)."""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
from urllib.parse import urlencode

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import external_probe, keycloak_recovery_check, oci, oidc_smoke, registry_closure


def probe(path, status, port=443, method="GET", host="auth.tache.ai", location=None, not_routed=False):
    return {"host": host, "port": port, "method": method, "path": path, "status": status,
            "redirectToRequestHttps": location == f"https://{host}{path}", "traefikNotRouted": not_routed}


class ClosureClassifierTests(unittest.TestCase):
    def verdict(self, r, by_key=None):
        return external_probe.classify(r, by_key or {})

    def test_traefik_not_routed_404_is_closed(self):
        self.assertEqual(self.verdict(probe("/admin/", 404, not_routed=True)), "not-routed")

    def test_backend_404_outside_approved_prefixes_is_open(self):
        self.assertEqual(self.verdict(probe("/realms/Master/protocol/openid-connect/token", 404)), "open")

    def test_reopened_master_token_405_is_open(self):
        self.assertEqual(self.verdict(probe("/realms/master/protocol/openid-connect/token", 405)), "open")

    def test_backend_400_outside_approved_prefixes_is_open(self):
        self.assertEqual(self.verdict(probe("/realms/master/protocol/openid-connect/token", 400, method="POST")), "open")

    def test_login_page_or_redirect_on_https_is_open(self):
        self.assertEqual(self.verdict(probe("/admin/", 200)), "open")
        self.assertEqual(self.verdict(probe("/admin/", 302, location="https://auth.tache.ai/admin/master/console/")), "open")

    def test_connection_failure_is_inconclusive(self):
        self.assertEqual(self.verdict(probe("/admin/", "TimeoutError")), "inconclusive")

    def test_backend_refusal_under_approved_prefix_is_closed(self):
        self.assertEqual(self.verdict(probe("/realms/tache/..%2Fmaster/protocol/openid-connect/token", 404)), "approved-prefix-backend-refusal")
        self.assertEqual(self.verdict(probe("/resources/..%2Frealms/master/protocol/openid-connect/token", 405, method="POST")),
                         "approved-prefix-backend-refusal")

    def test_prefix_match_respects_path_segments(self):
        self.assertEqual(self.verdict(probe("/realms/tachex/protocol/openid-connect/token", 404)), "open")

    def test_approved_prefix_success_is_open(self):
        self.assertEqual(self.verdict(probe("/realms/tache/..%2Fmaster/protocol/openid-connect/token", 200)), "open")

    def test_http_redirect_closed_only_when_https_counterpart_closed(self):
        path = "/realms/tache/..%2Fmaster/protocol/openid-connect/token"
        redirect = probe(path, 308, port=80, location="https://auth.tache.ai" + path)
        https_closed = dict(probe(path, 404), verdict="approved-prefix-backend-refusal")
        https_open = dict(probe(path, 200), verdict="open")
        self.assertEqual(self.verdict(redirect, {("auth.tache.ai", 443, "GET", path): https_closed}), "redirect-to-closed-https")
        self.assertEqual(self.verdict(redirect, {("auth.tache.ai", 443, "GET", path): https_open}), "redirect-to-open")
        self.assertEqual(self.verdict(redirect), "redirect-to-open")

    def test_http_redirect_to_other_location_is_open(self):
        r = probe("/admin/", 302, port=80, location="https://auth.tache.ai/admin/master/console/")
        self.assertEqual(self.verdict(r, {("auth.tache.ai", 443, "GET", "/admin/"): dict(probe("/admin/", 404, not_routed=True), verdict="not-routed")}),
                         "open")


class RecoveryEvaluationTests(unittest.TestCase):
    def passing(self, **changes):
        res = {"environmentIsolated": True, "publicOidcBlockedInSession": True, "recoveryTokenStatus": 200, "adminReadStatus": 200,
               "realmNames": ["master", "tache"], "namedAdministratorPresent": True, "wrongSecretStatus": 401}
        res.update(changes)
        return keycloak_recovery_check.evaluate(res)

    def test_complete_measurement_passes(self):
        self.assertTrue(self.passing())

    def test_each_failed_condition_fails(self):
        for change in ({"environmentIsolated": False}, {"publicOidcBlockedInSession": False}, {"recoveryTokenStatus": 401},
                       {"adminReadStatus": 403}, {"realmNames": ["master"]}, {"namedAdministratorPresent": False},
                       {"wrongSecretStatus": 200}):
            with self.subTest(change=change):
                self.assertFalse(self.passing(**change))


class ClosureCompareTests(unittest.TestCase):
    def closure(self, objects, tags):
        return {"repositories": {"r": {"objects": objects, "tags": tags}}}

    def test_new_content_only_passes(self):
        res = registry_closure.compare(self.closure(["a"], {"1": "a"}), self.closure(["a", "b"], {"1": "a", "2": "b"}))
        self.assertTrue(res["pass"]); self.assertEqual(res["newObjects"], {"r": ["b"]}); self.assertEqual(res["newTags"], {"r": ["2"]})

    def test_lost_object_fails(self):
        self.assertFalse(registry_closure.compare(self.closure(["a", "b"], {"1": "a"}), self.closure(["a"], {"1": "a"}))["pass"])

    def test_changed_or_removed_tag_fails(self):
        self.assertFalse(registry_closure.compare(self.closure(["a", "b"], {"1": "a"}), self.closure(["a", "b"], {"1": "b"}))["pass"])
        self.assertFalse(registry_closure.compare(self.closure(["a"], {"1": "a"}), self.closure(["a"], {}))["pass"])

    def test_missing_repository_fails(self):
        self.assertFalse(registry_closure.compare(self.closure(["a"], {"1": "a"}), {"repositories": {}})["pass"])

    def test_missing_blob_fails_even_when_digest_and_tag_are_still_listed(self):
        complete = self.closure(["a", "blob"], {"1": "a"})
        incomplete = self.closure(["a", "blob"], {"1": "a"})
        missing = [{"ref": "blob", "status": 404}]
        incomplete["repositories"]["r"]["missing"] = missing
        for side, before, after in (("after", complete, incomplete), ("before", incomplete, complete)):
            with self.subTest(side=side):
                verdict = registry_closure.compare(before, after)
                self.assertFalse(verdict["pass"])
                self.assertEqual(verdict["missing"], {side: {"r": missing}})


class ReportTests(unittest.TestCase):
    def setUp(self):
        workspace = self.enterContext(tempfile.TemporaryDirectory())
        self.out_path = Path(workspace) / "report.json"
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def report(self):
        return json.loads(self.out_path.read_text())

    def test_closure_requires_public_dns_and_positive_control(self):
        public = {"A": [external_probe.PUB], "AAAA": [], "status": {"A": 0, "AAAA": 0},
                  "hasAnswer": {"A": True, "AAAA": False}}
        retired = {"A": [], "AAAA": [], "status": {"A": 3, "AAAA": 3},
                   "hasAnswer": {"A": False, "AAAA": False}}
        resolver_failed = dict(retired, status={"A": 2, "AAAA": 2})
        dangling_alias = dict(retired, hasAnswer={"A": True, "AAAA": True})
        wrong_address = dict(public, A=["192.0.2.1"])
        cases = (
            (public, public, 200, True),
            (public, retired, 200, True),
            (public, resolver_failed, 200, False),
            (public, dangling_alias, 200, False),
            (wrong_address, retired, 200, False),
            (public, retired, 503, False),
        )
        for keycloak_dns, console_dns, control, expected in cases:
            by_host = {external_probe.KEYCLOAK_HOST: keycloak_dns, external_probe.CONSOLE_HOST: console_dns}

            def request(host, method, path, port=443, **_kwargs):
                status = control if path.endswith("openid-configuration") else 404
                return probe(path, status, port=port, method=method, host=host, not_routed=True)

            with self.subTest(console=console_dns, keycloak=keycloak_dns, control=control), \
                    patch.object(external_probe, "public_dns", side_effect=by_host.__getitem__), \
                    patch.object(external_probe, "req", side_effect=request):
                external_probe.main(self.out_path)
                self.assertIs(self.report()["pass"], expected)

    def test_keycloak_probe_verifies_tls_and_omits_raw_redirect(self):
        with patch.object(external_probe.socket, "create_connection"), \
                patch.object(external_probe, "VERIFIED_TLS") as tls, \
                patch.object(external_probe.http.client, "HTTPConnection") as connection:
            response = connection.return_value.getresponse.return_value
            response.status = 302
            response.getheader.return_value = "https://auth.tache.ai/admin?code=synthetic"
            response.read.return_value = b""
            result = external_probe.req("auth.tache.ai", "GET", "/admin")
        tls.wrap_socket.assert_called_once()
        self.assertFalse(result["redirectToRequestHttps"])
        self.assertNotIn("synthetic", json.dumps(result))

    def test_registry_collection_reaches_paginated_tags_and_referrers(self):
        manifest = b'{"layers":[]}'
        artifact = b'{"artifactType":"application/example","layers":[]}'
        manifest_digest, artifact_digest = ("sha256:" + hashlib.sha256(body).hexdigest() for body in (manifest, artifact))
        tags = "/v2/repo/tags/list"
        manifest_path = "/v2/repo/manifests/"
        referrers_path = "/v2/repo/referrers/"
        replies = {
            ("GET", f"{tags}?n=1000"): (200, {"Link": '<?last=first>; rel="next"'}, b'{"tags":["first"]}'),
            ("GET", f"{tags}?last=first"): (200, {}, b'{"tags":["second"]}'),
            ("GET", manifest_path + "first"): (200, {}, manifest),
            ("GET", manifest_path + "second"): (200, {}, manifest),
            ("GET", referrers_path + manifest_digest): (200, {"Link": '<?last=first>; rel="next"'}, b'{"manifests":[]}'),
            ("GET", referrers_path + manifest_digest + "?last=first"): (200, {}, json.dumps({"manifests": [{"digest": artifact_digest}]})),
            ("GET", manifest_path + artifact_digest): (200, {}, artifact),
            ("GET", referrers_path + artifact_digest): (200, {}, b'{"manifests":[]}'),
        }
        client = Mock()
        client.call.side_effect = lambda method, path, **_kwargs: replies[method, path]
        credential = self.out_path.with_name("credential.json")
        credential.write_text('{"username":"fixture","password":"synthetic"}')
        with patch.object(registry_closure, "Client", return_value=client):
            registry_closure.main([credential, self.out_path, "repo"])
        report = self.report()
        repo = report["repositories"]["repo"]
        self.assertTrue(report["pass"])
        self.assertEqual(repo["tags"], {"first": manifest_digest, "second": manifest_digest})
        self.assertEqual(set(repo["objects"]), {manifest_digest, artifact_digest})
        self.assertEqual(repo["missing"], [])

        replies["GET", manifest_path + artifact_digest] = (200, {}, manifest)
        with patch.object(registry_closure, "Client", return_value=client):
            registry_closure.main([credential, self.out_path, "repo"])
        report = self.report()
        self.assertFalse(report["pass"])
        self.assertEqual(report["repositories"]["repo"]["missing"],
                         [{"ref": artifact_digest, "status": "digest-mismatch"}])

    def test_failed_comparison_returns_nonzero(self):
        before = self.out_path.with_name("before.json")
        after = self.out_path.with_name("after.json")
        before.write_text('{"repositories":{"repo":{"tags":{"one":"a"},"objects":["a"],"missing":[]}}}')
        after.write_text('{"repositories":{"repo":{"tags":{"one":"a"},"objects":["a"],"missing":[{"ref":"a","status":404}]}}}')
        completed = subprocess.run(
            [sys.executable, "-B", str(Path(registry_closure.__file__)), "--compare", before, after],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(completed.returncode, 1, completed.stderr)
        self.assertFalse(json.loads(completed.stdout)["pass"])

    def test_zot_smoke_requires_microsoft_handoff_and_working_callback(self):
        base = "https://auth.tache.ai/realms/tache"
        auth = base + "/protocol/openid-connect/auth"
        broker = base + "/broker/microsoft/login"
        callback = base + "/broker/microsoft/endpoint"
        microsoft = "https://login.microsoftonline.com/authorize?" + urlencode({"redirect_uri": callback})
        zot = "https://registry.hexalith.com/zot/auth/login?provider=oidc"
        forgejo = "https://repository.tache.ai/user/oauth2/Keycloak"
        for mode, expected in (("broker", True), ("direct-instead", False), ("callback-failed", False)):
            with self.subTest(mode=mode):
                callback_status = 404 if mode == "callback-failed" else 400
                login_form = b'<form id="kc-form-login" action="https://auth.tache.ai/login"><link href="/resources/style.css">'
                replies = {
                    base + "/.well-known/openid-configuration": (200, {}, json.dumps({"issuer": base})),
                    base + "/protocol/openid-connect/certs": (200, {}, b'{"keys":[{}]}'),
                    base + "/protocol/openid-connect/token": (405, {}, b""),
                    zot: (302, {"Location": auth + "?client_id=zot"}, b""),
                    forgejo: (302, {"Location": auth + "?client_id=forgejo"}, b""),
                    auth + "?client_id=zot": (200, {}, login_form) if mode == "direct-instead" else (302, {"Location": broker}, b""),
                    auth + "?client_id=forgejo": (200, {}, login_form),
                    broker: (302, {"Location": microsoft}, b""),
                    callback: (callback_status, {}, b""),
                    "https://auth.tache.ai/resources/style.css": (200, {}, b""),
                }
                opener = Mock()
                opener.open.return_value.status = 200
                opener.open.return_value.read.return_value = b"Invalid username or password"
                with patch.object(oidc_smoke, "opener", return_value=opener), \
                        patch.object(oidc_smoke, "get", side_effect=lambda op, url: replies[url]):
                    oidc_smoke.main(self.out_path)
                report = self.report()
                self.assertIs(report["pass"], expected)
                checks = {check["name"]: check["pass"] for check in report["checks"]}
                self.assertIs(checks["zot-broker-handoff"], mode != "direct-instead")
                if mode != "direct-instead":
                    self.assertIs(checks["zot-broker-callback-routed"], expected)

    def test_recovery_report_requires_measured_public_isolation(self):
        recovery = keycloak_recovery_check
        credential = self.out_path.with_name("credential.json")
        credential.write_text('{"clientId":"fixture","clientSecret":"synthetic"}')
        for blocked in (True, False):
            def request(url, data=None, headers=None):
                if url.startswith(f"https://{recovery.PUBLIC_HOST}/"):
                    if blocked:
                        with self.assertRaises(recovery.socket.gaierror):
                            recovery.socket.getaddrinfo(recovery.PUBLIC_HOST, 443)
                        return "URLError", b""
                    return 200, b"{}"
                if url.endswith("/token"):
                    return (401, b"{}") if b"client_secret=wrong" in data else (200, b'{"access_token":"synthetic"}')
                if url.endswith("/admin/realms"):
                    return 200, b'[{"realm":"master"},{"realm":"tache"}]'
                return 200, b'[{"username":"jpiquot"}]'

            with self.subTest(blocked=blocked), patch.object(recovery, "call", side_effect=request), \
                    patch.dict(os.environ, {"PATH": "/usr/bin:/bin"}, clear=True):
                recovery.main(credential, self.out_path, "fixture")
                report = self.report()
                self.assertIs(report["publicOidcBlockedInSession"], blocked)
                self.assertIs(report["pass"], blocked)


class RegistryTransportTests(unittest.TestCase):
    def test_cross_origin_registry_path_passes_no_credentials_to_transport(self):
        client = oci.Client("https://registry.example", "fixture", "synthetic")
        with patch.object(client.opener, "open") as transport:
            for url in ("https://other.example/artifact", "//other.example/page", "http://registry.example/artifact"):
                with self.subTest(url=url), self.assertRaisesRegex(ValueError, "outside configured origin"):
                    client.call("GET", url)
            transport.assert_not_called()

    def test_registry_redirect_only_retains_credentials_at_the_same_origin(self):
        handler = oci.RegistryRedirect()
        request = oci.urllib.request.Request("https://registry.example/start", headers={"Authorization": "Basic synthetic"})
        self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, "https://other.example/next"))
        same_origin = handler.redirect_request(request, None, 302, "", {}, "https://registry.example:443/next")
        self.assertEqual(same_origin.get_header("Authorization"), "Basic synthetic")

    def test_registry_list_rejects_repeated_pages_and_missing_list(self):
        client = Mock()
        for headers, body, problem in (
            ({"Link": '</v2/repo/tags/list>; rel="next"'}, b'{"tags":[]}', "pagination-loop"),
            ({}, b"{}", "invalid-list"),
        ):
            client.call.return_value = (200, headers, body)
            with self.subTest(problem=problem), self.assertRaisesRegex(registry_closure.ListError, problem):
                registry_closure.paged(client, "/v2/repo/tags/list", "tags")


if __name__ == "__main__":
    unittest.main()
