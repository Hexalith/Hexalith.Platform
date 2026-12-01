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
from email.message import Message
from unittest.mock import MagicMock, Mock, patch
from urllib.parse import urlencode

if __package__:
    from . import evidence, external_probe, keycloak_recovery_check, oci, oidc_smoke, registry_closure
else:
    import evidence, external_probe, keycloak_recovery_check, oci, oidc_smoke, registry_closure


def probe(path, status, port=443, method="GET", host="auth.tache.ai", location=None, not_routed=False, json_response=False):
    return {"host": host, "port": port, "method": method, "path": path, "status": status,
            "redirectToRequestHttps": location == f"https://{host}{path}", "traefikNotRouted": not_routed,
            "jsonResponse": json_response}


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

    def test_ambiguous_backend_responses_remain_open(self):
        for path, method, status, is_json in (
            ("/realms/tache/alias", "POST", 400, True),
            ("/resources/alias", "POST", 400, False),
            ("/realms/tache/alias", "POST", 405, False),
            ("/realms/tache/alias", "GET", 405, False),
            ("/resources/alias", "GET", 405, False),
            ("/resources", "POST", 405, False),
            ("/realms/tache/alias", "GET", 404, True),
            ("/resources/alias", "POST", 404, True),
        ):
            with self.subTest(path=path, method=method, status=status):
                self.assertEqual(self.verdict(probe(path, status, method=method, json_response=is_json)), "open")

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

    def test_removed_empty_repository_is_reported(self):
        baseline = self.closure(["a"], {"1": "a"})
        baseline["repositories"]["empty"] = {"objects": [], "tags": {}}
        result = registry_closure.compare(baseline, self.closure(["a"], {"1": "a"}))
        self.assertEqual(result["repositoriesLost"], ["empty"])
        self.assertFalse(result["pass"])

    def test_explicit_failed_snapshot_and_malformed_inventory_are_refused(self):
        good = self.closure(["a"], {"1": "a"})
        for side, snapshots in (("before", (dict(good, **{"pass": False}), good)),
                                ("after", (good, dict(good, **{"pass": False})))):
            with self.subTest(side=side):
                result = registry_closure.compare(*snapshots)
                self.assertEqual(result["failedSnapshots"], [side])
                self.assertFalse(result["pass"])
        for bad in (None, [], {"repositories": []}, {"repositories": {"r": None}}, self.closure([{}], {"1": "a"}),
                    self.closure(["a"], []), self.closure(["a"], {"1": []}),
                    {"repositories": {"r": {"objects": [], "tags": {}, "missing": [None]}}}):
            with self.subTest(snapshot=bad):
                result = registry_closure.compare(good, bad)
                self.assertEqual(result["invalidSnapshots"], ["after"])
                self.assertFalse(result["pass"])

    def test_empty_baseline_fails_and_removed_null_tag_is_reported(self):
        self.assertFalse(registry_closure.compare({"repositories": {}}, self.closure(["a"], {"1": "a"}))["pass"])
        change = registry_closure.compare(self.closure([], {"1": None}), self.closure([], {}))
        self.assertFalse(change["pass"])
        self.assertEqual(change["tagsChanged"], {"r": ["1"]})
        incomplete = self.closure([], {"1": None})
        same = registry_closure.compare(incomplete, incomplete)
        self.assertFalse(same["pass"])
        self.assertEqual(same["unresolvedTags"], {"before": {"r": ["1"]}, "after": {"r": ["1"]}})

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
        self.out_path.touch()
        self.out_path.chmod(0o644)
        self.enterContext(contextlib.redirect_stdout(io.StringIO()))

    def report(self):
        self.assertEqual(self.out_path.stat().st_mode & 0o777, 0o600)
        return json.loads(self.out_path.read_text())

    def test_report_serialization_failure_preserves_existing_bytes_and_removes_temporary_file(self):
        self.out_path.write_text('{"pass":true}')
        with self.assertRaises(TypeError):
            evidence.write_report(self.out_path, {"pass": object()}, indent=1)
        self.assertEqual(self.out_path.read_text(), '{"pass":true}')
        self.assertEqual(list(self.out_path.parent.iterdir()), [self.out_path])

    def test_report_writer_refuses_existing_symlink(self):
        destination = self.out_path.with_name("symlink.json")
        destination.symlink_to(self.out_path)
        self.out_path.write_text('{"pass":true}')
        with self.assertRaisesRegex(ValueError, "symlink"):
            evidence.write_report(destination, {"pass": False}, indent=1)
        self.assertTrue(destination.is_symlink())
        self.assertEqual(self.out_path.read_text(), '{"pass":true}')

    def test_collectors_reject_output_aliases_before_contacting_the_service(self):
        credential = self.out_path.with_name("credentials.json")
        payload = '{"username":"fixture","password":"synthetic","clientId":"fixture","clientSecret":"synthetic"}'
        credential.write_text(payload)
        hardlink = self.out_path.with_name("alias.json")
        os.link(credential, hardlink)
        for output in (credential, hardlink):
            with self.subTest(output=output), patch.object(keycloak_recovery_check, "call") as call, \
                    patch.object(registry_closure, "Client") as registry:
                with self.assertRaisesRegex(ValueError, "report aliases credential input"):
                    keycloak_recovery_check.main(credential, output, "fixture")
                with self.assertRaisesRegex(ValueError, "report aliases credential input"):
                    registry_closure.main([credential, output])
                call.assert_not_called()
                registry.assert_not_called()
                self.assertEqual(credential.read_text(), payload)

    def test_closure_requires_public_dns_and_positive_control(self):
        public = {"A": [external_probe.PUB], "AAAA": [], "status": {"A": 0, "AAAA": 0},
                  "hasAnswer": {"A": True, "AAAA": False}}
        retired = {"A": [], "AAAA": [], "status": {"A": 3, "AAAA": 3},
                   "hasAnswer": {"A": False, "AAAA": False}}
        resolver_failed = dict(retired, status={"A": 2, "AAAA": 2})
        dangling_alias = dict(retired, hasAnswer={"A": True, "AAAA": True})
        wrong_address = dict(public, A=["192.0.2.1"])
        cases = (
            (public, public, 200, False),
            (public, retired, 200, True),
            (public, resolver_failed, 200, False),
            (public, dangling_alias, 200, False),
            (wrong_address, retired, 200, False),
            (public, retired, 503, False),
        )
        for keycloak_dns, console_dns, control, expected in cases:
            by_host = {external_probe.KEYCLOAK_HOST: keycloak_dns, external_probe.CONSOLE_HOST: console_dns}

            def request(host, method, path, port=443, **_kwargs):
                status = control if path == "/realms/tache/.well-known/openid-configuration" else 404
                return probe(path, status, port=port, method=method, host=host, not_routed=True)

            with self.subTest(console=console_dns, keycloak=keycloak_dns, control=control), \
                    patch.object(external_probe, "public_dns", side_effect=by_host.__getitem__), \
                    patch.object(external_probe, "req", side_effect=request):
                external_probe.main(self.out_path)
                self.assertIs(self.report()["pass"], expected)

    def test_public_dns_parses_nxdomain_null_and_rejects_dangling_alias(self):
        console = external_probe.CONSOLE_HOST
        for answer, expected in ((None, True), ([], True), ([{"type": 5, "data": "alias.example"}], False)):
            reply = json.dumps({"Status": 3, "Answer": answer}).encode()
            with self.subTest(answer=answer), patch.object(external_probe.urllib.request, "urlopen", side_effect=lambda *a, **k: io.BytesIO(reply)) as doh:
                answers = external_probe.public_dns(console)
                self.assertEqual(answers["status"], {"A": 3, "AAAA": 3})
                self.assertEqual(answers["hasAnswer"], {"A": bool(answer), "AAAA": bool(answer)})
                self.assertIs(external_probe.dns_matches(console, answers), expected)
                self.assertIn("type=A", doh.call_args_list[0].args[0].full_url)
                self.assertIn("type=AAAA", doh.call_args_list[1].args[0].full_url)

    def test_dns_errors_write_failed_report(self):
        for payload in (TimeoutError("discard"), b"invalid json", b"[]", b"{}", b'{"Status":3,"Answer":[null]}'):
            def doh(*args, **kwargs):
                if isinstance(payload, Exception):
                    raise payload
                return io.BytesIO(payload)

            def request(host, method, path, port=443, **kwargs):
                return probe(path, 200 if "/realms/tache/.well-known/" in path else 404, host=host, method=method,
                             port=port, not_routed=True)

            with self.subTest(payload=payload), patch.object(external_probe.urllib.request, "urlopen", side_effect=doh), \
                    patch.object(external_probe, "req", side_effect=request):
                external_probe.main(self.out_path)
                report = self.report()
                self.assertFalse(report["publicDnsMatches"])
                self.assertFalse(report["pass"])
                self.assertTrue(report["positiveControl"]["pass"])

    def test_probe_report_fails_open_or_inconclusive_results_and_uses_redirect_method(self):
        address = "192.0.2.10"
        host = external_probe.KEYCLOAK_HOST
        path = "/realms/master/protocol/openid-connect/token"
        public = {"A": [address], "AAAA": [], "status": {"A": 0, "AAAA": 0},
                  "hasAnswer": {"A": True, "AAAA": False}}
        retired = {"A": [], "AAAA": [], "status": {"A": 3, "AAAA": 3},
                   "hasAnswer": {"A": False, "AAAA": False}}
        by_host = {host: public, external_probe.CONSOLE_HOST: retired}
        for get_status, redirect, expected_verdict in (
            (404, 301, "redirect-to-closed-https"),
            (200, 302, "redirect-to-open"),
            ("TimeoutError", 301, "redirect-to-open"),
            (200, 308, "redirect-to-closed-https"),
        ):
            def request(request_host, method, request_path, port=443, **kwargs):
                self.assertEqual(kwargs["public_ip"], address)
                status, location = 404, None
                if request_path == "/realms/tache/.well-known/openid-configuration":
                    status = 200
                elif (request_host, request_path, port, method) == (host, path, 443, "GET"):
                    status = get_status
                elif (request_host, request_path, port, method) == (host, path, 80, "POST"):
                    status, location = redirect, f"https://{host}{path}"
                return probe(request_path, status, port=port, method=method, host=request_host,
                             location=location, not_routed=status == 404)

            with self.subTest(get_status=get_status, redirect=redirect), \
                    patch.object(external_probe, "public_dns", side_effect=by_host.__getitem__), \
                    patch.object(external_probe, "req", side_effect=request):
                external_probe.main(self.out_path, public_ip=address, vantage="external fixture")
                report = self.report()
                self.assertIs(report["pass"], get_status == 404)
                self.assertEqual(report["vantage"], "external fixture")
                observed = {(row["host"], row["path"], row["port"], row["method"]): row["verdict"]
                            for row in report["results"]}
                self.assertEqual(observed[host, path, 80, "POST"], expected_verdict)
                for endpoint in ("/admin", "/admin/", "/admin/master/console/", "/realms/master",
                                 "/realms/master/.well-known/openid-configuration", "/realms/master/protocol/openid-connect/certs",
                                 "/realms/master/protocol/openid-connect/token"):
                    for method in ("GET", "POST"):
                        for port in (80, 443):
                            self.assertIn((host, endpoint, port, method), observed)
                self.assertIn((address, "/admin/", 443, "GET"), observed)

    def test_keycloak_probe_verifies_tls_and_omits_raw_redirect(self):
        with patch.object(external_probe.socket, "create_connection"), \
                patch.object(external_probe, "VERIFIED_TLS") as tls, \
                patch.object(external_probe.http.client, "HTTPConnection") as connection:
            stream = MagicMock()
            connection.return_value.getresponse.return_value = stream
            response = stream.__enter__.return_value
            response.status = 302
            response.getheader.return_value = "https://auth.tache.ai/admin?code=synthetic"
            response.read.return_value = b""
            result = external_probe.req("auth.tache.ai", "GET", "/admin")
        tls.wrap_socket.assert_called_once()
        response.read.assert_called_once_with(len(external_probe.TRAEFIK_NOT_ROUTED) + 1)
        self.assertFalse(result["redirectToRequestHttps"])
        self.assertNotIn("synthetic", json.dumps(result))

    def test_json_404_is_detected_by_request_and_is_not_closed(self):
        path = "/realms/tache/alias"
        for media_type, body in (("application/problem+json; charset=UTF-8", b"null"), (None, b' {"error":404}')):
            with self.subTest(media_type=media_type), patch.object(external_probe.socket, "create_connection"), \
                    patch.object(external_probe, "VERIFIED_TLS"), \
                    patch.object(external_probe.http.client, "HTTPConnection") as connection:
                response = connection.return_value.getresponse.return_value.__enter__.return_value
                response.status = 404
                response.getheader.side_effect = {"Content-Type": media_type}.get
                response.read.return_value = body
                result = external_probe.req("auth.tache.ai", "GET", path)
                self.assertTrue(result["jsonResponse"])
                self.assertEqual(external_probe.classify(result, {}), "open")

    def test_registry_collection_reaches_paginated_tags_and_referrers(self):
        manifest = b'{"schemaVersion":2,"manifests":[]}'
        artifact = b'{"artifactType":"application/example","blobs":[]}'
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
                login_form = b'<form id="kc-form-login" action="/realms/tache/login-actions/authenticate"><link href="/resources/style.css">'
                replies = {
                    base + "/.well-known/openid-configuration": (200, {}, json.dumps({
                        "issuer": base, "jwks_uri": base + "/protocol/openid-connect/certs",
                        "token_endpoint": base + "/protocol/openid-connect/token",
                    })),
                    base + "/protocol/openid-connect/certs": (200, {}, b'{"keys":[{"kty":"RSA"}]}'),
                    base + "/protocol/openid-connect/token": (405, {}, b""),
                    zot: (302, {"Location": auth + "?client_id=zot"}, b""),
                    forgejo: (302, {"Location": auth + "?client_id=forgejo"}, b""),
                    auth + "?client_id=zot": (200, {}, login_form) if mode == "direct-instead" else (302, {"Location": broker}, b""),
                    auth + "?client_id=forgejo": (200, {}, login_form),
                    broker: (302, {"Location": microsoft}, b""),
                    callback: (callback_status, {}, b""),
                    "https://auth.tache.ai/resources/style.css": (200, {}, b""),
                    base + "/login-actions/authenticate": (200, {}, b"Invalid username or password"),
                }
                with patch.object(oidc_smoke, "get", side_effect=lambda op, url, data=None: replies[url]):
                    oidc_smoke.main(self.out_path)
                report = self.report()
                self.assertIs(report["pass"], expected)
                checks = {check["name"]: check["pass"] for check in report["checks"]}
                self.assertIs(checks["zot-broker-handoff"], mode != "direct-instead")
                if mode != "direct-instead":
                    self.assertIs(checks["zot-broker-callback-routed"], expected)

    def test_forgejo_requires_direct_login_with_valid_form_assets_and_refusal(self):
        auth_origin = "https://auth.tache.ai"
        base = auth_origin + "/realms/tache"
        protocol = base + "/protocol/openid-connect"
        auth = protocol + "/auth?client_id=forgejo&CODE=synthetic-code"
        form = b"<form action='../../login-actions/authenticate?to%6Ben=synthetic-token#synthetic-fragment' id='kc-form-login'>"
        assets = b'<link href="/resources/style.css?Access_Token=synthetic-asset"><script src="//other.example/tool.js">'
        broker = base + "/broker/microsoft/login"
        forgejo = "https://repository.tache.ai/user/oauth2/Keycloak"
        zot = "https://registry.hexalith.com/zot/auth/login?provider=oidc"
        cases = (
            ("valid", None),
            ("broker", "forgejo-login-page"),
            ("missing-form", "forgejo-login-page"),
            ("foreign-action", "forgejo-login-page"),
            ("other-realm-action", "forgejo-login-page"),
            ("other-tache-action", "forgejo-login-page"),
            ("foreign-auth", "forgejo-login-start"),
            ("auth-lookalike", "forgejo-login-start"),
            ("foreign-asset-only", "forgejo-login-assets"),
            ("asset-refused", "forgejo-login-assets"),
            ("invalid-login-open", "forgejo-login-post-invalid-user"),
            ("invalid-login-timeout", "forgejo-login-post-invalid-user"),
        )
        for mode, failed in cases:
            login_reply = {
                "broker": (302, {"Location": broker}, b""),
                "missing-form": (200, {}, assets),
                "foreign-action": (200, {}, b'<form id="kc-form-login" action="//other.example/login">' + assets),
                "other-realm-action": (200, {}, b'<form id="kc-form-login" action="/realms/other/login-actions/authenticate">' + assets),
                "other-tache-action": (200, {}, b'<form id="kc-form-login" action="/realms/tache/login-actions/reset-credentials">' + assets),
                "foreign-asset-only": (200, {}, form + b'<link href="//other.example/style.css">'),
            }.get(mode, (200, {}, form + assets))
            auth_redirect = {"foreign-auth": "https://other.example/", "auth-lookalike": protocol + "/auth-evil"}.get(mode, auth)
            asset_status = 404 if mode == "asset-refused" else 200
            refusal = {
                "invalid-login-open": (302, {}, b""),
                "invalid-login-timeout": ("TimeoutError", {}, b""),
            }.get(mode, (200, {}, b"Invalid username or password"))
            replies = {
                base + "/.well-known/openid-configuration": (200, {}, json.dumps({
                    "issuer": base, "jwks_uri": protocol + "/certs", "token_endpoint": protocol + "/token",
                })),
                protocol + "/certs": (200, {}, b'{"keys":[{"kty":"RSA"}]}'),
                protocol + "/token": (405, {}, b""),
                forgejo: (302, {"Location": auth_redirect}, b""),
                zot: (503, {}, b""),
                auth: login_reply,
                auth_origin + "/resources/style.css?Access_Token=synthetic-asset": (asset_status, {}, b""),
                base + "/login-actions/authenticate?to%6Ben=synthetic-token#synthetic-fragment": refusal,
            }
            with self.subTest(mode=mode), patch.object(oidc_smoke, "get", side_effect=lambda op, url, data=None: replies[url]) as get:
                oidc_smoke.main(self.out_path, vantage="external fixture")
                report = self.report()
                self.assertEqual(report["vantage"], "external fixture")
                self.assertNotIn("synthetic-", json.dumps(report))
                failed_checks = [check["name"] for check in report["checks"] if not check["pass"]]
                self.assertEqual(failed_checks, ["zot-login-start"] + ([failed] if failed else []))
                if mode == "valid":
                    post = get.call_args.args
                    self.assertEqual(post[1], base + "/login-actions/authenticate?to%6Ben=synthetic-token#synthetic-fragment")
                    self.assertIn(b"username=story-4-2-nonexistent-probe", post[2])

    def test_discovery_errors_record_only_actual_fallback_requests(self):
        base = "https://auth.tache.ai/realms/tache"
        protocol = base + "/protocol/openid-connect"
        discovery = base + "/.well-known/openid-configuration"
        valid = {"issuer": base, "jwks_uri": protocol + "/certs", "token_endpoint": protocol + "/token"}
        valid_keys = b'{"keys":[{"kty":"RSA"}]}'
        cases = (
            (b"not JSON", valid_keys, False, True),
            (b"[]", valid_keys, False, True),
            (json.dumps({"issuer": base}), valid_keys, False, True),
            (json.dumps(dict(valid, jwks_uri=None)), valid_keys, False, True),
            (json.dumps(dict(valid, token_endpoint="https://other.example/token")), valid_keys, False, True),
            (json.dumps(dict(valid, jwks_uri="https://auth.tache.ai:400/certs")), valid_keys, False, True),
            (json.dumps(dict(valid, jwks_uri=valid["jwks_uri"].replace("/tache/", "/other/"))), valid_keys, False, True),
            (json.dumps(dict(valid, token_endpoint=valid["token_endpoint"].replace("/tache/", "/other/"))), valid_keys, False, True),
            (json.dumps(dict(valid, token_endpoint=protocol + "/userinfo")), valid_keys, False, True),
            (json.dumps(valid), b'{"keys":null}', True, False),
            (json.dumps(valid), b'{"keys":[{}]}', True, False),
            (json.dumps(valid), b'{"keys":[{"kty":" "}]}', True, False),
            (json.dumps(valid), b"malformed", True, False),
        )
        for discovery_body, jwks_body, discovery_ok, jwks_ok in cases:
            replies = {discovery: (200, {}, discovery_body), protocol + "/certs": (200, {}, jwks_body),
                       protocol + "/token": (405, {}, b"")}

            def request(op, url):
                if url.startswith(("https://registry.hexalith.com/", "https://repository.tache.ai/")):
                    return 503, {}, b""
                return replies[url]

            with self.subTest(discovery=discovery_body, jwks=jwks_body), patch.object(oidc_smoke, "get", side_effect=request):
                oidc_smoke.main(self.out_path)
                report = self.report()
                checks = {check["name"]: check for check in report["checks"]}
                self.assertIs(checks["discovery"]["pass"], discovery_ok)
                self.assertIs(checks["jwks"]["pass"], jwks_ok)
                self.assertEqual(checks["jwks"]["url"], protocol + "/certs")
                self.assertEqual(checks["token-endpoint-routed"]["url"], protocol + "/token")
                self.assertFalse(report["pass"])

    def test_oidc_redaction_respects_query_boundaries_and_case(self):
        url = ("https://auth.tache.ai/code=path?Code=one&access%5ftoken=two&ID_TOKEN=three&"
               "refresh_token=four&ToKeN=five&state=six&client_data=seven&client_code=visible&"
               "client%5fsecret=eight&password=nine&client_assertion=ten&code_verifier=eleven&"
               "session_state=twelve#id_token=discard")
        self.assertEqual(oidc_smoke.strip(url), (
            "https://auth.tache.ai/code=path?Code=X&access%5ftoken=X&ID_TOKEN=X&refresh_token=X&"
            "ToKeN=X&state=X&client_data=X&client_code=visible&client%5fsecret=X&password=X&"
            "client_assertion=X&code_verifier=X&session_state=X"
        ))

    def test_oidc_transport_reports_network_failures_for_get_and_post(self):
        cases = (TimeoutError("discard"), oidc_smoke.urllib.error.URLError("discard"), OSError("discard"))
        for error in cases:
            with self.subTest(error=type(error).__name__):
                opener = Mock()
                opener.open.side_effect = error
                for data in (None, b"synthetic"):
                    self.assertEqual(oidc_smoke.get(opener, "https://auth.tache.ai/login", data),
                                     (type(error).__name__, {}, b""))

    def test_oidc_main_uses_selected_address_without_environment_proxy(self):
        host, fixture_ip = oidc_smoke.AUTH_HOST, "192.0.2.10"
        real_getaddrinfo = Mock(return_value=[])

        def request(op, url):
            self.assertFalse(any(isinstance(handler, oidc_smoke.urllib.request.ProxyHandler) and handler.proxies
                                 for handler in op.handlers))
            self.assertEqual(oidc_smoke.socket.getaddrinfo(host.upper(), 443), [])
            return "URLError", {}, b""

        with patch.object(oidc_smoke.socket, "getaddrinfo", real_getaddrinfo), \
                patch.dict(os.environ, {"HTTPS_PROXY": "http://proxy.invalid:3128"}), \
                patch.object(oidc_smoke, "get", side_effect=request):
            oidc_smoke.main(self.out_path, public_ip=fixture_ip)
            self.assertIs(oidc_smoke.socket.getaddrinfo, real_getaddrinfo)
        real_getaddrinfo.assert_called_with(fixture_ip, 443)
        self.assertIn(fixture_ip, self.report()["vantage"])
        self.assertFalse(self.report()["pass"])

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
                with self.assertRaises(recovery.socket.gaierror):
                    recovery.socket.getaddrinfo(recovery.PUBLIC_HOST, 443)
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
                self.assertEqual(report["publicOidcBlockScope"], "process-local")
                self.assertIs(report["pass"], blocked)

    def test_recovery_report_fails_for_unisolated_environment_and_malformed_200_responses(self):
        recovery = keycloak_recovery_check
        credential = self.out_path.with_name("credential.json")
        credential.write_text('{"clientId":"fixture","clientSecret":"synthetic"}')
        cases = (
            ("environment", {"PATH": "/usr/bin:/bin", "EXTRA": "discard"}, None),
            ("non-JSON token", {}, ("token", b"malformed")),
            ("wrong token type", {}, ("token", b'{"access_token":[]}')),
            ("non-object token", {}, ("token", b"[]")),
            ("non-list realms", {}, ("realms", b"{}")),
            ("non-object user", {}, ("users", b"[null]")),
            ("missing realm name", {}, ("realms", b'[{"realm":"master"},{"name":"tache"}]')),
        )
        for case, env, bad in cases:
            def request(url, data=None, headers=None):
                if url.startswith(f"https://{recovery.PUBLIC_HOST}/"):
                    try:
                        recovery.socket.getaddrinfo(recovery.PUBLIC_HOST, 443)
                    except recovery.socket.gaierror:
                        return "URLError", b""
                if data and b"client_secret=wrong" in data:
                    return 401, b"{}"
                for suffix, payload in (("token", b'{"access_token":"synthetic-token"}'),
                                        ("realms", b'[{"realm":"master"},{"realm":"tache"}]'),
                                        ("users", b'[{"username":"jpiquot"}]')):
                    if url.split("?")[0].endswith("/" + suffix):
                        return 200, bad[1] if bad and suffix == bad[0] else payload
                self.fail(f"unexpected recovery request {url}")

            with self.subTest(case=case), patch.object(recovery, "call", side_effect=request), \
                    patch.dict(os.environ, env, clear=True):
                recovery.main(credential, self.out_path, "fixture")
                report = self.report()
                self.assertIs(report["environmentIsolated"], case != "environment")
                self.assertTrue(report["publicOidcBlockedInSession"])
                self.assertEqual(report["wrongSecretStatus"], 401)
                self.assertFalse(report["pass"])
                self.assertNotIn("synthetic-token", json.dumps(report))

    def test_real_recovery_transport_blocks_public_lookup_even_with_https_proxy(self):
        recovery = keycloak_recovery_check
        real_getaddrinfo = Mock(side_effect=AssertionError("unexpected external resolution"))
        with patch.object(recovery.socket, "getaddrinfo", real_getaddrinfo), \
                patch.dict(os.environ, {"HTTPS_PROXY": "http://proxy.invalid:3128"}, clear=True):
            with recovery.public_oidc_blocked() as blocked:
                self.assertTrue(blocked)
                with self.assertRaises(recovery.socket.gaierror):
                    recovery.socket.getaddrinfo(recovery.PUBLIC_HOST, 443)
            self.assertIs(recovery.socket.getaddrinfo, real_getaddrinfo)
        real_getaddrinfo.assert_not_called()

    def test_registry_report_fails_for_empty_catalog_and_catalog_errors(self):
        credential = self.out_path.with_name("credential.json")
        credential.write_text('{"username":"fixture","password":"synthetic"}')
        for status, body, problem in ((200, b'{"repositories":[]}', None), (503, b"", 503), (200, b"bad", "invalid-list")):
            client = Mock()
            client.call.return_value = (status, {}, body)
            with self.subTest(status=status, body=body), patch.object(registry_closure, "Client", return_value=client):
                registry_closure.main([credential, self.out_path])
                self.assertFalse(self.report()["pass"])
                self.assertEqual(self.report()["repositories"], {})
                self.assertEqual(self.report().get("catalogStatus"), problem)


class RegistryTransportTests(unittest.TestCase):
    def test_cross_origin_registry_path_passes_no_credentials_to_transport(self):
        client = oci.Client("https://registry.example", "fixture", "synthetic")
        with patch.object(client.opener, "open") as transport:
            for url in ("https://other.example/artifact", "//other.example/page", "http://registry.example/artifact"):
                with self.subTest(url=url), self.assertRaisesRegex(ValueError, "outside configured origin"):
                    client.call("GET", url)
            transport.assert_not_called()

    def test_same_origin_registry_request_passes_basic_auth_to_transport(self):
        client = oci.Client("https://registry.example", "fixture", "synthetic")
        response = MagicMock()
        response.__enter__.return_value.status = 200
        response.__enter__.return_value.headers = {}
        response.__enter__.return_value.read.return_value = b"{}"
        with patch.object(client.opener, "open", return_value=response) as transport:
            self.assertEqual(client.call("GET", "https://registry.example:443/v2/_catalog"), (200, {}, b"{}"))
            request = transport.call_args.args[0]
            self.assertEqual(request.get_header("Authorization"), "Basic Zml4dHVyZTpzeW50aGV0aWM=")
            self.assertEqual(request.full_url, "https://registry.example:443/v2/_catalog")

    def test_registry_redirect_only_retains_credentials_at_the_same_origin(self):
        handler = oci.RegistryRedirect()
        request = oci.urllib.request.Request("https://registry.example/start", headers={"Authorization": "Basic synthetic"})
        self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, "https://other.example/next"))
        same_origin = handler.redirect_request(request, None, 302, "", {}, "https://registry.example:443/next")
        self.assertEqual(same_origin.get_header("Authorization"), "Basic synthetic")

    def test_registry_redirect_declines_malformed_and_non_http_destinations(self):
        handler = oci.RegistryRedirect()
        request = oci.urllib.request.Request("https://registry.example/start")
        for url in ("https://[malformed", "https://registry.example:extra/path", "file:///etc/none"):
            with self.subTest(url=url):
                self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, url))
        headers = Message()
        headers["Location"] = "https://[malformed"
        self.assertIsNone(handler.http_error_308(request, None, 308, "", headers))

    def test_registry_basic_auth_requires_password_and_ignores_environment_proxy(self):
        with self.assertRaisesRegex(ValueError, "requires a password"):
            oci.Client("https://registry.example", "fixture")
        with patch.dict(os.environ, {"HTTPS_PROXY": "http://proxy.invalid:3128"}):
            client = oci.Client("https://registry.example", "fixture", "synthetic")
        self.assertFalse(any(isinstance(handler, oci.urllib.request.ProxyHandler) and handler.proxies
                             for handler in client.opener.handlers))

    def test_registry_list_rejects_repeated_pages_and_missing_list(self):
        client = Mock()
        for headers, body, problem in (
            ({"Link": '</v2/repo/tags/list>; rel="next"'}, b'{"tags":[]}', "pagination-loop"),
            ({}, b"{}", "invalid-list"),
        ):
            client.call.return_value = (200, headers, body)
            with self.subTest(problem=problem), self.assertRaisesRegex(registry_closure.ListError, problem):
                registry_closure.paged(client, "/v2/repo/tags/list", "tags")

    def test_registry_list_reads_multiple_links_and_unquoted_next(self):
        headers = Message()
        headers["Link"] = '</v2/repo/tags/list?page=0>; rel="prev"'
        headers["Link"] = '<?page=2>; title="page; two, next"; rel=next; type="application/json", </ignored>; rel=last'
        client = Mock()
        client.call.side_effect = [(200, headers, b'{"tags":["one"]}'), (200, {}, b'{"tags":["two"]}')]
        self.assertEqual(registry_closure.paged(client, "/v2/repo/tags/list", "tags"), ["one", "two"])
        self.assertEqual(client.call.call_args.args, ("GET", "/v2/repo/tags/list?page=2"))

    def test_registry_list_rejects_malformed_or_out_of_scope_continuation(self):
        client = oci.Client("https://registry.example")
        path = "/v2/repo/tags/list"
        for header in ('<>; rel="next"', '<?page=2; rel=next', '<?page=2>; rel="next', '<?page=%xy>; rel=next',
                       '<https://[malformed>; rel="next"', '<?page=2#fragment>; rel=next',
                       '<https://other.example/v2/repo/tags/list?page=2>; rel=next',
                       '<https://registry.example/v2/other/tags/list?page=2>; rel=next',
                       '</v2/_catalog?page=2>; rel=next'):
            with self.subTest(header=header), patch.object(client, "call", return_value=(200, {"Link": header}, b'{"tags":[]}')) as call:
                with self.assertRaisesRegex(registry_closure.ListError, "invalid-list"):
                    registry_closure.paged(client, path, "tags")
                call.assert_called_once_with("GET", path, same_path_redirect=True)

    def test_listing_accepts_same_path_and_origin_continuations_only(self):
        client = oci.Client("https://registry.example")
        path = "/v2/repo/tags/list"
        for url in (f"https://registry.example:443{path}?page=2", f"//registry.example{path}?page=2"):
            first = (200, {"Link": f"<{url}>; rel=next"}, b'{"tags":["one"]}')
            second = (200, {}, b'{"tags":["two"]}')
            with self.subTest(url=url), patch.object(client, "call", side_effect=[first, second]) as call:
                self.assertEqual(registry_closure.paged(client, path, "tags"), ["one", "two"])
                self.assertEqual(call.call_args.args, ("GET", path + "?page=2"))
        handler = oci.RegistryRedirect()
        request = oci.urllib.request.Request(f"https://registry.example{path}")
        request.listing_path = path
        self.assertIsNone(handler.redirect_request(request, None, 302, "", {}, "https://registry.example/v2/_catalog"))
        accepted = handler.redirect_request(request, None, 302, "", {}, request.full_url + "?page=2")
        self.assertEqual(accepted.listing_path, path)

    def test_permission_probe_supports_optional_blobs(self):
        client = oci.Client("https://registry.example")
        blob = "sha256:" + "0" * 64
        with patch.object(client, "call", side_effect=[(401, {}, b"")] * 7) as transport:
            self.assertEqual(client.probe("repo", "tag"), {"catalog": 401, "tags": 401, "manifest": 401})
            self.assertEqual(client.probe("repo", "tag", blob),
                             {"catalog": 401, "tags": 401, "manifest": 401, "blob": 401})
        self.assertEqual(transport.call_args.args, ("GET", "/v2/repo/blobs/" + blob))


def registry_fixture():
    def descriptor(body, media_type):
        return {"digest": oci.sha256(body), "mediaType": media_type, "size": len(body)}

    config, layer, artifact_blob = b"config", b"layer", b"artifact"
    config_digest, layer_digest, artifact_blob_digest = map(oci.sha256, (config, layer, artifact_blob))
    child = json.dumps({"schemaVersion": 2, "config": descriptor(config, "application/vnd.oci.image.config.v1+json"),
                        "layers": [descriptor(layer, "application/vnd.oci.image.layer.v1.tar")]}).encode()
    child_digest = oci.sha256(child)
    index = json.dumps({"schemaVersion": 2, "manifests": [descriptor(child, "application/vnd.oci.image.manifest.v1+json")]}).encode()
    index_digest = oci.sha256(index)
    artifact = json.dumps({"artifactType": "application/example", "blobs": [descriptor(artifact_blob, "application/octet-stream")]}).encode()
    artifact_digest = oci.sha256(artifact)
    manifests = {index_digest: index, child_digest: child, artifact_digest: artifact}
    blobs = {config_digest: config, layer_digest: layer, artifact_blob_digest: artifact_blob}
    replies = {("GET", "/v2/repo/tags/list?n=1000"): (200, {}, b'{"tags":["tag"]}')}
    for reference, body in {"tag": index, **manifests}.items():
        replies["GET", "/v2/repo/manifests/" + reference] = (200, {}, body)
    for digest, blob in blobs.items():
        replies["HEAD", "/v2/repo/blobs/" + digest] = (200, {}, b"")
        replies["GET", "/v2/repo/blobs/" + digest] = (200, {}, blob)
    for digest in manifests:
        replies["GET", "/v2/repo/referrers/" + digest] = (200, {}, b'{"manifests":[]}')
    referrer_path = "/v2/repo/referrers/" + index_digest
    replies["GET", referrer_path] = (200, {"Link": "<?page=2>; rel=next"}, b'{"manifests":[]}')
    replies["GET", referrer_path + "?page=2"] = (200, {}, json.dumps({"manifests": [{"digest": artifact_digest}]}))
    replies["GET", "/v2/repo/referrers/" + artifact_digest] = (200, {}, json.dumps({"manifests": [{"digest": index_digest}]}))
    return replies, index_digest, child_digest, artifact_digest, manifests, blobs


class RegistryGraphTests(unittest.TestCase):
    def setUp(self):
        self.client = oci.Client("https://registry.example")
        self.replies, self.index, self.child, self.artifact, self.manifests, self.blobs = registry_fixture()

        def request(method, path, **kwargs):
            reply = self.replies[method, path]
            if isinstance(reply, Exception):
                raise reply
            return reply

        self.transport = self.enterContext(patch.object(self.client, "call", side_effect=request))

    def requested(self):
        return [call.args for call in self.transport.call_args_list]

    def test_pull_hashes_children_and_paginated_referrers_for_tag_or_digest(self):
        for ref in ("tag", self.index):
            with self.subTest(reference=ref):
                result = self.client.pull("repo", ref)
                self.assertTrue(result["ok"])
                self.assertEqual(result["manifestDigest"], self.index)
                self.assertEqual(result["children"], [{"digest": self.child, "ok": True}])
                self.assertEqual(result["referrers"], [{"digest": self.artifact, "ok": True}])
                self.assertEqual(result["blobs"], len(self.blobs))
                self.assertEqual(result["bytes"], sum(map(len, self.manifests.values())) + sum(map(len, self.blobs.values())))
                self.assertEqual(self.requested().count(("GET", "/v2/repo/referrers/" + self.index)), 1)
                self.transport.reset_mock()

    def test_pull_propagates_child_failure_and_does_not_count_unverified_blobs(self):
        config, layer, artifact_blob = self.blobs
        self.replies["GET", "/v2/repo/manifests/" + self.child] = (200, {}, b"wrong bytes")
        self.replies["GET", "/v2/repo/blobs/" + artifact_blob] = (200, {}, b"bad artifact")
        result = self.client.pull("repo", self.index)
        self.assertFalse(result["ok"])
        self.assertEqual(result["children"], [{"digest": self.child, "ok": False}])
        self.assertEqual(result["referrers"], [{"digest": self.artifact, "ok": False}])
        self.assertEqual(result["blobs"], 0)
        self.assertEqual(result["bytes"], len(self.manifests[self.index]) + len(self.manifests[self.artifact]))
        self.assertNotIn(("GET", "/v2/repo/blobs/" + config), self.requested())

        self.replies["GET", "/v2/repo/manifests/" + self.child] = (200, {}, self.manifests[self.child])
        self.replies["GET", "/v2/repo/blobs/" + layer] = (404, {}, b"missing")
        result = self.client.pull("repo", self.child)
        self.assertFalse(result["ok"])
        self.assertEqual(result["blobs"], 1)
        self.assertEqual(result["bytes"], len(self.manifests[self.child]) + len(self.blobs[config]))
        self.assertEqual(result["failedBlobs"], [{"digest": layer, "status": 404}])

    def test_pull_refuses_invalid_digest_and_malformed_200_responses(self):
        self.assertFalse(self.client.pull("repo", "sha512:abcd")["ok"])
        self.transport.assert_not_called()
        for body in (b"not JSON", b"{}", b'{"manifests":null}', b'{"config":null,"layers":[]}',
                     b'{"blobs":[{"digest":"sha512:abcd"}]}'):
            with self.subTest(body=body):
                self.replies["GET", "/v2/repo/manifests/tag"] = (200, {}, body)
                self.assertFalse(self.client.pull("repo", "tag")["ok"])
        self.replies["GET", "/v2/repo/referrers/" + self.index] = (200, {}, b'{"manifests":null}')
        result = self.client.pull("repo", self.index)
        self.assertFalse(result["ok"])
        self.assertEqual(result["referrersStatus"], "invalid-list")

    def test_closure_walks_index_and_uses_head_for_all_blob_types(self):
        closure = registry_closure.repo_closure(self.client, "repo")
        self.assertEqual(closure["tags"], {"tag": self.index})
        self.assertEqual(closure["missing"], [])
        self.assertEqual(closure["objects"], sorted(self.manifests.keys() | self.blobs.keys()))
        for blob in self.blobs:
            self.assertIn(("HEAD", "/v2/repo/blobs/" + blob), self.requested())
            self.assertNotIn(("GET", "/v2/repo/blobs/" + blob), self.requested())

    def test_closure_reports_unavailable_blobs_referrer_list_and_worker_errors(self):
        config, layer, artifact_blob = self.blobs
        self.replies["HEAD", "/v2/repo/blobs/" + config] = (404, {}, b"")
        self.replies["HEAD", "/v2/repo/blobs/" + layer] = TimeoutError("discard")
        self.replies["GET", "/v2/repo/referrers/" + self.artifact] = (503, {}, b"")
        closure = registry_closure.repo_closure(self.client, "repo")
        expected = sorted([{"ref": config, "status": 404}, {"ref": layer, "status": "TimeoutError"},
                           {"ref": "referrers:" + self.artifact, "status": 503}], key=lambda item: item["ref"])
        self.assertEqual(closure["missing"], expected)
        self.assertIn(artifact_blob, closure["objects"])
        self.assertEqual(closure["tags"], {"tag": self.index})

        self.replies["GET", "/v2/repo/tags/list?n=1000"] = (503, {}, b"")
        with self.assertRaisesRegex(registry_closure.ListError, "503"):
            registry_closure.repo_closure(self.client, "repo")

    def test_closure_rejects_malformed_manifest_or_unusable_continuation(self):
        for body, status in ((b"not JSON", "invalid-manifest"), (b"{}", "invalid-manifest"), (b'{"layers":null}', "invalid-manifest"),
                             (b'{"manifests":[{"digest":"sha512:abcd"}]}', "invalid-descriptor")):
            with self.subTest(body=body):
                self.replies["GET", "/v2/repo/manifests/tag"] = (200, {}, body)
                missing = registry_closure.repo_closure(self.client, "repo")["missing"]
                self.assertEqual(missing, [{"ref": "tag", "status": status}])
        off_origin = "https://other.example/next"
        self.replies["GET", "/v2/repo/tags/list?n=1000"] = (200, {"Link": f"<{off_origin}>; rel=next"}, b'{"tags":["tag"]}')
        with self.assertRaisesRegex(registry_closure.ListError, "invalid-list"):
            registry_closure.repo_closure(self.client, "repo")


class RegistryPushTests(unittest.TestCase):
    def setUp(self):
        self.client = oci.Client("https://registry.example")
        self.layout = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.blobs = self.layout / "blobs" / "sha256"
        self.blobs.mkdir(parents=True)
        self.config = b"config"
        self.config_digest = self.save_blob(self.config)
        self.layer_digest = self.save_blob(b"layer")
        self.manifest_type = "application/vnd.oci.image.manifest.v1+json"
        self.manifest = json.dumps({"config": {"digest": self.config_digest}, "layers": [{"digest": self.layer_digest}]}).encode()
        self.manifest_digest = self.save_blob(self.manifest)
        self.write_index(self.manifest_digest)
        self.transport = self.enterContext(patch.object(self.client, "call"))

    def save_blob(self, data):
        digest = oci.sha256(data)
        (self.blobs / digest.split(":")[1]).write_bytes(data)
        return digest

    def write_index(self, digest):
        (self.layout / "index.json").write_text(json.dumps({"manifests": [{"digest": digest, "mediaType": self.manifest_type}]}))

    def test_push_uploads_verified_blob_then_requires_manifest_digest_header(self):
        for returned_digest in (self.manifest_digest, self.layer_digest, None):
            with self.subTest(returned_digest=returned_digest):
                self.transport.reset_mock()
                self.transport.side_effect = [(404, {}, b""), (202, {"Location": "job?state=upload"}, b""),
                                              (201, {}, b""), (200, {}, b""),
                                              (201, {"Docker-Content-Digest": returned_digest}, b"")]
                result = self.client.push_layout(self.layout, "repo", "tag")
                self.assertIs(result["ok"], returned_digest == self.manifest_digest)
                upload = self.transport.call_args_list[2]
                upload_url = f"https://registry.example/v2/repo/blobs/uploads/job?state=upload&digest={self.config_digest.replace(':', '%3A')}"
                self.assertEqual(upload.args, ("PUT", upload_url))
                self.assertEqual(upload.kwargs["data"], self.config)
                publication = self.transport.call_args
                self.assertEqual(publication.args, ("PUT", "/v2/repo/manifests/tag"))
                self.assertEqual(publication.kwargs, {"data": self.manifest, "headers": {"Content-Type": self.manifest_type}})

    def test_push_rejects_invalid_descriptor_or_mismatched_manifest_before_network(self):
        self.write_index("sha256:../../invalid")
        self.assertFalse(self.client.push_layout(self.layout, "repo", "tag")["ok"])
        self.write_index(self.manifest_digest)
        (self.blobs / self.manifest_digest.split(":")[1]).write_bytes(b"wrong manifest")
        self.assertEqual(self.client.push_layout(self.layout, "repo", "tag")["step"], "manifest-digest-mismatch")
        self.transport.assert_not_called()

    def test_push_rejects_mismatched_blob_or_missing_upload_location(self):
        self.transport.side_effect = [(404, {}, b""), (202, {}, b"")]
        self.assertEqual(self.client.push_layout(self.layout, "repo", "tag")["step"], "start-upload")
        self.assertEqual([call.args[0] for call in self.transport.call_args_list], ["HEAD", "POST"])

        self.transport.reset_mock()
        self.transport.side_effect = [(404, {}, b"")]
        (self.blobs / self.config_digest.split(":")[1]).write_bytes(b"wrong config")
        result = self.client.push_layout(self.layout, "repo", "tag")
        self.assertFalse(result["ok"])
        self.assertEqual(result["step"], "blob-digest-mismatch")
        self.transport.assert_called_once_with("HEAD", "/v2/repo/blobs/" + self.config_digest)


if __name__ == "__main__":
    unittest.main()
