#!/usr/bin/env python3
"""Unit tests for fail-closed Administrator-signed authority-lineage verifier."""

from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import tempfile
import unittest

import authority_lineage as al


def _gen_test_key(td: pathlib.Path, name: str = "id_ed25519") -> tuple[pathlib.Path, str]:
    key_path = td / name
    subprocess.run(
        ["ssh-keygen", "-t", "ed25519", "-N", "", "-f", str(key_path), "-C", "test@example.com"],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    fp = (
        subprocess.check_output(["ssh-keygen", "-lf", str(key_path.with_suffix(".pub"))])
        .decode("ascii")
        .split()[1]
    )
    return key_path, fp


def _sign_file(key_path: pathlib.Path, target: pathlib.Path, namespace: str = al.DEFAULT_NAMESPACE) -> None:
    pathlib.Path(str(target) + ".sig").unlink(missing_ok=True)
    subprocess.run(
        ["ssh-keygen", "-Y", "sign", "-f", str(key_path), "-n", namespace, str(target)],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )


def _build_valid_ledger(
    td: pathlib.Path, key_path: pathlib.Path, principal: str = "test@example.com"
) -> tuple[pathlib.Path, str]:
    ldir = td / "ledger"
    ldir.mkdir(parents=True)

    e1 = {
        "seq": 1,
        "prevEventSha256": None,
        "eventType": "genesis-sole-admin",
        "grantId": "sole-admin-jpiquot",
        "subject": principal,
        "scope": ["native-cluster-admin", "rancher-admin"],
        "deputyAuthorized": False,
    }
    p1 = ldir / "seq-0001.json"
    p1.write_text(json.dumps(e1, indent=2) + "\n", encoding="utf-8")
    _sign_file(key_path, p1)
    h1 = hashlib.sha256(p1.read_bytes()).hexdigest()

    e2 = {
        "seq": 2,
        "prevEventSha256": h1,
        "eventType": "grant",
        "grantId": "canary-pre-cut-token",
        "subject": "s428-canary",
        "scope": ["read-only-drill"],
    }
    p2 = ldir / "seq-0002.json"
    p2.write_text(json.dumps(e2, indent=2) + "\n", encoding="utf-8")
    _sign_file(key_path, p2)
    h2 = hashlib.sha256(p2.read_bytes()).hexdigest()

    e3 = {
        "seq": 3,
        "prevEventSha256": h2,
        "eventType": "revoke",
        "targetGrantId": "canary-pre-cut-token",
        "reason": "post-cut-revocation-drill",
    }
    p3 = ldir / "seq-0003.json"
    p3.write_text(json.dumps(e3, indent=2) + "\n", encoding="utf-8")
    _sign_file(key_path, p3)
    h3 = hashlib.sha256(p3.read_bytes()).hexdigest()

    head = {
        "headSeq": 3,
        "headEventSha256": h3,
        "headTimestampUtc": "2026-12-06T16:30:09Z",
    }
    ph = ldir / "head.json"
    ph.write_text(json.dumps(head, indent=2) + "\n", encoding="utf-8")
    _sign_file(key_path, ph)
    return ldir, hashlib.sha256(ph.read_bytes()).hexdigest()


class AuthorityLineageTests(unittest.TestCase):
    def test_valid_chain_reconciles_post_cut_revocation(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, head_sha = _build_valid_ledger(td, key)
            res = al.verify_and_reconcile_ledger(
                ldir,
                expected_offsite_head_sha256=head_sha,
                backup_cut_seq=2,
                principal="test@example.com",
                pinned_fp=fp,
            )
            self.assertTrue(res["verified"])
            self.assertEqual(res["postCutRevocationsApplied"], ["canary-pre-cut-token"])
            self.assertEqual(res["activeGrantIds"], ["sole-admin-jpiquot"])
            self.assertEqual(res["nonGenesisActiveGrantIds"], [])
            self.assertEqual(res["genesisGrantId"], "sole-admin-jpiquot")
            self.assertEqual(res["revokedGrantIds"], ["canary-pre-cut-token"])
            self.assertFalse(res["deputyPresent"])

    def test_refuses_genesis_subject_mismatch_and_invalid_genesis_scope(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir_subj, head_sha = _build_valid_ledger(td / "wrong-subj", key, principal="other@example.com")
            with self.assertRaisesRegex(al.AuthorityLineageError, "genesis-subject-principal-mismatch"):
                al.verify_and_reconcile_ledger(
                    ldir_subj,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            ldir_scope = td / "bad-scope"
            ldir_scope.mkdir()
            p1 = ldir_scope / "seq-0001.json"
            p1.write_text(
                json.dumps(
                    {
                        "seq": 1,
                        "prevEventSha256": None,
                        "eventType": "genesis-sole-admin",
                        "grantId": "sole-admin",
                        "subject": "test@example.com",
                        "scope": [],
                        "deputyAuthorized": False,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            _sign_file(key, p1)
            with self.assertRaisesRegex(al.AuthorityLineageError, "invalid-genesis-scope"):
                al.verify_and_reconcile_ledger(
                    ldir_scope,
                    expected_offsite_head_sha256="0" * 64,
                    backup_cut_seq=1,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_gapped_sequence(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, head_sha = _build_valid_ledger(td, key)
            (ldir / "seq-0002.json").unlink()
            (ldir / "seq-0002.json.sig").unlink()
            with self.assertRaisesRegex(al.AuthorityLineageError, "sequence-gap"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_tampered_payload(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, head_sha = _build_valid_ledger(td, key)
            p2 = ldir / "seq-0002.json"
            p2.write_text(p2.read_text().replace("s428-canary", "evil-actor"), encoding="utf-8")
            with self.assertRaisesRegex(al.AuthorityLineageError, "signature-verification-failed"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_wrong_signing_key(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key1, fp1 = _gen_test_key(td, "k1")
            key2, _ = _gen_test_key(td, "k2")
            ldir, head_sha = _build_valid_ledger(td, key1)
            _sign_file(key2, ldir / "seq-0003.json")
            with self.assertRaisesRegex(al.AuthorityLineageError, "untrusted-signing-key"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp1,
                )

    def test_refuses_stale_or_conflicting_offsite_head(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, _ = _build_valid_ledger(td, key)
            with self.assertRaisesRegex(al.AuthorityLineageError, "stale-or-conflicting-offsite-head"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256="0" * 64,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_unauthorized_deputy(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, _ = _build_valid_ledger(td, key)
            h3 = hashlib.sha256((ldir / "seq-0003.json").read_bytes()).hexdigest()
            e4 = {
                "seq": 4,
                "prevEventSha256": h3,
                "eventType": "grant",
                "role": "deputy",
                "grantId": "unapproved-deputy",
                "subject": "deputy@example.com",
                "scope": ["rancher-admin"],
            }
            p4 = ldir / "seq-0004.json"
            p4.write_text(json.dumps(e4, indent=2) + "\n", encoding="utf-8")
            _sign_file(key, p4)
            h4 = hashlib.sha256(p4.read_bytes()).hexdigest()
            ph = ldir / "head.json"
            ph.write_text(json.dumps({"headSeq": 4, "headEventSha256": h4}, indent=2) + "\n", encoding="utf-8")
            _sign_file(key, ph)
            head_sha = hashlib.sha256(ph.read_bytes()).hexdigest()
            with self.assertRaisesRegex(al.AuthorityLineageError, "unauthorized-deputy-grant"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_case_variant_deputy_privileged_role_or_scope_duplicate_keys_bool_seq_and_bad_revokes(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)

            # 1. Case-variant Deputy role, admin role, and privileged scope are all rejected
            for role, scope, err in (
                ("Deputy", ["read-only"], "unauthorized-deputy-grant"),
                ("cluster-admin", ["read-only"], "unauthorized-privileged-grant-role"),
                (None, ["rancher-admin"], "unauthorized-privileged-grant-scope"),
            ):
                ldir, _ = _build_valid_ledger(td / f"case-{role}-{scope[0]}", key)
                h3 = hashlib.sha256((ldir / "seq-0003.json").read_bytes()).hexdigest()
                ev4 = {
                    "seq": 4,
                    "prevEventSha256": h3,
                    "eventType": "grant",
                    "grantId": "bad-grant",
                    "subject": "other@example.com",
                    "scope": scope,
                }
                if role is not None:
                    ev4["role"] = role
                p4 = ldir / "seq-0004.json"
                p4.write_text(json.dumps(ev4, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, p4)
                h4 = hashlib.sha256(p4.read_bytes()).hexdigest()
                ph = ldir / "head.json"
                ph.write_text(json.dumps({"headSeq": 4, "headEventSha256": h4}, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, ph)
                with self.assertRaisesRegex(al.AuthorityLineageError, err):
                    al.verify_and_reconcile_ledger(
                        ldir,
                        expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                        backup_cut_seq=2,
                        principal="test@example.com",
                        pinned_fp=fp,
                    )

            # 2. Duplicate JSON key in signed event rejected
            ldir_dup, _ = _build_valid_ledger(td / "dup-key", key)
            p1 = ldir_dup / "seq-0001.json"
            p1.write_text(
                '{"seq":1,"seq":1,"prevEventSha256":null,"eventType":"genesis-sole-admin",'
                '"grantId":"sole-admin","subject":"test@example.com","scope":["admin"],"deputyAuthorized":false}\n',
                encoding="utf-8",
            )
            _sign_file(key, p1)
            with self.assertRaisesRegex(al.AuthorityLineageError, "duplicate-json-key"):
                al.verify_and_reconcile_ledger(
                    ldir_dup,
                    expected_offsite_head_sha256="0" * 64,
                    backup_cut_seq=1,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            # 3. Boolean seq=True rejected
            ldir_bool = td / "bool-seq"
            ldir_bool.mkdir()
            pb = ldir_bool / "seq-0001.json"
            pb.write_text(
                json.dumps(
                    {
                        "seq": True,
                        "prevEventSha256": None,
                        "eventType": "genesis-sole-admin",
                        "grantId": "sole-admin",
                        "subject": "test@example.com",
                        "scope": ["admin"],
                        "deputyAuthorized": False,
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            _sign_file(key, pb)
            with self.assertRaisesRegex(al.AuthorityLineageError, "sequence-gap"):
                al.verify_and_reconcile_ledger(
                    ldir_bool,
                    expected_offsite_head_sha256="0" * 64,
                    backup_cut_seq=1,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            # 4. Duplicate revoke or revoking genesis rejected
            for target_gid, err in (
                ("canary-pre-cut-token", "unknown-or-already-revoked-grant-id"),
                ("sole-admin-jpiquot", "cannot-revoke-sole-admin-genesis"),
            ):
                ldir_rev, _ = _build_valid_ledger(td / f"rev-{target_gid}", key)
                h3 = hashlib.sha256((ldir_rev / "seq-0003.json").read_bytes()).hexdigest()
                ev4 = {
                    "seq": 4,
                    "prevEventSha256": h3,
                    "eventType": "revoke",
                    "targetGrantId": target_gid,
                }
                p4 = ldir_rev / "seq-0004.json"
                p4.write_text(json.dumps(ev4, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, p4)
                h4 = hashlib.sha256(p4.read_bytes()).hexdigest()
                ph = ldir_rev / "head.json"
                ph.write_text(json.dumps({"headSeq": 4, "headEventSha256": h4}, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, ph)
                with self.assertRaisesRegex(al.AuthorityLineageError, err):
                    al.verify_and_reconcile_ledger(
                        ldir_rev,
                        expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                        backup_cut_seq=2,
                        principal="test@example.com",
                        pinned_fp=fp,
                    )

            # 5. Malformed SSHSIG fails closed with AuthorityLineageError (not IndexError/CalledProcessError/binascii.Error)
            for bad_sig in (
                "",
                "not-valid-base64!!!",
                "-----BEGIN SSH SIGNATURE-----\nU1NIU0lH\n-----END SSH SIGNATURE-----\n",
                "-----BEGIN SSH SIGNATURE-----\nU1NIU0lHAAAAAgAAAAQAAAAE\n-----END SSH SIGNATURE-----\n",
                "-----BEGIN SSH SIGNATURE-----\nU1NIU0lHAAAAAQAAAAgAAAADZm9vAA==\n-----END SSH SIGNATURE-----\n",
            ):
                with self.assertRaises(al.AuthorityLineageError):
                    al.verify_detached_signature(b"payload", bad_sig, principal="test@example.com", pinned_fp=fp)

    def test_head_timestamp_supports_p8_recorded_at_utc_and_rejects_invalid_or_conflicting(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)

            # 1. Stage P8 schema using recordedAtUtc only exposes normalized headTimestampUtc
            ldir_p8, _ = _build_valid_ledger(td / "p8-ts", key)
            h3 = hashlib.sha256((ldir_p8 / "seq-0003.json").read_bytes()).hexdigest()
            ph = ldir_p8 / "head.json"
            ph.write_text(
                json.dumps(
                    {
                        "schemaVersion": 1,
                        "recordedAtUtc": "2026-12-06T16:30:09Z",
                        "headSeq": 3,
                        "headEventSha256": h3,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            _sign_file(key, ph)
            res_p8 = al.verify_and_reconcile_ledger(
                ldir_p8,
                expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                backup_cut_seq=2,
                principal="test@example.com",
                pinned_fp=fp,
            )
            self.assertEqual(res_p8["headTimestampUtc"], "2026-12-06T16:30:09Z")

            # 2. Equivalent UTC instants in both headTimestampUtc and recordedAtUtc pass
            ph.write_text(
                json.dumps(
                    {
                        "recordedAtUtc": "2026-12-06T16:30:09Z",
                        "headTimestampUtc": "2026-12-06T16:30:09+00:00",
                        "headSeq": 3,
                        "headEventSha256": h3,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            _sign_file(key, ph)
            res_both = al.verify_and_reconcile_ledger(
                ldir_p8,
                expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                backup_cut_seq=2,
                principal="test@example.com",
                pinned_fp=fp,
            )
            self.assertEqual(res_both["headTimestampUtc"], "2026-12-06T16:30:09+00:00")

            # 3. Conflicting headTimestampUtc vs recordedAtUtc fails closed
            ph.write_text(
                json.dumps(
                    {
                        "recordedAtUtc": "2026-12-06T16:30:09Z",
                        "headTimestampUtc": "2026-12-06T16:31:00Z",
                        "headSeq": 3,
                        "headEventSha256": h3,
                    },
                    indent=2,
                )
                + "\n",
                encoding="utf-8",
            )
            _sign_file(key, ph)
            with self.assertRaisesRegex(al.AuthorityLineageError, "conflicting-head-timestamps"):
                al.verify_and_reconcile_ledger(
                    ldir_p8,
                    expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            # 4. Non-ISO-8601 or timezone-naive timestamps fail closed directly
            for bad_ts in ("not-a-timestamp", "2026-12-06T16:30:09", "   "):
                for field in ("headTimestampUtc", "recordedAtUtc"):
                    ph.write_text(
                        json.dumps({field: bad_ts, "headSeq": 3, "headEventSha256": h3}, indent=2) + "\n",
                        encoding="utf-8",
                    )
                    _sign_file(key, ph)
                    with self.assertRaisesRegex(al.AuthorityLineageError, "invalid-head-timestamp"):
                        al.verify_and_reconcile_ledger(
                            ldir_p8,
                            expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                            backup_cut_seq=2,
                            principal="test@example.com",
                            pinned_fp=fp,
                        )

            # 5. Missing both headTimestampUtc and recordedAtUtc fails closed
            ph.write_text(
                json.dumps({"headSeq": 3, "headEventSha256": h3}, indent=2) + "\n",
                encoding="utf-8",
            )
            _sign_file(key, ph)
            with self.assertRaisesRegex(al.AuthorityLineageError, "missing-head-timestamp"):
                al.verify_and_reconcile_ledger(
                    ldir_p8,
                    expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

    def test_refuses_grant_deputy_authorized_and_privileged_subject(self) -> None:
        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            cases = [
                ({"deputyAuthorized": True, "subject": "s428-canary"}, "unauthorized-deputy-grant"),
                ({"deputyAuthorized": "yes", "subject": "s428-canary"}, "unauthorized-deputy-grant"),
                ({"subject": "deputy@example.com"}, "unauthorized-deputy-grant"),
                ({"subject": "backup-admin@example.com"}, "unauthorized-privileged-grant-subject"),
            ]
            for idx, (extra, pattern) in enumerate(cases):
                ldir = td / f"case-{idx}"
                ldir.mkdir(parents=True)
                e1 = {
                    "seq": 1,
                    "prevEventSha256": None,
                    "eventType": "genesis-sole-admin",
                    "grantId": "sole-admin-jpiquot",
                    "subject": "test@example.com",
                    "scope": ["native-cluster-admin", "rancher-admin"],
                    "deputyAuthorized": False,
                }
                p1 = ldir / "seq-0001.json"
                p1.write_text(json.dumps(e1, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, p1)
                h1 = hashlib.sha256(p1.read_bytes()).hexdigest()

                e2 = {
                    "seq": 2,
                    "prevEventSha256": h1,
                    "eventType": "grant",
                    "grantId": "canary-pre-cut-token",
                    "scope": ["read-only-drill"],
                    **extra,
                }
                p2 = ldir / "seq-0002.json"
                p2.write_text(json.dumps(e2, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, p2)
                h2 = hashlib.sha256(p2.read_bytes()).hexdigest()

                ph = ldir / "head.json"
                ph.write_text(json.dumps({"headSeq": 2, "headEventSha256": h2}, indent=2) + "\n", encoding="utf-8")
                _sign_file(key, ph)
                with self.assertRaisesRegex(al.AuthorityLineageError, pattern):
                    al.verify_and_reconcile_ledger(
                        ldir,
                        expected_offsite_head_sha256=hashlib.sha256(ph.read_bytes()).hexdigest(),
                        backup_cut_seq=1,
                        principal="test@example.com",
                        pinned_fp=fp,
                    )

    def test_refuses_sshsig_ktype_with_whitespace_or_newline(self) -> None:
        import base64
        import struct

        for bad_ktype in (b"ssh-ed25519\nevil", b"ssh ed25519", b"ssh-ed25519\tfoo"):
            pub_blob = struct.pack(">I", len(bad_ktype)) + bad_ktype + b"\x00\x00\x00\x04test"
            blob = b"SSHSIG" + struct.pack(">I", 1) + struct.pack(">I", len(pub_blob)) + pub_blob
            armored = (
                "-----BEGIN SSH SIGNATURE-----\n"
                + base64.b64encode(blob).decode("ascii")
                + "\n-----END SSH SIGNATURE-----\n"
            )
            with self.assertRaisesRegex(al.AuthorityLineageError, "invalid-sshsig-keytype"):
                al._extract_sshsig_pubkey(armored)

    def test_refuses_non_utf8_signature_and_subprocess_tool_errors_as_lineage_error(self) -> None:
        from unittest import mock

        with tempfile.TemporaryDirectory() as td_s:
            td = pathlib.Path(td_s)
            key, fp = _gen_test_key(td)
            ldir, head_sha = _build_valid_ledger(td / "bad-ev-sig", key)
            (ldir / "seq-0001.json.sig").write_bytes(b"\xff\xfe\x00invalid")
            with self.assertRaisesRegex(al.AuthorityLineageError, "invalid-signature-file:seq-0001.json.sig"):
                al.verify_and_reconcile_ledger(
                    ldir,
                    expected_offsite_head_sha256=head_sha,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            ldir2, head_sha2 = _build_valid_ledger(td / "bad-head-sig", key)
            (ldir2 / "head.json.sig").write_bytes(b"\xff\xfe\x00invalid")
            with self.assertRaisesRegex(al.AuthorityLineageError, "invalid-signature-file:head.json.sig"):
                al.verify_and_reconcile_ledger(
                    ldir2,
                    expected_offsite_head_sha256=head_sha2,
                    backup_cut_seq=2,
                    principal="test@example.com",
                    pinned_fp=fp,
                )

            ldir3, _ = _build_valid_ledger(td / "tool-err", key)
            sig_text = (ldir3 / "seq-0001.json.sig").read_text(encoding="utf-8")
            raw = (ldir3 / "seq-0001.json").read_bytes()
            real_run = al.subprocess.run

            def fail_verify(cmd, *args, **kwargs):
                if "-Y" in cmd:
                    raise FileNotFoundError("no ssh-keygen")
                return real_run(cmd, *args, **kwargs)

            with mock.patch.object(al.subprocess, "run", side_effect=fail_verify):
                with self.assertRaisesRegex(al.AuthorityLineageError, "signature-verification-tool-error"):
                    al.verify_detached_signature(
                        raw,
                        sig_text,
                        principal="test@example.com",
                        pinned_fp=fp,
                    )

            seen_timeouts: list[object] = []

            def timeout_fingerprint(cmd, *args, **kwargs):
                if "-lf" in cmd:
                    seen_timeouts.append(kwargs.get("timeout"))
                    raise subprocess.TimeoutExpired(cmd=cmd, timeout=kwargs.get("timeout", 30))
                return real_run(cmd, *args, **kwargs)

            with mock.patch.object(al.subprocess, "run", side_effect=timeout_fingerprint):
                with self.assertRaisesRegex(al.AuthorityLineageError, "ssh-keygen-unavailable"):
                    al._extract_sshsig_pubkey(sig_text)
            self.assertEqual(seen_timeouts, [30])

    def test_refuses_non_finite_json_constants(self) -> None:
        for const in ("NaN", "Infinity", "-Infinity"):
            raw = f'{{"headSeq": 1, "extra": {const}}}\n'.encode("utf-8")
            with self.assertRaisesRegex(al.AuthorityLineageError, f"non-finite-json-constant:{const}"):
                al._load_json_object(raw, "head.json")


if __name__ == "__main__":
    unittest.main()
