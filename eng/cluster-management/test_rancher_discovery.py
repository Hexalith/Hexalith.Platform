import base64
from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import rancher_discovery as rd


def request(path, credential=True, status=None, accept="application/json", query=None):
    return {"path": path, "credential": credential, "status": status or [200], "accept": accept, "query": query or {}}


def sample(*tail):
    return {
        "operation": "native-discovery-get-only", "attemptId": "s428-native-test",
        "vantage": {"hostname": socket.gethostname(), "uid": os.getuid()},
        "native": {"firstNamespaceUid": rd.CLUSTER_UID,
                   "requests": [request(rd.IDENTITY_PATH), request(rd.IDENTITY_PATH, False, [401,403]), *tail]},
        "budget": {"secondsPerRequest":10, "maxPages":2, "requests":4, "responseBytes":8192, "totalBytes":16384},
        "window":{"beginUtc":"2026-12-05T07:00:00+00:00","endUtc":"2026-12-05T09:00:00+00:00"},
    }


def identity(uid=rd.CLUSTER_UID):
    return (200, rd.canon({"apiVersion":"v1", "kind":"Namespace", "metadata":{"name":"kube-system", "uid":uid}}))


class RancherDiscoveryTests(unittest.TestCase):
    def test_two_day_window_requires_the_exact_bound_closeout_profile(self):
        p = sample(request("/version"))
        p["window"]["endUtc"] = "2026-12-07T07:00:00+00:00"
        with self.assertRaisesRegex(ValueError, "window-too-long"):
            rd.validate_scope(p)
        scope = json.loads(rd.CLOSEOUT_SCOPE.read_bytes())
        p.update(operation=scope["operation"], attemptId="s428-native-closeout-test",
                 native=scope["native"], budget=scope["budget"],
                 boundTools=[{"path": str(path), "sha256": rd.digest(path.read_bytes())}
                             for path in (rd.CLOSEOUT_SCOPE, Path(rd.__file__).resolve())])
        rd.validate_scope(p)
        for key, value, reason in (
            ("boundTools", [], "closeout-procedure-or-scope-not-bound"),
            ("budget", p["budget"] | {"requests": 106}, "closeout-scope-changed"),
            ("window", p["window"] | {"endUtc": "2026-12-07T07:00:01+00:00"}, "window-too-long"),
            ("native", p["native"] | {"requests": p["native"]["requests"][:-1]}, "closeout-scope-changed"),
        ):
            with self.subTest(key=key), self.assertRaisesRegex(ValueError, reason):
                rd.validate_scope(deepcopy(p) | {key: value})

    def test_uid_gate_requires_successful_encrypted_readback_before_any_later_request(self):
        for reply, error, capture_error in [
                (identity("wrong"), "identity-mismatch", None),
                (identity(), "readback-mismatch", ValueError("readback-mismatch")),
                (None, "transport-failed", None)]:
            with self.subTest(error=error):
                requests = []
                def wire(row, target, timeout, limit):
                    requests.append(target)
                    if reply is None:
                        raise rd.ssl.SSLCertVerificationError("untrusted CA")
                    return reply
                def capture(n, body):
                    if capture_error:
                        raise capture_error
                with self.assertRaisesRegex(ValueError, error):
                    rd.collect(sample(request("/version")), wire, capture, lambda: 10)
                self.assertEqual(requests, [rd.IDENTITY_PATH])

    def test_proposed_scope_rejects_escape_by_proxy_secret_or_query(self):
        for bad in (request("/api/v1/nodes/x/proxy"),
                    request("/api/v1/namespaces/kube-system/secrets"),
                    request("/api/v1/nodes", query={"limit":100, "continue":"attacker-set"}),
                    request("/api/v1/%2e%2e")):
            with self.assertRaises(ValueError):
                rd.validate_scope(sample(bad))
        rd.validate_scope(sample(request("/version")))

    def test_continuation_is_opaque_and_preserves_snapshot(self):
        def page(version, token, uid):
            return (200, rd.canon({"items":[{"metadata":{"uid":uid}}], "metadata":{"continue":token,"resourceVersion":version}}))
        for changed in (False, True):
            p=sample(request("/api/v1/nodes",query={"limit":100}))
            replies=iter([identity(), (403,b"{}"), page("7","a/b&c", "one"),
                          page("8" if changed else "7","", "two")])
            captured=[]
            def operation():
                return rd.collect(p, lambda *args: next(replies), lambda i,x: captured.append(x), lambda: 10)
            if changed:
                with self.assertRaisesRegex(ValueError, "snapshot"):
                    operation()
            else:
                self.assertEqual(operation(),4)
            self.assertTrue(all(x["method"]=="GET" for x in captured))
            self.assertEqual(captured[-1]["request"],"/api/v1/nodes?limit=100&continue=a%2Fb%26c")

    def test_secret_downgrade_is_not_retained_and_annotations_are_stripped(self):
        row=request("/api/v1/namespaces/kubesphere-system/secrets/kubeconfig-jpiquot",accept=rd.META)
        p=sample(row)
        for allowed in (False,True):
            actual=rd.canon({"kind":"PartialObjectMetadata" if allowed else "Secret","apiVersion":"meta.k8s.io/v1",
                             "metadata":{"name":"kubeconfig-jpiquot","annotations":{"sensitive":"synthetic"}}})
            replies=iter([identity(),(403,b"{}"),(200,actual)])
            captured=[]
            def operation():
                return rd.collect(p, lambda *args: next(replies), lambda i,x: captured.append(x), lambda: 10)
            if allowed:
                self.assertEqual(operation(),3)
                self.assertNotIn(b"synthetic",base64.b64decode(captured[-1]["bodyBase64"]))
            else:
                with self.assertRaisesRegex(ValueError,"metadata"):
                    operation()
                self.assertNotIn("bodyBase64", captured[-1])

    def test_untrusted_or_changed_ca_never_reaches_transport(self):
        import yaml
        cert=lambda b:base64.b64encode(b).decode()
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"config"
            f.write_text(yaml.safe_dump({"contexts":[{"name":"test","context":{"cluster":"local","user":"me"}}],
                 "clusters":[{"name":"local","cluster":{"server":"https://127.0.0.1:6443","certificate-authority-data":cert(b"wrong")}}],
                 "users":[{"name":"me","user":{"client-certificate-data":cert(b"client"),"client-key-data":cert(b"fake")}}]}))
            f.chmod(0o600)
            p={"native":{"credentialRef":str(f),"configurationSha256":rd.digest(f.read_bytes()),
              "context":"test","origin":"https://127.0.0.1:6443","tlsServerName":"127.0.0.1",
              "caSha256":rd.digest(b"pinned"),"clientCertificateSha256":rd.digest(b"client")}}
            with patch.object(rd.ssl,"SSLContext") as install, self.assertRaisesRegex(ValueError,"ca-or-client"):
                rd.ssl_contexts(p)
            install.assert_not_called()

    def test_failed_encryption_or_readback_is_refused(self):
        c={"age":{"path":"/unused"},"ownerRecipient":"one","readbackRecipient":"two","readbackIdentity":"/unused"}
        cipher=b"age-encryption.org/v1\nexample"
        with tempfile.TemporaryDirectory() as tmp, \
                patch.object(rd,"ssh_recipient_tag",side_effect=lambda key:key), \
                patch.object(rd,"recipient_stanzas",return_value=[{"type":"ssh-ed25519","tag":k} for k in ("one","two")]):
            path=Path(tmp)/"attempt.age"
            with patch.object(rd.subprocess,"run",side_effect=subprocess.CalledProcessError(1,"age")), \
                    self.assertRaises(subprocess.CalledProcessError):
                rd.store(path,b"secret",c)
            self.assertFalse(path.exists())
            good=subprocess.CompletedProcess([],0,cipher)
            mismatch=subprocess.CompletedProcess([],0,b"not the result")
            with patch.object(rd.subprocess,"run",side_effect=[good,mismatch]), self.assertRaisesRegex(ValueError,"readback"):
                rd.store(path,b"secret",c)
            self.assertEqual(path.read_bytes(),cipher)

    def test_main_refuses_destination_inside_git_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            td = Path(tmp)
            td.chmod(0o700)
            age_bin = td / "age"
            age_bin.write_text("#!/bin/sh\nexit 0\n")
            age_bin.chmod(0o700)
            trust = td / "allowed"
            trust.write_text("admin ssh-ed25519 AAAA\n")
            trust.chmod(0o600)
            rb_key = td / "rb.key"
            rb_key.write_text("AGE-SECRET-KEY-1EXAMPLE\n")
            rb_key.chmod(0o600)
            custody_file = td / "custody.json"
            custody_file.write_text(json.dumps({
                "readbackIdentity": str(rb_key),
                "recipient": "ssh-ed25519 AAAA",
                "readbackRecipient": "age1example",
            }))
            custody_file.chmod(0o600)
            proc_file = td / "proc.md"
            proc_file.write_text("procedure\n")
            packet = sample(request("/version"))
            packet["operator"] = rd.ADMINISTRATOR
            inside_parent = rd.HERE.parents[1] / "eng" / "cluster-management"
            packet["procedure"] = {"path": str(proc_file), "sha256": rd.digest(proc_file.read_bytes())}
            packet["signingTrust"] = {"path": str(trust), "sha256": rd.digest(trust.read_bytes())}
            packet["boundTools"] = []
            packet["baselines"] = []
            packet["custody"] = {
                "age": {"path": str(age_bin), "sha256": rd.digest(age_bin.read_bytes())},
                "readbackIdentity": str(rb_key),
                "ownerRecipient": "ssh-ed25519 AAAA",
                "readbackRecipient": "age1example",
                "newDestination": str(inside_parent / "should-not-create-inside-git"),
            }
            cipher = b"synthetic-cipher"
            packet_file = td / "packet.age"
            packet_file.write_bytes(cipher)
            decision_file = td / "decision.json"
            decision_file.write_bytes(rd.canon(rd.approval_for(packet, cipher)))
            with patch.object(rd.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, rd.canon(packet))), \
                    patch.object(rd, "ssl_contexts", return_value=(None, None)), \
                    patch.object(rd, "check_private", return_value=None), \
                    patch.object(rd, "store", return_value=None):
                rc = rd.main([
                    "--packet", str(packet_file),
                    "--decision", str(decision_file),
                    "--custody", str(custody_file),
                    "--age", str(age_bin),
                    "--trust", str(trust),
                ])
            self.assertEqual(rc, 1)
            self.assertFalse((inside_parent / "should-not-create-inside-git").exists())

            # Same inputs with an outside-checkout destination succeed offline
            packet["custody"]["newDestination"] = str(td / "ok-outside")
            decision_file.write_bytes(rd.canon(rd.approval_for(packet, cipher)))
            with patch.object(rd.subprocess, "run", return_value=subprocess.CompletedProcess([], 0, rd.canon(packet))), \
                    patch.object(rd, "ssl_contexts", return_value=(None, None)), \
                    patch.object(rd, "check_private", return_value=None), \
                    patch.object(rd, "store", return_value=None):
                rc_ok = rd.main([
                    "--packet", str(packet_file),
                    "--decision", str(decision_file),
                    "--custody", str(custody_file),
                    "--age", str(age_bin),
                    "--trust", str(trust),
                ])
            self.assertEqual(rc_ok, 0)


if __name__ == "__main__":
    unittest.main()
