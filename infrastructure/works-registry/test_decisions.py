"""Offline tests of the protected Registry reader, including actual ssh-keygen."""

import contextlib
import copy
import dataclasses
import io
import os
import subprocess
import sys
import unittest
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch

import operator_service as service
from decision_fixtures import NAMESPACE, NOW, RUN, SUBJECT, fixture, uid, write


class Decisions(unittest.TestCase):
    def setUp(self):
        self.sample = self.enterContext(fixture())

    def test_exact_private_record_and_independent_role_assignments(self):
        f = self.sample
        holders = f.trust["principals"]
        self.assertEqual(holders["identity"]["approverRef"], holders["realm"]["approverRef"])
        run = f.read()
        self.assertEqual(run, service.WorksRegistryRun(
            RUN, uid(2), uid(3), uid(4), "2031-01-02T11:57:00Z", "2031-01-02T12:50:00Z",
            "00:05:00", SUBJECT, "sdk415-tree-q131-01", "http://127.0.0.1:19090/realms/hexalith-local",
            "https://registry-ui.works.test/oidc/callback", "https://registry-gateway.works.test/"))
        self.assertNotIn(SUBJECT, str(run))
        with self.assertRaises(dataclasses.FrozenInstanceError):
            run.Subject = uid(99)
        for value in (uid(999), "", None, {"runId": RUN, "trust": f.trust}):
            self.assertIsNone(f.read(run_id=value))

    def test_operational_handler_cannot_import_fixture_trust(self):
        f = self.sample
        with patch.object(service, "_ROOTS", f.roots):
            self.assertIsNone(service.read_run(RUN))
        # Even relabelling a fixture trust file cannot make the signatures operational.
        f.trust["namespace"] = service._NAMESPACE
        f.write_inputs()
        self.assertIsNone(service._read(RUN, f.roots, os.geteuid(), service._NAMESPACE, lambda: NOW))

    def test_signed_role_requires_matching_authorized_holder_and_namespace(self):
        f = self.sample
        for kwargs in ({"signer": "execute"}, {"namespace_for": "identity"}):
            f.sign("realm", **kwargs)
            self.assertIsNone(f.read())
        f.sign("realm")
        self.assertIsNotNone(f.read())
        for field, value in (("role", "platform-identity"), ("approverRef", "*"),
                             ("publicKey", "arbitrary-key")):
            with patch.dict(f.trust["principals"]["realm"], {field: value}):
                f.write_inputs()
                self.assertIsNone(f.read())
        del f.trust["principals"]["realm"]
        f.write_inputs()
        self.assertIsNone(f.read())

    def test_one_holder_can_have_distinct_keys_but_one_key_cannot_name_two_holders(self):
        f = self.sample
        pins = f.trust["principals"]
        pins["execute"]["approverRef"] = pins["identity"]["approverRef"]
        f.write_inputs()
        f.approve()
        self.assertIsNotNone(f.read())
        f.sign("execute", signer="identity")
        self.assertIsNone(f.read())
        pins["realm"]["approverRef"] = uid(99)
        f.write_inputs()
        f.approve()
        self.assertIsNone(f.read())

    def test_exact_bytes_verified_before_any_decision_is_parsed(self):
        f = self.sample
        data = (f.current / "execute.json").read_bytes() + b" "
        write(f.current / "execute.json", data)
        f.decisions["execute"]["digest"] = service._digest(data)
        f.publish()
        with patch.object(service, "_parse", wraps=service._parse) as parser:
            self.assertIsNone(f.read())
            parsed = [call.args[0] for call in parser.call_args_list]
            for purpose in service._ROLES:
                self.assertNotIn((f.current / (purpose + ".json")).read_bytes(), parsed)
        f.sign("execute", data)
        self.assertIsNotNone(f.read())

    def test_signed_malformed_cards_never_authorize(self):
        f = self.sample
        raw = (f.current / "execute.json").read_bytes()
        for case, data in enumerate((
            b"[]", b"\xff", b" ", b'{"a":' + b"[" * 1500 + b"]" * 1500 + b"}",
            raw.replace(b'"schemaVersion":1', b'"schemaVersion":true'),
            raw.replace(b'"schemaVersion":1', b'"schemaVersion":1.0'),
            raw.replace(b'"schemaVersion":1', b'"schemaVersion":NaN'),
            raw.replace(b'"schemaVersion":1', b'"schemaVersion":Infinity'),
            raw.replace(b'"schemaVersion":1', b'"schemaVersion":1e9999'),
            raw.replace(b'"depth":32', b'"depth":32,"depth":32'),
            raw.replace(b'"purpose":"execute"', b'"purpose":"execute","purpose":"execute"'),
            raw + raw, raw + b"\0",
        )):
            with self.subTest(case=case):
                self.assertNotEqual(data, raw)
                f.sign("execute", data)
                f.publish()
                self.assertIsNone(f.read())

    def test_invalid_or_unrecognized_signed_envelope_fields(self):
        f = self.sample
        for key, value in (
            ("schemaVersion", 2), ("purpose", "realm"), ("role", "realm-operator"),
            ("approverRef", uid(20)), ("decisionRef", " "), ("decisionRef", f.cards["identity"]["decisionRef"]),
            ("runId", uid(2)), ("decisionId", uid(0)), ("revocationRef", uid(777)), ("disposition", "WITHHELD"),
            ("requestDigest", "a" * 64), ("selectionDigest", "0" * 64),
            ("allowedActions", ["*"]), ("dependencies", []), ("trust", f.trust), ("extra", None),
            ("decidedAtUtc", "2031-01-02T11:00:00Z"), ("validFromUtc", "2031-01-02T11:00:00+00:00"),
            ("expiresAtUtc", "2031-02-29T11:00:00Z"), ("validFromUtc", "2031-01-02T11:00:00"),
        ):
            with self.subTest(field=key), patch.dict(f.cards["execute"], {key: value}):
                f.sign("execute")
                f.publish()
                self.assertIsNone(f.read())
        del f.cards["execute"]["role"]
        f.sign("execute")
        f.publish()
        self.assertIsNone(f.read())

    def test_execution_requires_exact_prior_ids_and_byte_digests(self):
        f = self.sample
        for purpose in ("identity", "realm"):
            data = service._canonical(f.cards[purpose])
            f.sign(purpose, data + b"\n")
            f.publish()
            self.assertIsNone(f.read())
            f.sign(purpose, data)
        f.publish()
        self.assertIsNotNone(f.read())
        for key in ("decisionId", "digest"):
            first, second = f.cards["execute"]["dependencies"]
            with patch.dict(first, {key: second[key]}):
                f.sign("execute")
                f.publish()
                self.assertIsNone(f.read())

    def test_signed_selection_cannot_expand_proposal(self):
        f = self.sample
        for key, value in (
            ("environment", "Production"), ("depth", 31), ("quota", True), ("writers", 2),
            ("issuer", "https://issuer.invalid"), ("redirectUri", "https://invalid.example/callback"),
            ("gatewayOrigin", "http://registry-gateway.works.test/"), ("tenant", "sdk415-tree-other"),
            ("client", "mcpcli"), ("audience", "other"), ("surface", "agent"), ("permissions", ["*"]),
            ("status", "general"), ("starts", [1]), ("streams", [["work/*"]]), ("controls", []),
            ("roles", ["admin"]), ("session", "indirect"), ("refresh", "offline"),
            ("syntheticIdentity", True), ("fixtureSigning", True), ("exchange", True),
        ):
            with self.subTest(field=key), patch.dict(f.selection["policy"], {key: value}):
                f.write_inputs()
                f.approve()
                self.assertIsNone(f.read())

    def test_ordinary_mapping_and_independent_evidence_are_required(self):
        f = self.sample
        for key, value in (("subject", uid(500)), ("subjectRef", uid(55)), ("kind", "administrator")):
            with patch.dict(f.mapping, {key: value}):
                f.write_inputs()
                self.assertIsNone(f.read())
        f.write_inputs()
        for label in service._EVIDENCE:
            with self.subTest(evidence=label):
                current = copy.deepcopy(f.selection["evidence"])
                current[label]["digest"] = service._digest(b"different")
                write(f.current / "evidence.json", current)
                self.assertIsNone(f.read())
                # Even concurrent changes to the expected selection need three new approvals.
                with patch.dict(f.selection, {"evidence": current}):
                    f.write_inputs()
                    self.assertIsNone(f.read())
        f.write_inputs()
        self.assertIsNotNone(f.read())
        f.mapping["kind"] = "service"
        f.selection["mappingDigest"] = service._digest(service._canonical(f.mapping))
        f.write_inputs()
        f.approve()
        self.assertIsNone(f.read())

    def test_access_lifetime_and_isolation(self):
        f = self.sample
        for key, value in (("maximumAccessSeconds", x) for x in (0, -1, 301, True, 3.5)):
            with patch.dict(f.selection, {key: value}):
                f.write_inputs()
                f.approve()
                self.assertIsNone(f.read())
        f.selection["maximumAccessSeconds"] = 1
        f.write_inputs()
        f.approve()
        self.assertEqual(f.read().MaximumAccessLifetime, "00:00:01")
        f.selection["scopeRefs"] = [uid(6)] * 2
        f.write_inputs()
        f.approve()
        self.assertIsNone(f.read())

    def test_latest_start_earliest_expiry_and_exact_release_cap(self):
        f = self.sample
        self.assertIsNotNone(f.read(clock=lambda: NOW - timedelta(minutes=3)))
        self.assertIsNone(f.read(clock=lambda: NOW - timedelta(minutes=3, microseconds=1)))
        self.assertIsNone(f.read(clock=lambda: NOW + timedelta(minutes=50)))
        self.assertIsNotNone(f.read(clock=lambda: NOW + timedelta(minutes=50, microseconds=-1)))
        f.selection["evidence"]["components"].update(
            validFromUtc="2031-01-02T11:59:00Z", expiresAtUtc="2031-01-02T12:05:00Z")
        f.write_inputs()
        f.approve()
        run = f.read()
        self.assertEqual((run.ValidFrom, run.ExpiresAt), ("2031-01-02T11:59:00Z", "2031-01-02T12:05:00Z"))
        f.cards["execute"]["expiresAtUtc"] = "2031-01-02T12:02:00Z"
        f.sign("execute")
        f.publish()
        self.assertEqual(f.read().ExpiresAt, "2031-01-02T12:02:00Z")

    def test_future_decision_and_clock_change_at_completion(self):
        f = self.sample
        for end in (NOW + timedelta(minutes=50), NOW - timedelta(seconds=1)):
            self.assertIsNone(f.read(clock=iter((NOW, end)).__next__))
        f.cards["execute"]["decidedAtUtc"] = "2031-01-02T12:00:01Z"
        f.sign("execute")
        f.publish()
        self.assertIsNone(f.read())

    def test_missing_unsafe_or_unsigned_inputs(self):
        f = self.sample
        for path in [p for root in f.roots for p in root.iterdir()]:
            with self.subTest(file=path.name):
                saved = f.base / "saved"
                path.rename(saved)
                self.assertIsNone(f.read())
                path.symlink_to(saved)
                self.assertIsNone(f.read())
                path.unlink()
                os.link(saved, path)
                self.assertIsNone(f.read())
                path.unlink()
                os.mkfifo(path, mode=0o600)
                self.assertIsNone(f.read())
                path.unlink()
                saved.rename(path)
                path.chmod(0o640)
                self.assertIsNone(f.read())
                path.chmod(0o400)
        self.assertIsNotNone(f.read())
        (f.current / "identity.json").chmod(0o600)
        for data in (b"", b"x" * 32769, b"schemaVersion = 1\ndisposition = WITHHELD"):
            write(f.current / "identity.json", data)
            self.assertIsNone(f.read())

    def test_parent_permissions_links_and_ownership(self):
        f = self.sample
        f.current.chmod(0o750)
        self.assertIsNone(f.read())
        f.current.chmod(0o700)
        saved = f.base / "saved"
        f.current.rename(saved)
        f.current.symlink_to(saved, target_is_directory=True)
        self.assertIsNone(f.read())
        f.current.unlink()
        saved.rename(f.current)
        self.assertIsNone(service._read(RUN, f.roots, os.geteuid() + 1, NAMESPACE, lambda: NOW))
        f.base.chmod(0o770)
        self.assertIsNone(f.read())

    def test_mid_read_replacement_including_unchanged_bytes(self):
        f = self.sample
        verify = service._verify
        for path in (f.current / "current.json", f.current / "revocations.json",
                     f.config / "trust.json", f.config / "subject.json", f.history / "1.json"):
            def replace(*args):
                verify(*args)
                replacement = f.base / "new"
                write(replacement, path.read_bytes())
                os.replace(replacement, path)
            with self.subTest(file=path.name), patch.object(service, "_verify", side_effect=replace):
                self.assertIsNone(f.read())
            self.assertIsNotNone(f.read())

    def test_mid_read_withdrawal(self):
        f = self.sample
        verify = service._verify

        def withdraw(*args):
            verify(*args)
            if args[-1] == NAMESPACE + "execute":
                f.advance("WITHDRAWN")

        with patch.object(service, "_verify", side_effect=withdraw):
            self.assertIsNone(f.read())
        self.assertIsNone(f.read())

    def test_live_register_change_during_final_history_read(self):
        f = self.sample
        read_file = service._file
        for filename, withdraw in (("current.json", False), ("revocations.json", False), ("current.json", True)):
            reads = 0

            def replace(directory, name, owner):
                nonlocal reads
                result = read_file(directory, name, owner)
                if name == "1.json":
                    reads += 1
                    if reads == 2:
                        path = f.current / filename
                        if withdraw:
                            write(path, service._parse(path.read_bytes()) | {"disposition": "WITHDRAWN"})
                        else:
                            replacement = f.base / "new"
                            write(replacement, path.read_bytes())
                            os.replace(replacement, path)
                return result

            with self.subTest(file=filename, withdraw=withdraw), patch.object(service, "_file", side_effect=replace):
                self.assertIsNone(f.read())
                self.assertEqual(reads, 2)

    def _after_restart(self, expected):
        # A fresh interpreter has no memory of the previously accepted generation.
        proc = subprocess.run([sys.executable, "-I", "-B", "-c", """
import os, sys
from pathlib import Path
sys.path.insert(0, ".")
import operator_service as service
from decision_fixtures import RUN, NOW, NAMESPACE
base = Path(sys.stdin.read())
roots = tuple(base / name for name in ("config", "current", "history"))
run = service._read(RUN, roots, os.geteuid(), NAMESPACE, lambda: NOW)
sys.exit(0 if run else 1)
"""], cwd=Path(__file__).parent, input=str(self.sample.base), text=True, capture_output=True, timeout=20)
        self.assertEqual(proc.returncode, 0 if expected else 1)
        self.assertFalse(proc.stdout or proc.stderr)

    def test_withdrawal_or_denial_survives_restart_and_current_register_rollback(self):
        f = self.sample
        self._after_restart(True)
        before = {p: p.read_bytes() for p in f.current.iterdir()}
        for state in ("WITHDRAWN", "DENIED"):
            f.advance(state)
            self._after_restart(False)
            for path, data in before.items():
                write(path, data)
            self._after_restart(False)
        (f.history / "1.json").unlink()
        self._after_restart(False)

    def test_supersession_fresh_ids_only_and_monotonic_revocations(self):
        f = self.sample
        initial = f.read()
        before = {p: p.read_bytes() for p in f.current.iterdir()}
        f.advance()
        self.assertNotEqual(f.read().ExecutionRelease, initial.ExecutionRelease)
        self._after_restart(True)
        for path, data in before.items():
            write(path, data)
        self._after_restart(False)
        f.approve()
        f.retired.clear()
        f.publish()
        self.assertIsNone(f.read())
        f.retired.update((uid(2), uid(3), uid(4)))
        for reused in (RUN, uid(0), initial.IdentityDecision, f.ids["execute"]):
            f.ids["realm"] = reused
            f.approve()
            self.assertIsNone(f.read())

    def test_independent_revocations_and_register_loss(self):
        f = self.sample
        revocations = f.current / "revocations.json"
        write(revocations, service._parse(revocations.read_bytes()) | {"revoked": [uid(2)]})
        self.assertIsNone(f.read())
        f.publish()
        for path in (revocations, f.current / "current.json", f.history / "1.json"):
            path.unlink()
            self._after_restart(False)
            f.publish()

    def test_errors_are_value_free(self):
        f = self.sample
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            write(f.current / "identity.json.sig", b"-----BEGIN SSH SIGNATURE-----\nAAAA\n-----END SSH SIGNATURE-----\n")
            self.assertIsNone(f.read())
            with patch.object(service.subprocess, "run", side_effect=OSError(SUBJECT)):
                self.assertIsNone(f.read())
            self.assertIsNone(f.read(run_id=str(f.base)))
        self.assertFalse(out.getvalue() or err.getvalue())

    def test_cli_is_fixture_only_and_value_free(self):
        fixture_args = ["--verify-only", "--fixture-check"]
        for args, env, data, allowed in (
            (fixture_args, {}, b"", True), ([], {}, b"", False),
            (fixture_args + ["--root", str(self.sample.base)], {}, b"", False),
            (fixture_args, {"WORKS_REGISTRY_BEARER_FILE": str(self.sample.base)}, b"", False),
            (fixture_args, {"WORKS_REGISTRY_TENANT": "sdk415-tree-q131-01"}, b"", False),
            (fixture_args, {"Platform__Works__RegistryUi__Enabled": "true"}, b"", False),
            (fixture_args, {"HEXALITH_LOCAL_REALM_SECRET_WORKS_REGISTRY_UI": "inert"}, b"", False),
            (fixture_args, {"HEXALITH_LOCAL_REALM_BINDINGS_WORKS_REGISTRY_UI": "inert"}, b"", False),
            (fixture_args, {}, (self.sample.current / "realm.json").read_bytes(), False),
        ):
            proc = subprocess.run(
                [sys.executable, "-B", service.__file__, *args], env={"TMPDIR": str(self.sample.base), **env},
                input=data, capture_output=True, timeout=20)
            self.assertEqual(proc.returncode, 0 if allowed else 1)
            self.assertFalse(proc.stderr)
            expected = b"registry-fixture-passed-nonqualifying\n" if allowed else b"registry-unavailable\n"
            self.assertTrue(proc.stdout == expected)

    def test_cli_refuses_open_pipe_without_waiting_for_data(self):
        reader, writer = os.pipe()
        with os.fdopen(reader, "rb") as pending, os.fdopen(writer, "wb"):
            proc = subprocess.run(
                [sys.executable, "-B", service.__file__, "--verify-only", "--fixture-check"],
                env={"TMPDIR": str(self.sample.base)}, stdin=pending, capture_output=True, timeout=5)
        self.assertEqual(proc.returncode, 1)
        self.assertFalse(proc.stderr)
        self.assertTrue(proc.stdout == b"registry-unavailable\n")


if __name__ == "__main__":
    unittest.main()
