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


def _build_valid_ledger(td: pathlib.Path, key_path: pathlib.Path) -> tuple[pathlib.Path, str]:
    ldir = td / "ledger"
    ldir.mkdir()

    e1 = {
        "seq": 1,
        "prevEventSha256": None,
        "eventType": "genesis-sole-admin",
        "grantId": "sole-admin-jpiquot",
        "subject": "jpiquot@itaneo.com",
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

    head = {"headSeq": 3, "headEventSha256": h3}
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
            self.assertEqual(res["revokedGrantIds"], ["canary-pre-cut-token"])
            self.assertFalse(res["deputyPresent"])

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


if __name__ == "__main__":
    unittest.main()
